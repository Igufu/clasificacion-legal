# token_classifier

Three independent token-classification heads fine-tuned from
[`PlanTL-GOB-ES/RoBERTalex`](https://huggingface.co/PlanTL-GOB-ES/RoBERTalex),
one per class — Deontic, Attribute, DirectObject — following the HF LLM
course Ch. 7.2 recipe.

## Data

The source of truth is `../statements/data/triples.ann` + its sidecar
`triples.jsonl`. The sidecar carries each span's `tier` field, which is
how we distinguish:

- **verbatim** (= LITERAL): Excel cell matches the document text exactly,
  modulo whitespace. 299 spans across A/D/O.
- **fuzzy**: match required Spanish-accent / case folding. 36 spans.

The `--fuzzy` flag on `train.py` picks the training label set
(`literal_only` or `literal_plus_fuzzy`). Val/test always use literal
spans only, so both runs are scored against the same gold labels.

## Pipeline

```
convert.py   .ann + document.txt       → data/dataset.jsonl + misalignments.csv
train.py     dataset.jsonl + model     → models/<target>_<fuzzy>/
evaluate.py  trained model             → results/results_table.md
predict.py   raw text + 3 models       → stdout JSONL per sentence
```

### 0. Dependencies

```
pip install transformers datasets torch accelerate seqeval spacy
python -m spacy download es_core_news_sm
```

### 1. Build the dataset

```
python token_classifier/convert.py
```

Produces `data/dataset.jsonl` (one JSON row per sentence) and
`data/misalignments.csv` (spans whose boundaries fell mid-word; snapped
to the nearest word boundary — logged, never dropped).

### 2. Smoke test

```
python token_classifier/train.py --target deon --fuzzy literal_only --smoke-test
```

5 training steps on 20 sentences. Confirms the model loads, the labels
are 3 (O / B-X / I-X), and the data collator works.

### 3. Full training (6 runs: 3 targets × 2 fuzzy settings)

```
for t in deon attr obj; do
  for f in literal_only literal_plus_fuzzy; do
    python token_classifier/train.py --target "$t" --fuzzy "$f"
  done
done
```

Each run writes to `models/<target>_<fuzzy>/` with the final HF model,
tokenizer, and a `metrics.json` holding val/test metrics.

### 4. Compare all runs

```
python token_classifier/evaluate.py --all
```

Writes `results/results_table.md` (strict span F1 + relaxed overlap F1
per model) and `results/results.json`.

### 5. Inference on raw text

```
python token_classifier/predict.py --input some.txt --output preds.jsonl
```

Each line is `{"text": "...", "spans": [{"label","start","end","text","score"}]}`.
Overlapping spans from different heads are not resolved; the consumer
decides.

## Split

Only one source document in the repo, so "split by document" is
approximated by **split by chapter** (CAPÍTULO I … XIV + preamble "0").
Fixed seed = `config.RANDOM_SEED`. 70 / 15 / 15. The three target
classes share the exact same chapter buckets (cached to
`data/split.json`).

## Notes

- Base tokenizer loaded with `add_prefix_space=True` as the task
  requires (RoBERTa needs this when `is_split_into_words=True`).
- `AutoModelForTokenClassification` is instantiated with
  `num_labels=3`, `id2label`, `label2id`; the training script asserts
  `num_labels == 3`.
- Spans whose character boundaries land mid-word are snapped to the
  nearest word boundary (and the snap is logged to
  `data/misalignments.csv`). There were 5 such spans in the current
  triples set, all one character off.
- Subword alignment: the first subword of each word carries the full
  BIO tag; subsequent subwords get the `I-` form of the same tag so the
  BIO sequence remains valid at train time.
- Nothing is pushed to the HF Hub.
