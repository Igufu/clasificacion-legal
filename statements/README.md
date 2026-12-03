# statements

Per-row literal extraction of Institutional-Grammar components from
`PLAN_INSUMO.xlsx`, encoded in one brat standoff file
(`data/ig_components.ann`) as T lines plus binary relation lines. Roles and
relations are defined once in `scripts/ig_schema.py`. All inputs sit in `../inputs/`, all intermediate text and brat
files sit in `data/`, all reports in `reports/`, and the HTML viz lives
in `../visualization/`.

## What the pipeline does

For every row of the sheet `DECRETO 31`:

1. Locate the statement's text inside the official document
   (`find_statement_span` from `tag_attribute.py`; if the Raw Statement
   carries table placeholders or typos, anchor it by its longest matching
   prefix + suffix — `statement_match: anchored` in the jsonl).
2. For each role cell (E Attribute, F Attribute Property, G Deontic,
   I Direct Object, K Direct Object Property, L Indirect Object,
   N Indirect Object Property), look up the cell value **literally** inside
   that statement's text (whitespace, case and accents folded). Rules in
   `scripts/span_rules.py`: `[AND]`/`[OR]`/`;` cells are split into
   fragments; bracketed words are implicit and never looked up, but the
   unbracketed rest is (`[Titulares de] Buses` → `buses`, not for Deontic);
   spans are word-aligned, edge punctuation and leading articles trimmed;
   repeated text → occurrence closest to the anchor component. Columns
   J / M (Reference to statement) are copied to the jsonl only.
3. If the value is found verbatim or after case / Spanish-accent
   folding, emit one brat T line and tag it `tier=verbatim|fuzzy` in the
   jsonl sidecar. If not, the cell is counted in a non-literal ratio and
   no span is written.
4. For every relation in the schema whose two endpoints are literal in
   the same row, emit a brat binary relation. No deontic trigger; no
   events. A property whose head isn't literal keeps its span but gets no
   relation (flagged `orphan_property`).

Relation labels:

| label | arg1 | arg2 |
|---|---|---|
| `AttrDeontic`          | Attribute      | Deontic |
| `AttrObject`           | Attribute      | DirectObject |
| `DeonticObject`        | Deontic        | DirectObject |
| `AttrIndObject`        | Attribute      | IndirectObject |
| `DeonticIndObject`     | Deontic        | IndirectObject |
| `AttrHasProperty`      | Attribute      | AttributeProperty |
| `ObjectHasProperty`    | DirectObject   | DirectObjectProperty |
| `IndObjectHasProperty` | IndirectObject | IndirectObjectProperty |

## Rerun

From the repo root, with the project venv:

```
venv/bin/python statements/scripts/build_triples.py
venv/bin/python statements/scripts/validate_report.py
venv/bin/python visualization/visualize_triples.py
venv/bin/python inception_import/brat_to_tsv.py
```

`validate_report.py` exits non-zero if any check fails.

`filter_ann.py` is a standalone helper that filters a `standoff_comp.ann`
file down to Attribute / Deontic / DirectObject. The source `.ann` is no
longer shipped (we deleted the old annotation set); point
`paths.SOURCE_ANN_PATH` at a copy if you want to re-run it.

## Inputs (read-only)

| File | Used for |
|---|---|
| `../inputs/PLAN_INSUMO.xlsx`, sheet `DECRETO 31` | Columns E, F, G, I, J, K, L, M, N per Statement No. (see `ig_schema.py`). |
| `../inputs/leychile_raw.xml` → `data/document.txt` | Source text; rebuilt from XML on every run and checked equal to `document.txt`. |

## Scripts (`scripts/`)

| File | Job |
|---|---|
| `paths.py` | Central path configuration. |
| `brat_io.py` | brat .ann reader/writer (CRLF-safe); document loader that re-derives the text from `leychile_raw.xml` and asserts it matches `document.txt`. |
| `ig_schema.py` | Roles (label ↔ Excel column) and relations. Single source of truth. |
| `span_rules.py` | Cell → spans: fragments, bracket remainder, word alignment, edge trimming, occurrence choice. |
| `build_triples.py` | Per-row literal lookup for every role, binary R lines between related literal spans, jsonl sidecar, join / edge-cases CSVs, literacy JSON. |
| `validate_report.py` | T offset/text, id consecutiveness, R endpoint labels, R endpoints on the same statement row, jsonl consistency; writes `summary.md`. |
| `filter_ann.py` | Standalone (not in the triples pipeline). |
| `excel_to_json.py` | Reads `PLAN_INSUMO.xlsx` into `statements.json`. |
| `document_extractor.py` | Rebuilds `document.txt` from `leychile_raw.xml`. |
| `matching.py`, `tag_attribute.py`, `tag_object.py`, `tag_deontic.py`, `merge_literals.py` | Helpers (span location, text normalization, fragment splitting, regex) reused by `build_triples.py`. |

## Outputs

| File | Content |
|---|---|
| `data/ig_components.ann` (+ `.txt`) | T lines grouped by role in schema order (each in statement order), then R lines. The `.txt` is `document.txt` from "CAPÍTULO III:" on (preamble and chapters I–II have no coded statements); all offsets in `ig_components.*` refer to it. |
| `data/ig_components_offset.json` | `start_offset` of that text inside `document.txt` (add it to get document offsets). The validator checks `ig_components.txt == document.txt[start_offset:]`. |
| `data/ig_components_spans.ann` (+ `.txt`) | Same T lines and ids as `ig_components.ann`, no R lines: the spans-only (NER) view. The validator checks they match. |
| `data/ig_components.jsonl` | One line per Excel row with any role cell: `statement_span` / `statement_match`, `roles.<role>` = excel/literal/tier/mode/reason + `spans` [{tid, span, text, fragment, match, adjust}] + `missing_fragments`, `references` (J/M), and the row's R ids. |
| `data/filtered.ann` / `filtered.txt` / `filtered_id_map.csv` | Output of `filter_ann.py` (standalone). |
| `data/document.txt` | Source text used by the whole pipeline. |
| `reports/join.csv` | Per Excel row: literal count, relation count, per-role excel/literal/tid/text/reason. |
| `reports/edge_cases.csv` | `non_literal` / `empty_cell` (core roles only) / `bracket_stripped` / `split` / `ambiguous` / `snapped` / `conflict_dropped` / `orphan_property` flags — the review list for INCEpTION. |
| `reports/literacy.json` | Per-role literal / non-literal counts (+ why: bracketed, logical marker, not found, statement not found); relation counts; status counts. Read by the HTML. |
| `reports/validation.json`, `reports/summary.md` | Validator log and human-readable summary. |
| `../visualization/triples_viz.html` | Arc diagrams + annotated full text + non-literal ratio banner. |

The `.txt` copies exist because brat needs a same-named text file next
to each `.ann`.
