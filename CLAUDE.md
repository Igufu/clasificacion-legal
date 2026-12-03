# clasificacion-legal

Institutional Grammar (IG) tagging of a single Chilean legal document, as a
pipeline that goes:

1. hand-tagged Excel → brat standoff aligned to the real document text →
2. INCEPTION import →
3. fine-tuned Spanish legal BERT (RoBERTalex) that predicts IG tags.

The goal of the current phase is step 1→2: take the tags that already exist
in `PLAN_INSUMO.xlsx` and turn them into standoff spans over the actual
decree text, so that INCEPTION can host a review-ready corpus used later to
train the model.

## Document and guide

- **Target document**: DS 31/24, "Establece plan de prevención y
  descontaminación atmosférica para la Región Metropolitana de Santiago".
  Full text lives at `inputs/leychile_raw.xml` and is rebuilt into plain
  text as `statements/data/document.txt` on every pipeline run.
- **Tagging guide**: `inputs/Notas guia_IG2_DS31(1).docx (...).pdf`.
  The Excel follows this guide; the pipeline does not interpret it, it
  only trusts the Excel.
- **Source of truth for tags**: `inputs/PLAN_INSUMO.xlsx`, sheet
  `DECRETO 31`. Columns used:
  - **E** → Attribute
  - **G** → Deontic
  - **I** → DirectObject

Only these three IG roles are in scope right now. Each spreadsheet row =
one statement.

## Literal vs. non-literal

Excel cells are often **not literally in the decree**: they can be
implicit, paraphrased, or marked explicitly with brackets (`[Titulares de]
Buses`, `[deberá]`). The pipeline deliberately only emits spans that can
be anchored to the actual document text:

- **verbatim**: cell matches after whitespace normalization.
- **fuzzy**: cell matches after also folding case + Spanish diacritics
  ("amoniaco" → "amoníaco").
- **non-literal**: bracketed, implicit, or paraphrased — skipped, no span
  emitted, counted in `statements/reports/literacy.json`.

Current literacy (see `statements/reports/literacy.json`): about one third
of cells per role make it into standoff; the remaining ~65% are
non-literal and are intentionally **not** invented onto the text. Do not
try to "fix" that ratio by force-matching — the whole point of the
literacy report is to surface how much of the tagging is implicit, so the
INCEPTION corpus and the model stay honest.

## Repo layout

```
inputs/                raw read-only sources (xlsx, xml, pdf)
statements/
  scripts/             pipeline (excel → spans → brat .ann + reports)
  data/                document.txt, triples.{ann,txt,jsonl}, filtered.*
  reports/             join.csv, edge_cases.csv, literacy.json, summary.md
inception_import/      brat → INCEPTION TSV (WebAnno TSV v3.3)
                       annotation.conf declares Attribute/Deontic/DirectObject
                       + 3 relations (AttrDeontic, AttrObject, DeonticObject)
visualization/         triples_viz.html (arc diagram + full text + ratio)
docs/                  reference material (IG matching notes, LLM-NER paper)
```

`token_classifier/` (training code) is **deleted on the current branch**
— see `git status`. The ML step is reintroduced once the INCEPTION corpus
is stable.

## Pipeline (statements/)

From the repo root, in the project venv:

```
venv/bin/python statements/scripts/build_triples.py
venv/bin/python statements/scripts/validate_report.py
venv/bin/python visualization/visualize_triples.py
```

`validate_report.py` exits non-zero if offsets/ids/endpoints are
inconsistent. See `statements/README.md` for the per-script map.

Key entry points:

- `statements/scripts/build_triples.py` — per-row literal lookup, writes
  `triples.ann` (T + binary R lines), `triples.jsonl` (per-row sidecar
  with cell values, verbatim/fuzzy/non-literal flags, offsets, R ids).
- `statements/scripts/paths.py` — all paths live here; do not hardcode
  elsewhere.
- `inception_import/brat_to_tsv.py` — turns `triples.ann` + `document.txt`
  into the TSV that INCEPTION ingests.

## When working on this repo

- Treat `inputs/` as read-only. Rebuilds of `document.txt` must stay
  byte-equal to the one produced from `leychile_raw.xml` (the loader
  asserts this).
- Keep Attribute / Deontic / DirectObject as the only entity labels and
  the three pair relations as the only relations — these mirror
  `inception_import/annotation.conf` and are what the model will learn.
- Never emit a span for a cell that isn't actually in the document.
  Non-literal cells are a signal, not a bug.
- Prefer brat `.ann` for span outputs (user preference); JSON sidecars
  are fine for metadata.
- Training happens on Colab free T4 via zip upload — any
  reintroduced training code should stay lightweight and avoid shipping
  full model checkpoints.
