"""Validate ig_components.ann / ig_components.jsonl / literacy.json and
write reports/summary.md.

Checks:
  - every T line: document.txt[start:end] == text, no newline, label one of
    ig_schema.ENTITY_LABELS, no duplicate (label, start, end).
  - NER boundaries: every T starts and ends on a word boundary and has no
    leading/trailing whitespace or `.,;:` (see span_rules.py).
  - T and R ids consecutive; no unparsed lines; no dangling references.
  - every R line is a binary relation whose arg labels match
    ig_schema.RELATION_ARG_LABELS, both args point at T lines created from
    the same statement row (via the jsonl sidecar).
  - the jsonl rows agree with the .ann for every span and every relation
    they declare, and every row with a literal span has a T id for it.

Writes:
  reports/validation.json
  reports/summary.md
"""

import csv
import json
import sys
from collections import Counter, defaultdict

from paths import (
    EDGE_CASES_CSV_PATH,
    JOIN_CSV_PATH,
    LITERACY_JSON_PATH,
    SUMMARY_MD_PATH,
    IG_ANN_PATH,
    IG_JSONL_PATH,
    IG_OFFSET_JSON_PATH,
    IG_SPANS_ANN_PATH,
    IG_SPANS_TXT_PATH,
    IG_TXT_PATH,
    VALIDATION_JSON_PATH,
)
from brat_io import load_document_text, read_ann
from ig_schema import ENTITY_LABELS as KEEP_LABELS
from ig_schema import RELATION_ARG_LABELS
from ig_schema import ROLE_KEYS as ROLE_ORDER
from span_rules import EDGE_CHARS


def check_ann(ann, doc_text):
    errors = []
    if ann["other"]:
        errors.append(f"{len(ann['other'])} unparsed lines")
    if ann["events"] or ann["attributes"]:
        errors.append("unexpected E/A lines (binary-relation version has only T/R)")
    tids = [e["tid"] for e in ann["entities"]]
    if tids != list(range(1, len(tids) + 1)):
        errors.append("T ids are not consecutive")
    rids = [r["rid"] for r in ann["relations"]]
    if rids != list(range(1, len(rids) + 1)):
        errors.append("R ids are not consecutive")

    tid_label = {}
    for e in ann["entities"]:
        tid_label[e["tid"]] = e["label"]
        if e["label"] not in KEEP_LABELS:
            errors.append(f"T{e['tid']}: label {e['label']} not in {KEEP_LABELS}")
        if "\n" in e["text"] or "\r" in e["text"]:
            errors.append(f"T{e['tid']}: text contains a newline")
        if doc_text[e["start"]:e["end"]] != e["text"]:
            errors.append(
                f"T{e['tid']}: doc[{e['start']}:{e['end']}]="
                f"{doc_text[e['start']:e['end']]!r} != {e['text']!r}"
            )

    keys = Counter((e["label"], e["start"], e["end"]) for e in ann["entities"])
    dups = [k for k, v in keys.items() if v > 1]
    if dups:
        errors.append(f"{len(dups)} duplicate (label, start, end) T lines, e.g. {dups[0]}")

    for e in ann["entities"]:
        s, t = e["start"], e["end"]
        if s >= t:
            errors.append(f"T{e['tid']}: empty span")
            continue
        if s > 0 and doc_text[s - 1].isalnum() and doc_text[s].isalnum():
            errors.append(f"T{e['tid']}: starts mid-word ({doc_text[max(0, s - 5):t]!r})")
        if t < len(doc_text) and doc_text[t].isalnum() and doc_text[t - 1].isalnum():
            errors.append(f"T{e['tid']}: ends mid-word ({doc_text[s:t + 5]!r})")
        if doc_text[s] in EDGE_CHARS or doc_text[t - 1] in EDGE_CHARS:
            errors.append(f"T{e['tid']}: whitespace/punctuation at the edge ({e['text']!r})")

    for r in ann["relations"]:
        expected = RELATION_ARG_LABELS.get(r["label"])
        if expected is None:
            errors.append(f"R{r['rid']}: unknown label {r['label']}")
            continue
        got = (tid_label.get(r["arg1"]), tid_label.get(r["arg2"]))
        if got != expected:
            errors.append(
                f"R{r['rid']} {r['label']}: arg labels {got} != expected {expected}"
            )
    return errors


