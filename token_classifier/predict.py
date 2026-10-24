"""Run the trained token-classification heads on text and emit predictions.

Two output formats:
  --format jsonl   one JSON per sentence (as the task spec requires)
                   {"text": "...", "spans": [{"label","start","end","text","score"}]}
                   (char offsets are SENTENCE-local)

  --format brat    one brat .ann file (same shape as statements/data/triples.ann):
                   T{n}\\tLabel start end\\ttext
                   (char offsets are DOC-level, matching the input text file)
                   Also writes a same-named .txt copy next to it for brat.

Which models to use is controlled by --fuzzy (literal_only | literal_plus_fuzzy).
Overlapping spans from different heads are kept as-is (not resolved).

Examples
--------
# Full document → brat (default = statements/data/document.txt)
python token_classifier/predict.py --format brat

# Arbitrary text file → brat
python token_classifier/predict.py --input some.txt --format brat --output preds.ann

# Full document → jsonl (sentence-level, task-spec format)
python token_classifier/predict.py --format jsonl --output preds.jsonl

# Only run one head
python token_classifier/predict.py --format brat --targets deon
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import spacy
import torch
from transformers import AutoModelForTokenClassification, AutoTokenizer

from config import DOC_TXT_PATH, MAX_LEN, MODELS_DIR, SPACY_MODEL, TARGETS
from convert import chapter_boundaries, chapter_of


# -------------------- model loading --------------------

def load_head(target, fuzzy):
    model_dir = MODELS_DIR / f"{target}_{fuzzy}"
    if not model_dir.exists():
        raise FileNotFoundError(f"No trained model at {model_dir} — run train.py first.")
    tok   = AutoTokenizer.from_pretrained(str(model_dir), add_prefix_space=True)
    model = AutoModelForTokenClassification.from_pretrained(str(model_dir))
    model.eval()
    return tok, model


# -------------------- sentence-level inference --------------------

def predict_sentence(words, offsets_local, sent_text, tok, model, threshold=0.5):
    """Returns [{label,start,end,text,score}] with sentence-local offsets.

    `threshold` loosens decoding: if the best non-O class probability for a
    token is >= threshold, that non-O class wins even when O has argmax.
    0.5 ~= argmax behavior; lower values emit more spans."""
    enc = tok(words, is_split_into_words=True, truncation=True,
               max_length=MAX_LEN, return_tensors="pt")
    with torch.no_grad():
        logits = model(**enc).logits[0]           # (seq_len, 3)
    probs    = torch.softmax(logits, dim=-1).cpu().numpy()
    id2label = model.config.id2label
    # Index 0 is "O" per LABEL_NAMES_FOR; 1,2 are B-/I-.
    non_o_idx = np.array([i for i, lbl in id2label.items() if lbl != "O"])
    best_non_o = non_o_idx[probs[:, non_o_idx].argmax(axis=-1)]
    best_non_o_prob = probs[np.arange(len(probs)), best_non_o]
    argmax_ids = probs.argmax(axis=-1)
    pred_ids = np.where(best_non_o_prob >= threshold, best_non_o, argmax_ids)
    word_ids = enc.word_ids(batch_index=0)

    # First subword decides the word-level label.
    word_pred = {}
    for i, wid in enumerate(word_ids):
        if wid is None or wid in word_pred:
            continue
        word_pred[wid] = (id2label[int(pred_ids[i])], float(probs[i, pred_ids[i]]))

    spans = []
    n = len(words)
    i = 0
    while i < n:
        lbl, score = word_pred.get(i, ("O", 0.0))
        if lbl.startswith("B-"):
            tag = lbl[2:]
            j = i + 1
            scores = [score]
            while j < n:
                nlbl, nscore = word_pred.get(j, ("O", 0.0))
                if nlbl == f"I-{tag}":
                    scores.append(nscore)
                    j += 1
                else:
                    break
            s = offsets_local[i][0]
            e = offsets_local[j - 1][1]
            spans.append({"label": tag, "start": s, "end": e,
                          "text": sent_text[s:e],
                          "score": float(np.mean(scores))})
            i = j
        else:
            i += 1
    return spans


# -------------------- writers --------------------

def write_jsonl(iter_rows, out_fh):
    for row in iter_rows:
        out_fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_brat(iter_rows, ann_fh, txt_path, doc_text):
    """One brat .ann with doc-level offsets. Also writes the companion .txt.
    Every prediction from an upstream-selected sentence is emitted — the
    `--chapters` filter upstream decides which sentences count; we don't
    second-guess with per-span clipping here (long Attribute spans often
    straddle a chapter boundary and the clip was silently dropping them)."""
    tid = 1
    for row in iter_rows:
        base = row["_sent_start"]           # doc-level char offset
        for sp in row["spans"]:
            abs_s = base + sp["start"]
            abs_e = base + sp["end"]
            text  = doc_text[abs_s:abs_e].replace("\n", " ")
            ann_fh.write(f"T{tid}\t{sp['label']} {abs_s} {abs_e}\t{text}\n")
            tid += 1
    Path(txt_path).write_text(doc_text, encoding="utf-8")


# -------------------- main --------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input",   type=str, default=str(DOC_TXT_PATH),
                    help=f"Plain text file (default: {DOC_TXT_PATH}).")
    ap.add_argument("--output",  type=str, default=None,
                    help="Output path. Default: predictions/<format>_<fuzzy>.<ext>.")
    ap.add_argument("--format",  choices=["brat", "jsonl"], default="brat")
    ap.add_argument("--fuzzy",   choices=["literal_only", "literal_plus_fuzzy"],
                    default="literal_only",
                    help="Which training variant of the models to load.")
    ap.add_argument("--targets", nargs="+", default=list(TARGETS.keys()),
                    choices=list(TARGETS.keys()),
                    help="Subset of heads to run (default: all three).")
    ap.add_argument("--chapters", nargs="+", default=None,
                    help="Only predict on sentences from these chapter IDs. "
                         "E.g. --chapters 0 I II X. Default: all chapters.")
    ap.add_argument("--threshold", type=float, default=0.5,
                    help="Decoding threshold for non-O classes. If the best "
                         "B-/I- probability for a token is >= threshold it "
                         "wins over O even when O has argmax. 0.5 ~= pure "
                         "argmax; lower = more spans. Try 0.2–0.3 when "
                         "unseen chapters emit nothing.")
    args = ap.parse_args()

    heads = {t: load_head(t, args.fuzzy) for t in args.targets}
    print(f"Loaded heads: {list(heads)} ({args.fuzzy})", file=sys.stderr)

    text = Path(args.input).read_text(encoding="utf-8")
    print(f"Read {len(text):,} chars from {args.input}", file=sys.stderr)
    nlp = spacy.load(SPACY_MODEL, disable=["ner", "lemmatizer"])
    print("Running spaCy sentence split…", file=sys.stderr)
    doc = nlp(text)
    sents = [s for s in doc.sents if any(not t.is_space for t in s)]
    if args.chapters:
        boundaries = chapter_boundaries(text)
        keep = set(args.chapters)
        before = len(sents)
        sents = [s for s in sents if chapter_of(s.start_char, boundaries) in keep]
        print(f"Chapter filter {args.chapters}: kept {len(sents)}/{before} sentences",
              file=sys.stderr)
    print(f"spaCy done: {len(sents)} sentences. Running inference…", file=sys.stderr)

    # Default output path.
    if args.output is None:
        out_dir = Path(__file__).resolve().parent / "predictions"
        out_dir.mkdir(parents=True, exist_ok=True)
        ext = "ann" if args.format == "brat" else "jsonl"
        args.output = str(out_dir / f"predictions_{args.fuzzy}.{ext}")

    rows = []
    n_spans = 0
    import time
    t0 = time.time()
    for i, sent in enumerate(sents):
        words = [tok.text for tok in sent if not tok.is_space]
        if not words:
            continue
        offsets_local = [[tok.idx - sent.start_char,
                           tok.idx - sent.start_char + len(tok.text)]
                          for tok in sent if not tok.is_space]
        sent_text = sent.text
        all_spans = []
        for _target, (tk, model) in heads.items():
            all_spans.extend(predict_sentence(words, offsets_local, sent_text,
                                              tk, model, threshold=args.threshold))
        n_spans += len(all_spans)
        rows.append({"text": sent_text, "spans": all_spans,
                     "_sent_start": sent.start_char})
        if (i + 1) % 25 == 0 or i == len(sents) - 1:
            elapsed = time.time() - t0
            rate    = (i + 1) / elapsed
            eta     = (len(sents) - i - 1) / rate
            print(f"  {i+1:4d}/{len(sents)}  "
                   f"({rate:.1f} sent/s, ETA {eta/60:.1f} min, spans so far: {n_spans})",
                   file=sys.stderr)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.format == "jsonl":
        with open(out_path, "w", encoding="utf-8") as fh:
            # Strip the private key before writing.
            for r in rows:
                clean = {k: v for k, v in r.items() if not k.startswith("_")}
                fh.write(json.dumps(clean, ensure_ascii=False) + "\n")
    else:
        txt_path = out_path.with_suffix(".txt")
        with open(out_path, "w", encoding="utf-8") as ann_fh:
            write_brat(rows, ann_fh, txt_path, text)

    print(f"Wrote {n_spans} spans across {len(rows)} sentences → {out_path}",
          file=sys.stderr)
    if args.format == "brat":
        print(f"Also wrote companion → {out_path.with_suffix('.txt')}",
              file=sys.stderr)


if __name__ == "__main__":
    main()
