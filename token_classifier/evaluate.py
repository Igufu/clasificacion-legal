"""Evaluate a trained token-classification head.

Reports:
  - span-level seqeval (strict): precision / recall / F1
  - a relaxed overlap-match F1 where a predicted span counts as a hit if
    it shares the same label AND has any character overlap with a gold
    span (one gold ↔ one pred, best overlap first)
  - full seqeval classification report (per label)

Val/test splits always use literal (verbatim) spans only.

Usage:
  python evaluate.py --model models/deon_literal_only --split test
  python evaluate.py --all   # evaluates every models/<target>_<fuzzy>/ dir
                              and writes results/results_table.md
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from datasets import Dataset
from _metrics import (
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from transformers import (
    AutoModelForTokenClassification,
    AutoTokenizer,
    DataCollatorForTokenClassification,
    Trainer,
    TrainingArguments,
)

from config import (
    LABEL_NAMES_FOR,
    MAX_LEN,
    MODELS_DIR,
    RESULTS_DIR,
    TARGETS,
    ensure_dirs,
)
from train import build_tags, chapter_split, make_tokenize_fn


# ------------------------- helpers -------------------------

def rows_for_split(target, split_name):
    """Load the sentences for split_name, with literal-only tags."""
    from config import DATASET_PATH
    label = TARGETS[target]
    split = chapter_split()
    allowed = set(split[split_name])
    out = []
    with open(DATASET_PATH, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["chapter_id"] not in allowed:
                continue
            tags = build_tags(row, label, keep_fuzzy=False)
            out.append({"sent_id": row["sent_id"], "words": row["words"], "tags": tags})
    return out


def tags_to_spans(tags):
    """BIO list → set of (label, start_word_idx, end_word_idx_exclusive)."""
    spans = []
    i = 0
    while i < len(tags):
        t = tags[i]
        if t.startswith("B-"):
            lbl = t[2:]
            j = i + 1
            while j < len(tags) and tags[j] == f"I-{lbl}":
                j += 1
            spans.append((lbl, i, j))
            i = j
        else:
            i += 1
    return spans


def relaxed_f1(true_tags, pred_tags):
    """One gold ↔ one pred, best overlap first, same label required."""
    tp = fp = fn = 0
    for t_row, p_row in zip(true_tags, pred_tags):
        gold = tags_to_spans(t_row)
        pred = tags_to_spans(p_row)
        used_gold, used_pred = set(), set()
        cands = []
        for pi, (pl, ps, pe) in enumerate(pred):
            for gi, (gl, gs, ge) in enumerate(gold):
                if pl != gl:
                    continue
                overlap = max(0, min(pe, ge) - max(ps, gs))
                if overlap > 0:
                    cands.append((overlap, pi, gi))
        cands.sort(reverse=True)
        for overlap, pi, gi in cands:
            if pi in used_pred or gi in used_gold:
                continue
            used_pred.add(pi); used_gold.add(gi); tp += 1
        fp += len(pred) - len(used_pred)
        fn += len(gold) - len(used_gold)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f


# ------------------------- eval loop -------------------------

def evaluate_model(model_dir, split_name="test"):
    meta = json.loads((model_dir / "metrics.json").read_text(encoding="utf-8"))
    target = meta["target"]
    label_names = meta["label_names"]
    label2id = {n: i for i, n in enumerate(label_names)}

    tokenizer = AutoTokenizer.from_pretrained(str(model_dir), add_prefix_space=True)
    model = AutoModelForTokenClassification.from_pretrained(str(model_dir))
    model.eval()

    rows = rows_for_split(target, split_name)
    if not rows:
        return {"target": target, "fuzzy": meta["fuzzy"], "split": split_name,
                "n_sentences": 0, "note": "no rows in split"}

    tok_fn = make_tokenize_fn(tokenizer, label2id)
    ds = Dataset.from_list(rows).map(tok_fn, batched=True,
                                      remove_columns=["sent_id", "words", "tags"])

    args = TrainingArguments(output_dir="/tmp/eval_tmp", per_device_eval_batch_size=8,
                             report_to=[])
    trainer = Trainer(model=model, args=args, processing_class=tokenizer,
                       data_collator=DataCollatorForTokenClassification(tokenizer))
    preds = trainer.predict(ds)
    pred_ids = np.argmax(preds.predictions, axis=-1)
    label_ids = preds.label_ids

    true_seqs, pred_seqs = [], []
    for p_row, l_row in zip(pred_ids, label_ids):
        t, p = [], []
        for pi, li in zip(p_row, l_row):
            if li == -100:
                continue
            t.append(label_names[li])
            p.append(label_names[pi])
        true_seqs.append(t); pred_seqs.append(p)

    strict_p = precision_score(true_seqs, pred_seqs, zero_division=0)
    strict_r = recall_score(true_seqs, pred_seqs, zero_division=0)
    strict_f = f1_score(true_seqs, pred_seqs, zero_division=0)
    rel_p, rel_r, rel_f = relaxed_f1(true_seqs, pred_seqs)
    report = classification_report(true_seqs, pred_seqs, zero_division=0, digits=4)

    return {
        "target":      target,
        "fuzzy":       meta["fuzzy"],
        "split":       split_name,
        "model_dir":   str(model_dir),
        "n_sentences": len(rows),
        "strict": {"precision": strict_p, "recall": strict_r, "f1": strict_f},
        "relaxed": {"precision": rel_p,   "recall": rel_r,   "f1": rel_f},
        "report":      report,
    }


# ------------------------- CLI -------------------------

def write_results_table(all_results, out_path):
    """Markdown table: one row per (target, fuzzy, split). Compares the two
    `--fuzzy` settings per target because val/test are the same gold labels."""
    def mk(res):
        return (res["target"], res["split"], res["fuzzy"],
                res["strict"]["precision"], res["strict"]["recall"], res["strict"]["f1"],
                res["relaxed"]["precision"], res["relaxed"]["recall"], res["relaxed"]["f1"],
                res["n_sentences"])

    lines = [
        "# Token-classifier results",
        "",
        "Strict = seqeval span-exact; relaxed = any-overlap same-label match.",
        "",
        "| target | split | fuzzy | P (strict) | R (strict) | F1 (strict) | P (relax) | R (relax) | F1 (relax) | n_sents |",
        "|--------|-------|-------|-----------:|-----------:|------------:|----------:|----------:|-----------:|--------:|",
    ]
    rows = sorted((mk(r) for r in all_results if "strict" in r),
                   key=lambda t: (t[0], t[1], t[2]))
    for t, s, fz, sp, sr, sf, rp, rr, rf, n in rows:
        lines.append(f"| {t} | {s} | {fz} | {sp:.4f} | {sr:.4f} | {sf:.4f} "
                     f"| {rp:.4f} | {rr:.4f} | {rf:.4f} | {n} |")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=str, help="Path to a trained model dir.")
    ap.add_argument("--split", choices=["val", "test"], default="test")
    ap.add_argument("--all", action="store_true",
                    help="Evaluate every models/<target>_<fuzzy>/ dir.")
    args = ap.parse_args()
    ensure_dirs()

    if args.all:
        results = []
        for d in sorted(MODELS_DIR.iterdir()):
            if not d.is_dir() or not (d / "metrics.json").exists():
                continue
            for split in ("val", "test"):
                print(f"\n== {d.name} :: {split} ==", file=sys.stderr)
                res = evaluate_model(d, split_name=split)
                print(res.get("report", ""), file=sys.stderr)
                results.append(res)
        out = RESULTS_DIR / "results_table.md"
        write_results_table(results, out)
        (RESULTS_DIR / "results.json").write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved → {out}", file=sys.stderr)
        return

    if not args.model:
        ap.error("--model is required when --all is not set")
    res = evaluate_model(Path(args.model), split_name=args.split)
    print(json.dumps({k: v for k, v in res.items() if k != "report"},
                     indent=2, ensure_ascii=False))
    print("\n" + res.get("report", ""))


if __name__ == "__main__":
    main()