def check_jsonl(ann, jsonl_rows):
    errors = []
    ents = {e["tid"]: e for e in ann["entities"]}
    rels = {r["rid"]: r for r in ann["relations"]}

    # A T can be shared by several rows (same label + offsets named twice).
    stmts_of_tid = defaultdict(set)
    for row in jsonl_rows:
        n = row["statement_no"]
        for role in ROLE_ORDER:
            info = row["roles"][role]
            if info["literal"] != bool(info["spans"]):
                errors.append(f"stmt {n}: {role} literal flag disagrees with its spans")
            for sp in info["spans"]:
                tid = int(sp["tid"][1:])
                e = ents.get(tid)
                if e is None:
                    errors.append(f"stmt {n}: {role} {sp['tid']} missing from .ann")
                    continue
                if sp["span"] != [e["start"], e["end"]] or sp["text"] != e["text"]:
                    errors.append(f"stmt {n}: {role} {sp['tid']} span/text differs from .ann")
                stmts_of_tid[tid].add(n)

    # Every T must be claimed by at least one jsonl row.
    unclaimed = sorted(set(ents) - set(stmts_of_tid))
    if unclaimed:
        errors.append(f"T lines not referenced by any jsonl row: {unclaimed[:5]}... ({len(unclaimed)} total)")

    # Every R endpoint must come from the same statement row.
    for row in jsonl_rows:
        for rel in row.get("relations", []):
            r = rels.get(int(rel["rid"][1:]))
            if r is None:
                errors.append(f"stmt {row['statement_no']}: {rel['rid']} missing from .ann")
                continue
            if f"T{r['arg1']}" != rel["arg1"] or f"T{r['arg2']}" != rel["arg2"]:
                errors.append(f"stmt {row['statement_no']}: {rel['rid']} args mismatch")
            n = row["statement_no"]
            if n not in stmts_of_tid.get(r["arg1"], ()) or n not in stmts_of_tid.get(r["arg2"], ()):
                errors.append(f"stmt {row['statement_no']}: {rel['rid']} crosses statement boundary")
    return errors


def overlapping_pairs(ann, jsonl_rows):
    """Informational (not an error): any two T lines whose character ranges
    overlap, across the whole file. Flat (BIO) NER can't hold both, so these
    must be resolved when exporting for training."""
    stmts = defaultdict(set)
    for row in jsonl_rows:
        for info in row["roles"].values():
            for sp in info["spans"]:
                stmts[int(sp["tid"][1:])].add(row["statement_no"])
    ents = sorted(ann["entities"], key=lambda e: (e["start"], e["end"]))
    out = []
    for i, ea in enumerate(ents):
        for eb in ents[i + 1:]:
            if eb["start"] >= ea["end"]:
                break
            out.append({"stmt_no": ",".join(str(n) for n in sorted(stmts[ea["tid"]] | stmts[eb["tid"]])),
                        "a": f"T{ea['tid']} {ea['label']}", "b": f"T{eb['tid']} {eb['label']}",
                        "a_text": ea["text"], "b_text": eb["text"]})
    return out


def md_table(rows, cols):
    def cell(v):
        return str(v).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(cell(r.get(c, "")) for c in cols) + " |" for r in rows]
    return out


def details(title, lines):
    return ["<details>", f"<summary>{title}</summary>", ""] + lines + ["", "</details>", ""]


