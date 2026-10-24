"""Fine-tune one head of PlanTL-GOB-ES/RoBERTalex for token classification.

One call = one target class = one trained model directory.

Usage:
  python train.py --target deon --fuzzy literal_only
  python train.py --target attr --fuzzy literal_plus_fuzzy
  python train.py --target obj  --fuzzy literal_only --smoke-test

- `--target deon|attr|obj` picks which class to train.
- `--fuzzy literal_only|literal_plus_fuzzy` chooses the training label set.
  Val/test always use literal (verbatim) spans so both runs score on the
  same gold labels.
- `--smoke-test` trains for a few steps on ~20 sentences to verify the
  wiring end-to-end.

Splits are by chapter (CAPÍTULO I…XIV + preamble "0"), fixed seed
(config.RANDOM_SEED), shared across every call of this script.
"""

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch
from datasets import Dataset
from _metrics import f1_score, precision_score, recall_score
from torch import nn
from transformers import (
    AutoModelForTokenClassification,
    AutoTokenizer,
    DataCollatorForTokenClassification,
    Trainer,
    TrainingArguments,
)


class WeightedTrainer(Trainer):
    """Trainer with a per-class weight on cross-entropy. B/I are upweighted
    vs O so the dominant 'O' class doesn't swallow the gradient; raises
    recall at a small cost to precision — useful when inference on unseen
    chapters otherwise emits almost nothing."""

    def __init__(self, class_weights=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._class_weights = class_weights

    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.logits
        weight = (self._class_weights.to(logits.device)
                  if self._class_weights is not None else None)
        loss_fct = nn.CrossEntropyLoss(weight=weight, ignore_index=-100)
        loss = loss_fct(logits.view(-1, logits.size(-1)), labels.view(-1))
        return (loss, outputs) if return_outputs else loss

from config import (
    BASE_MODEL,
    DATASET_PATH,
    LABEL_NAMES_FOR,
    MANUAL_SPLIT,
    MAX_LEN,
    MODELS_DIR,
    RANDOM_SEED,
    SPLIT_PATH,
    TARGETS,
    TRAIN_RATIO,
    VAL_RATIO,
    ensure_dirs,
)


# ---------------- data split (shared across all 3 models) ----------------

def chapter_split():
    """Hand-picked chapter split from config.MANUAL_SPLIT. Cached to
    data/split.json so every target class shares the exact same split.
    Chapters in MANUAL_SPLIT['unseen'] are intentionally NOT in any bucket."""
    if SPLIT_PATH.exists():
        return json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    split = {"train": list(MANUAL_SPLIT["train"]),
              "val":   list(MANUAL_SPLIT["val"]),
              "test":  list(MANUAL_SPLIT["test"])}
    SPLIT_PATH.write_text(json.dumps(split, ensure_ascii=False, indent=2),
                          encoding="utf-8")
    return split


# ---------------- BIO building ----------------

def build_tags(row, label, keep_fuzzy):
    """Return BIO tags over `row['words']` for `label`.
    - If keep_fuzzy is False, fuzzy spans are ignored (treated as O).
    - A span's start/end are already snapped to word boundaries by convert.py."""
    tags = ["O"] * len(row["words"])
    for sp in row["spans"]:
        if sp["label"] != label:
            continue
        if not keep_fuzzy and sp["tier"] == "fuzzy":
            continue
        s, e = sp["start"], sp["end"]
        first = True
        for i, (ws, we) in enumerate(row["offsets"]):
            if ws < e and we > s:
                tags[i] = f"B-{label}" if first else f"I-{label}"
                first = False
    return tags


def load_split_as_rows(target, train_keep_fuzzy):
    """Return (train_rows, val_rows, test_rows). Each row has 'words' and
    'tags' built per the training policy — val/test always use literal."""
    label = TARGETS[target]
    split = chapter_split()
    chapter_bucket = {}
    for bucket, chs in split.items():
        for c in chs:
            chapter_bucket[c] = bucket

    buckets = {"train": [], "val": [], "test": []}
    with open(DATASET_PATH, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            bucket = chapter_bucket.get(row["chapter_id"])
            if bucket is None:
                # Chapter is in MANUAL_SPLIT["unseen"] — intentionally skipped
                # at train/eval time. Still predicted on at inference.
                continue
            keep_fuzzy = train_keep_fuzzy if bucket == "train" else False
            tags = build_tags(row, label, keep_fuzzy=keep_fuzzy)
            buckets[bucket].append({"sent_id": row["sent_id"],
                                     "words": row["words"],
                                     "tags":  tags})
    return buckets["train"], buckets["val"], buckets["test"]


# ---------------- HF tokenization + alignment ----------------

def make_tokenize_fn(tokenizer, label2id, max_len=MAX_LEN):
    def _fn(examples):
        enc = tokenizer(examples["words"],
                        is_split_into_words=True,
                        truncation=True,
                        max_length=max_len,
                        return_tensors=None)
        all_labels = []
        for b, word_tags in enumerate(examples["tags"]):
            word_ids = enc.word_ids(batch_index=b)
            prev = None
            labels = []
            for wid in word_ids:
                if wid is None:
                    labels.append(-100)
                elif wid != prev:
                    labels.append(label2id[word_tags[wid]])
                else:
                    # Subsequent subwords of the same word: mirror the
                    # word-level tag, downgrading B- to I- so BIO stays valid.
                    tag = word_tags[wid]
                    if tag.startswith("B-"):
                        tag = "I-" + tag[2:]
                    labels.append(label2id[tag])
                prev = wid
            all_labels.append(labels)
        enc["labels"] = all_labels
        return enc
    return _fn


# ---------------- metrics ----------------

def make_compute_metrics(label_names):
    def _fn(eval_pred):
        preds, labels = eval_pred
        preds = np.argmax(preds, axis=-1)
        true_seqs, pred_seqs = [], []
        for p_row, l_row in zip(preds, labels):
            t_seq, p_seq = [], []
            for p, l in zip(p_row, l_row):
                if l == -100:
                    continue
                t_seq.append(label_names[l])
                p_seq.append(label_names[p])
            true_seqs.append(t_seq)
            pred_seqs.append(p_seq)
        total = correct = 0
        for p_row, l_row in zip(preds, labels):
            for p, l in zip(p_row, l_row):
                if l == -100:
                    continue
                total += 1
                if p == l:
                    correct += 1
        return {
            "precision":      precision_score(true_seqs, pred_seqs, zero_division=0),
            "recall":         recall_score(true_seqs, pred_seqs, zero_division=0),
            "f1":             f1_score(true_seqs, pred_seqs, zero_division=0),
            "token_accuracy": correct / total if total else 0.0,
        }
    return _fn


# ---------------- main ----------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=list(TARGETS.keys()), required=True)
    ap.add_argument("--fuzzy", choices=["literal_only", "literal_plus_fuzzy"],
                    default="literal_only")
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--max-len", type=int, default=MAX_LEN)
    ap.add_argument("--pos-weight", type=float, default=1.0,
                    help="Cross-entropy weight for B-/I- classes (O stays 1.0). "
                         ">1 upweights positive spans — loosens the model so "
                         "inference on unseen chapters emits more spans. "
                         "Typical range 2–5. Default 1.0 (unweighted).")
    ap.add_argument("--smoke-test", action="store_true",
                    help="5 steps on 20 sentences — wiring check only.")
    ap.add_argument("--mini", action="store_true",
                    help="~5-min real training run: ~80 train / 30 val / 30 test, "
                         "2 epochs, max_len=192, batch=16.")
    ap.add_argument("--output-dir", type=str, default=None)
    args = ap.parse_args()

    ensure_dirs()
    random.seed(RANDOM_SEED); np.random.seed(RANDOM_SEED); torch.manual_seed(RANDOM_SEED)

    label_names = LABEL_NAMES_FOR(args.target)
    assert len(label_names) == 3, f"expected 3 labels, got {len(label_names)}"
    label2id = {n: i for i, n in enumerate(label_names)}
    id2label = {i: n for n, i in label2id.items()}

    train_rows, val_rows, test_rows = load_split_as_rows(
        args.target, train_keep_fuzzy=(args.fuzzy == "literal_plus_fuzzy"))

    if args.smoke_test:
        train_rows = train_rows[:20]
        val_rows   = val_rows[:5]
        test_rows  = test_rows[:5]
        args.epochs = 1
    elif args.mini:
        # Prefer sentences that carry at least one span of the target so the
        # 5-min run has a real learning signal rather than all-negatives.
        label = TARGETS[args.target]
        pos_tag = f"B-{label}"
        with_spans = [r for r in train_rows if pos_tag in r["tags"]]
        empties    = [r for r in train_rows if pos_tag not in r["tags"]]
        train_rows = with_spans[:60] + empties[:20]
        val_rows   = val_rows[:30]
        test_rows  = test_rows[:30]
        args.epochs = 2
        args.batch_size = 16
        args.max_len = 192

    print(f"[split] train={len(train_rows)}  val={len(val_rows)}  test={len(test_rows)}",
          file=sys.stderr)

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, add_prefix_space=True)
    model = AutoModelForTokenClassification.from_pretrained(
        BASE_MODEL,
        num_labels=len(label_names),
        id2label=id2label,
        label2id=label2id,
    )
    assert model.config.num_labels == 3, "num_labels must be 3"

    tok_fn = make_tokenize_fn(tokenizer, label2id, max_len=args.max_len)
    train_ds = Dataset.from_list(train_rows).map(tok_fn, batched=True,
                                                 remove_columns=["sent_id", "words", "tags"])
    val_ds   = Dataset.from_list(val_rows).map(tok_fn, batched=True,
                                                 remove_columns=["sent_id", "words", "tags"])
    test_ds  = Dataset.from_list(test_rows).map(tok_fn, batched=True,
                                                 remove_columns=["sent_id", "words", "tags"])

    output_dir = Path(args.output_dir) if args.output_dir else (
        MODELS_DIR / f"{args.target}_{args.fuzzy}"
    )

    training_args = TrainingArguments(
        output_dir=str(output_dir),
        num_train_epochs=(1 if args.smoke_test else args.epochs),
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.lr,
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        greater_is_better=True,
        logging_steps=20,
        max_steps=(5 if args.smoke_test else -1),
        save_total_limit=1,
        report_to=[],
        seed=RANDOM_SEED,
        push_to_hub=False,
    )

    class_weights = None
    if args.pos_weight != 1.0:
        # label order is ["O", f"B-{label}", f"I-{label}"]
        class_weights = torch.tensor([1.0, args.pos_weight, args.pos_weight])
        print(f"[pos-weight] class_weights={class_weights.tolist()}", file=sys.stderr)

    trainer = WeightedTrainer(
        class_weights=class_weights,
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        processing_class=tokenizer,
        data_collator=DataCollatorForTokenClassification(tokenizer),
        compute_metrics=make_compute_metrics(label_names),
    )

    trainer.train()
    val_metrics  = trainer.evaluate(eval_dataset=val_ds,  metric_key_prefix="val")
    test_metrics = trainer.evaluate(eval_dataset=test_ds, metric_key_prefix="test")

    output_dir.mkdir(parents=True, exist_ok=True)
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    (output_dir / "metrics.json").write_text(
        json.dumps({"val": val_metrics, "test": test_metrics,
                    "target": args.target, "fuzzy": args.fuzzy,
                    "label_names": label_names,
                    "pos_weight": args.pos_weight,
                    "smoke_test": args.smoke_test},
                   indent=2),
        encoding="utf-8",
    )

    print("\n== val metrics ==", file=sys.stderr)
    for k, v in val_metrics.items():
        print(f"  {k}: {v}", file=sys.stderr)
    print("== test metrics ==", file=sys.stderr)
    for k, v in test_metrics.items():
        print(f"  {k}: {v}", file=sys.stderr)
    print(f"\nSaved → {output_dir}", file=sys.stderr)


if __name__ == "__main__":
    main()
