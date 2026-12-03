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
  `DECRETO 31`. Columns used (defined once in
  `statements/scripts/ig_schema.py`):
  - **E** → Attribute, **F** → AttributeProperty
  - **G** → Deontic
  - **I** → DirectObject, **K** → DirectObjectProperty
  - **L** → IndirectObject, **N** → IndirectObjectProperty
  - **J**, **M** (Reference to statement) → statement numbers, kept in the
    jsonl sidecar only, never spans.

Only these seven IG roles are in scope right now. Each spreadsheet row =
one statement.

## Literal vs. non-literal

Excel cells are often **not literally in the decree**: they can be
implicit, paraphrased, or marked explicitly with brackets (`[Titulares de]
Buses`, `[deberá]`). The pipeline deliberately only emits spans that can
be anchored to the actual document text:

- **verbatim**: cell matches after whitespace normalization.
- **fuzzy**: cell matches after also folding case + Spanish diacritics
  ("amoniaco" → "amoníaco").
- **partial**: only fragments are in the text — the unbracketed part of a
  bracketed cell (`[Titulares de] Buses` → `buses`; never for Deontic) or
  some pieces of an `[AND]`/`[OR]`/`;` cell. Each fragment is its own span.
- **non-literal**: bracketed-only, implicit, or paraphrased — skipped, no
  span emitted, counted in `statements/reports/literacy.json`.

Spans are shaped for NER training (`statements/scripts/span_rules.py`):
word-aligned, no edge punctuation, no leading article on Attribute /
DirectObject / IndirectObject, occurrence closest to the row's anchor,
identical spans shared, and a bracket-stripped span is dropped when it
overlaps an explicit span of another label. The validator enforces the
boundary rules and that no two spans overlap.

Current literacy (see `statements/reports/literacy.json`): 40–57% of cells
per core role are still non-literal (bracketed `[deberá]`, paraphrased
objects). They are intentionally **not** invented onto the text. Do not
try to "fix" that ratio by force-matching — the whole point of the
literacy report is to surface how much of the tagging is implicit, so the
INCEPTION corpus and the model stay honest. Hand review in INCEpTION is
where missing spans get added (`inception_import/README.md`).

## Repo layout

```
inputs/                raw read-only sources (xlsx, xml, pdf)
statements/
  scripts/             pipeline (excel → spans → brat .ann + reports)
  data/                document.txt, ig_components.{ann,txt,jsonl}, filtered.*
  reports/             join.csv, edge_cases.csv, literacy.json, summary.md
inception_import/      brat → INCEPTION TSV (WebAnno TSV v3.3)
                       annotation.conf declares the 7 entity labels and
                       8 relations of ig_schema.py
visualization/         triples_viz.html (arc diagram + full text + ratio)
docs/                  reference material (IG matching notes, LLM-NER paper)
pipeline_walkthrough.{html,pdf}  how the extraction works (HTML is the source)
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
venv/bin/python inception_import/brat_to_tsv.py    # -> inception_import/*.tsv
```

(Windows: `venv/Scripts/python.exe`.)

`validate_report.py` exits non-zero if offsets/ids/endpoints are
inconsistent. See `statements/README.md` for the per-script map.

Key entry points:

- `statements/scripts/ig_schema.py` — the roles (label ↔ Excel column)
  and relations. Extractor, validator and viz all read it.
- All `ig_components.*` outputs (`.ann`, `_spans.ann`, `.txt`, `.jsonl`)
  start at "CAPÍTULO III:" — the preamble and chapters I–II have no coded
  statements. Their offsets are relative to that text;
  `statements/data/ig_components_offset.json` (`start_offset`) gives the
  shift back to `document.txt`, which stays the full decree.
- `statements/scripts/span_rules.py` — how one cell becomes spans (NER
  boundary rules).
- `statements/scripts/build_triples.py` — per-row literal lookup, writes
  `ig_components.ann` (all T + binary R lines in one standoff file) and
  `ig_components_spans.ann` (same T lines and ids, no R lines — the
  NER view), and `ig_components.jsonl` (per-row sidecar with cell values,
  verbatim/fuzzy/non-literal flags, offsets, R ids, statement refs).
- `statements/scripts/paths.py` — all paths live here; do not hardcode
  elsewhere.
- `inception_import/brat_to_tsv.py` — turns `ig_components.ann` + `.txt`
  into WebAnno TSV 3.3 (one sentence per line, punctuation as its own
  token, round-trip checked; TSV offsets = `.ann` offsets).
  `inception_import/README.md` has the
  INCEpTION project setup and review workflow. Once hand review starts,
  the INCEpTION copy is the source of truth — never re-import over it.

## When working on this repo

- Treat `inputs/` as read-only. Rebuilds of `document.txt` must stay
  byte-equal to the one produced from `leychile_raw.xml` (the loader
  asserts this).
- The entity labels and relations are exactly those in `ig_schema.py`;
  keep `inception_import/annotation.conf` in sync with it by hand — that
  is what INCEpTION and later the model will learn.
- `.gitattributes` forces LF on .txt/.ann/.tsv/...; offsets break on a
  CRLF checkout (Windows `core.autocrlf=true`).
- Never emit a span for a cell that isn't actually in the document.
  Non-literal cells are a signal, not a bug.
- Prefer brat `.ann` for span outputs (user preference); JSON sidecars
  are fine for metadata.
- Training happens on Colab free T4 via zip upload — any
  reintroduced training code should stay lightweight and avoid shipping
  full model checkpoints.