def write_summary(ann, jsonl_rows, join_rows, edge_rows, literacy, errors):
    status = Counter(r["status"] for r in join_rows)
    rel_by_label = Counter(r["label"] for r in ann["relations"])
    entity_by_label = Counter(e["label"] for e in ann["entities"])

    L = ["# IG components summary", ""]
    L += [
        "Each Excel row is mapped to the statement it describes; its Attribute, "
        "Attribute Property, Deontic, Direct Object (+ Property) and Indirect "
        "Object (+ Property) cells are looked up in the statement's own "
        "text, allowing whitespace / case / Spanish accent differences "
        "(so Excel `amoniaco` matches `amoníaco`). Bracketed cells "
        "contribute only their unbracketed part (`[Titulares de] Buses` -> "
        "`Buses`; never for Deontic), and `[AND]`/`[OR]`/`;` cells are split into "
        "fragments. Spans are word-aligned and trimmed (see `span_rules.py`). "
        "Any cell that still can't be found is dropped and counted as "
        "non-literal below. Spans of the same row are linked by binary relations: "
        + ", ".join(RELATION_ARG_LABELS) + ".",
        "",
        f"**Validation: {'PASSED' if not errors else f'FAILED ({len(errors)} errors)'}**",
        "",
    ]
    if errors:
        L += ["## Validation errors", ""] + [f"- {e}" for e in errors] + [""]

    L += ["## Row outcomes", ""]
    L += md_table(
        [
            {"status": "complete (Attribute + Deontic + DirectObject literal)", "rows": status.get("complete", 0)},
            {"status": "partial (2+ literal roles, core not complete)",         "rows": status.get("partial", 0)},
            {"status": "single (1 literal role)",                               "rows": status.get("single", 0)},
            {"status": "no literal span (row kept text, no spans)",             "rows": status.get("no_literal_span", 0)},
            {"status": "all role cells empty (skipped)",                        "rows": status.get("all_cells_empty", 0)},
            {"status": "**Excel rows total**",                        "rows": len(join_rows)},
        ],
        ["status", "rows"],
    ) + [""]

    L += ["## Literal vs. non-literal per role", ""]
    L += [
        "A cell is **non-literal** when it is bracketed (implicit value) or "
        "when it is non-bracketed but doesn't appear in the statement's text "
        "even after whitespace / case / accent folding. Empty cells are "
        "excluded from the ratio.",
        "",
    ]
    cols = ["role", "with value", "verbatim", "fuzzy", "partial", "non-literal",
            "non-literal ratio", "spans", "empty cells"]
    L += md_table(
        [
            {
                "role": d["label"],
                "with value": d["with_value"],
                "verbatim": d["verbatim"],
                "fuzzy": d["fuzzy"],
                "partial": d["partial"],
                "non-literal": d["non_literal"],
                "non-literal ratio": f"{d['non_literal_ratio']:.1%}" if d["with_value"] else "n/a",
                "spans": d["spans"],
                "empty cells": d["empty"],
            }
            for role in ROLE_ORDER
            for d in [literacy["roles"][role]]
        ],
        cols,
    ) + [""]
    L += [f"Statement location: {literacy['statement_match']}", ""]

    L += ["## Spans and relations written", ""]
    rows = [
        {"kind": lbl, "count": entity_by_label.get(lbl, 0)}
        for lbl in KEEP_LABELS
    ]
    rows.append({"kind": "**T total**", "count": len(ann["entities"])})
    for label in RELATION_ARG_LABELS:
        rows.append({"kind": f"R {label}", "count": rel_by_label.get(label, 0)})
    rows.append({"kind": "**R total**", "count": len(ann["relations"])})
    L += md_table(rows, ["kind", "count"]) + [""]

    L += ["## Non-literal rows", ""]
    L += [
        "Non-bracketed Excel cells that still don't appear literally in the "
        "statement text, grouped by role. Full per-row detail: "
        "`reports/join.csv`, `reports/edge_cases.csv`.",
        "",
    ]
    missed = defaultdict(list)
    for row in jsonl_rows:
        for role in ROLE_ORDER:
            excel = row["roles"][role]["excel"]
            if excel is None or "[" in excel:
                continue
            if row["roles"][role]["literal"]:
                continue
            missed[role].append({
                "stmt_no": row["statement_no"],
                "excel_value": excel,
            })
    for role in ROLE_ORDER:
        rs = missed[role]
        if not rs:
            continue
        L += details(f"{role} ({len(rs)})", md_table(rs, ["stmt_no", "excel_value"]))

    L += ["## Bracketed (implicit) cells with no span", ""]
    L += [
        "Bracketed cells whose explicit remainder (if any) is not in the text; "
        "counted here for reference.",
        "",
    ]
    bracketed = defaultdict(list)
    for row in jsonl_rows:
        for role in ROLE_ORDER:
            excel = row["roles"][role]["excel"]
            if excel and "[" in excel and not row["roles"][role]["literal"]:
                bracketed[role].append({"stmt_no": row["statement_no"], "excel_value": excel})
    for role in ROLE_ORDER:
        rs = bracketed[role]
        if not rs:
            continue
        L += details(f"{role} ({len(rs)})", md_table(rs, ["stmt_no", "excel_value"]))

    for kind, title, note in (
        ("split", "Split cells", "Cells split on `[AND]`/`[OR]`/`;` into fragment spans."),
        ("bracket_stripped", "Bracket-stripped cells", "Only the explicit (unbracketed) part is tagged."),
        ("snapped", "Spans extended to the end of a word", "The Excel cell stopped mid-word."),
        ("ambiguous", "Several occurrences in the paragraph", "The one closest to the anchor span was used; check in INCEpTION."),
    ):
        rows_k = [r for r in edge_rows if r["kind"] == kind]
        L += [f"## {title}", "", note, ""]
        if rows_k:
            L += details(f"{kind} ({len(rows_k)})",
                         md_table(rows_k, ["stmt_no", "element", "excel_value", "tid", "note"]))

    L += ["## Orphan properties", "",
          "Property spans that are literal while their head (Attribute / "
          "DirectObject / IndirectObject) is not. The span is kept; it just has "
          "no HasProperty relation.", ""]
    orphans = [r for r in edge_rows if r["kind"] == "orphan_property"]
    if orphans:
        L += details(
            f"orphan properties ({len(orphans)})",
            md_table(orphans, ["stmt_no", "element", "excel_value", "tid"]),
        )

    overlaps = overlapping_pairs(ann, jsonl_rows)
    L += ["## Overlapping spans", "",
          "Pairs of T lines whose character ranges overlap. Legal in brat and in "
          "INCEpTION (layer overlap = any), but flat BIO NER can hold only one, so "
          "review these in INCEpTION.", ""]
    if overlaps:
        L += details(
            f"overlapping pairs ({len(overlaps)})",
            md_table(overlaps, ["stmt_no", "a", "b", "a_text", "b_text"]),
        )

    with open(SUMMARY_MD_PATH, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(L) + "\n")


def main():
    # Offsets in ig_components.* refer to ig_components.txt, which must be
    # document.txt (rebuilt from the XML) from the stored offset on.
    full_text = load_document_text()
    with open(IG_OFFSET_JSON_PATH, encoding="utf-8") as f:
        cut = json.load(f)["start_offset"]
    doc_text = full_text[cut:]
    pre_errors = []
    for path in (IG_TXT_PATH, IG_SPANS_TXT_PATH):
        if path.read_text(encoding="utf-8") != doc_text:
            pre_errors.append(f"{path.name} != document.txt[{cut}:]")
    ann = read_ann(IG_ANN_PATH)
    with open(IG_JSONL_PATH, encoding="utf-8") as f:
        jsonl_rows = [json.loads(line) for line in f]
    with open(JOIN_CSV_PATH, encoding="utf-8", newline="") as f:
        join_rows = list(csv.DictReader(f))
    with open(EDGE_CASES_CSV_PATH, encoding="utf-8", newline="") as f:
        edge_rows = list(csv.DictReader(f))
    with open(LITERACY_JSON_PATH, encoding="utf-8") as f:
        literacy = json.load(f)

    errors = pre_errors + check_ann(ann, doc_text) + check_jsonl(ann, jsonl_rows)
    spans_ann = read_ann(IG_SPANS_ANN_PATH)
    if spans_ann["relations"] or spans_ann["other"] or spans_ann["entities"] != ann["entities"]:
        errors.append(f"{IG_SPANS_ANN_PATH.name} is not exactly the T lines of {IG_ANN_PATH.name}")

    with open(VALIDATION_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "passed": not errors,
                "entities": len(ann["entities"]),
                "relations": len(ann["relations"]),
                "jsonl_rows": len(jsonl_rows),
                "errors": errors,
            },
            f, ensure_ascii=False, indent=2,
        )

    write_summary(ann, jsonl_rows, join_rows, edge_rows, literacy, errors)

    print(f"Entities: {len(ann['entities'])}, relations: {len(ann['relations'])}, "
          f"jsonl rows: {len(jsonl_rows)}")
    print("Validation PASSED" if not errors else f"Validation FAILED: {len(errors)} errors")
    for e in errors[:20]:
        print(f"  {e}")
    print(f"-> {SUMMARY_MD_PATH}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
