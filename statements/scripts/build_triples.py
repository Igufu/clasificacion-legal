"""For each row of PLAN_INSUMO.xlsx: locate the statement in the official
document, look up every IG component cell (see ig_schema.ROLES) in that
statement's own text, and write all of them into ONE brat standoff file:
one T line per span plus one binary R line per related pair of spans in the
same row.

Entity labels (Excel column):
  Attribute (E), AttributeProperty (F), Deontic (G),
  DirectObject (I), DirectObjectProperty (K),
  IndirectObject (L), IndirectObjectProperty (N)

Relations (see ig_schema.RELATIONS), only between spans of the same row:
  AttrDeontic, AttrObject, DeonticObject, AttrIndObject, DeonticIndObject,
  AttrHasProperty, ObjectHasProperty, IndObjectHasProperty

How a cell becomes spans is in span_rules.py (fragments, explicit part of
bracketed cells, word alignment, edge trimming, occurrence choice). Cells
whose text is not in the paragraph produce no span and are counted in
reports/literacy.json -- nothing is invented.

Columns J / M ("Reference to statement") hold statement numbers, not text:
they are copied into the jsonl sidecar and never become spans.

Cell tiers:
  verbatim     whole cell found, only whitespace differs
  fuzzy        whole cell found after case / accent folding
  partial      found only as fragments: the explicit part of a bracketed
               cell and/or some pieces of an [AND]/[OR]/';' cell
  non_literal  nothing found (bracketed only, paraphrased, or the
               statement paragraph itself was not located)

Outputs:
  data/ig_components.ann    T + R lines (the single standoff file)
  data/ig_components.txt    document.txt from "CAPÍTULO III:" on (the preamble and
                            chapters I-II have no coded statements); every
                            offset in ig_components.* refers to this text
  data/ig_components_offset.json  where that text starts in document.txt
  data/ig_components_spans.ann (+ .txt)   same T lines and ids, no R lines (NER)
  data/ig_components.jsonl  one row per Excel row with any non-empty role cell
  reports/join.csv          per-row: what was found, what was dropped
  reports/edge_cases.csv    per-cell flags for review
  reports/literacy.json     per-role counts for the UI and summary
"""

import bisect
import csv
import json
import re
from collections import Counter

import openpyxl

from paths import (
    EDGE_CASES_CSV_PATH,
    IG_ANN_PATH,
    IG_JSONL_PATH,
    IG_OFFSET_JSON_PATH,
    IG_SPANS_ANN_PATH,
    IG_SPANS_TXT_PATH,
    IG_TXT_PATH,
    JOIN_CSV_PATH,
    LITERACY_JSON_PATH,
    XLSX_PATH,
    ensure_outputs_dir,
)
from brat_io import load_document_text, t_line, write_doc_copy, write_lines
from excel_to_json import SHEET_NAME, extract_statements, find_columns
from ig_schema import (
    COLUMN_OF,
    CORE_ROLES,
    LABEL_OF,
    PROPERTY_HEAD,
    REFERENCE_COLUMNS,
    RELATIONS,
    ROLE_KEYS,
)
from matching import build_doc_folded, normalize_with_map
from span_rules import (
    ANCHOR_OF,
    RESOLVE_ORDER,
    fold,
    fragments_of,
    locate_fragment,
)
from tag_attribute import find_statement_span

REASON_EMPTY     = "empty cell"
REASON_NO_STMT   = "statement span not found in document"
REASON_BRACKETED = "bracketed (implicit) Excel value"
REASON_NOT_FOUND = ("Excel value not found in statement, even after "
                    "whitespace / case / accent folding")
REASON_CONFLICT  = ("bracketed; its explicit part overlaps a span another "
                    "component tags explicitly")

# Statement anchoring (fallback when the Raw Statement isn't in the text as
# a whole, e.g. it carries a `[Tabla III-7: ...]` placeholder or a typo).
MIN_PREFIX = 60
MIN_SUFFIX = 30
MAX_LINE_SNAP = 200

# Output text (ig_components.txt and every offset in ig_components.*) starts
# here: the preamble and chapters I-II have no coded statements.
ANNOTATED_FROM = "CAPÍTULO III:"


# --- Statement location ------------------------------------------------------

def _longest(found, n, min_len):
    """Largest k in [min_len, n] with found(k) true, assuming monotonicity."""
    if n < min_len or not found(min_len):
        return 0
    lo, hi = min_len, n
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if found(mid):
            lo = mid
        else:
            hi = mid - 1
    return lo


def anchor_statement(doc_text, doc_folded, f2o, raw, cursor):
    """Locate a paragraph from the longest folded prefix of its Raw Statement
    and the longest suffix that follows it. Only the bracket characters are
    dropped: coders bracket table captions (`[Tabla VI-15: ...]`) that do
    appear in the text right after the paragraph. Without a usable suffix
    the end is estimated from the Raw Statement length and cut at the next
    line break (paragraphs in document.txt are one line each)."""
    raw_f = fold(raw.replace("[", " ").replace("]", " "))
    if len(raw_f) < MIN_PREFIX:
        return None
    from_f = bisect.bisect_left(f2o, cursor)

    def pos_of(sub):
        i = doc_folded.find(sub, from_f)
        return i if i != -1 else doc_folded.find(sub)

    k = _longest(lambda m: pos_of(raw_f[:m]) != -1, len(raw_f), MIN_PREFIX)
    if not k:
        return None
    start_f = pos_of(raw_f[:k])
    window_end = min(len(doc_folded), start_f + int(1.3 * len(raw_f)) + 200)

    def suffix_pos(m):
        return doc_folded.find(raw_f[-m:], start_f + k - 1, window_end)

    start = f2o[start_f]
    if k == len(raw_f):
        return start, f2o[start_f + k - 1] + 1
    j = _longest(lambda m: suffix_pos(m) != -1, len(raw_f) - k, MIN_SUFFIX)
    if j:
        return start, f2o[suffix_pos(j) + j - 1] + 1
    est = f2o[min(len(f2o) - 1, start_f + len(raw_f) - 1)] + 1
    nl = doc_text.find("\n", est)
    return start, (nl if 0 <= nl - est <= MAX_LINE_SNAP else est)


def compute_statement_spans(doc_text, statements):
    """Walk statements in order with a cursor that advances past each hit.
    Returns {stmt_no: ((start, end) | None, how)}."""
    doc_norm, doc_norm_map = normalize_with_map(doc_text)
    doc_folded, f2o = build_doc_folded(doc_text)
    out = {}
    cursor = 0
    for stmt in statements:
        raw = stmt["raw_statement"]
        span = find_statement_span(doc_text, doc_norm, doc_norm_map, raw, cursor)
        how = "exact"
        if span is None:
            span = anchor_statement(doc_text, doc_folded, f2o, raw, cursor)
            how = "anchored"
        if span is None:
            how = "not_found"
        else:
            cursor = span[1]
        out[stmt["stmt_no"]] = (span, how)
    return out


# --- Excel -------------------------------------------------------------------

def load_statements():
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True, rich_text=True)
    ws = wb[SHEET_NAME]
    statements = extract_statements(ws, find_columns(ws))
    statements.sort(key=lambda s: s["stmt_no"])
    return statements


def excel_value(stmt, role):
    """Whitespace-collapsed Excel cell for `role` on this row (None if blank)."""
    raw = stmt.get(role)
    if raw is None:
        return None
    value, _ = normalize_with_map(raw)
    return value or None


# --- Cell -> spans -----------------------------------------------------------

def _match_tier(excel_val, matched_text):
    """verbatim = only whitespace differs; fuzzy = needed case/accent folding."""
    e, _ = normalize_with_map(excel_val)
    m, _ = normalize_with_map(matched_text)
    return "verbatim" if e == m else "fuzzy"


def classify_cell(stmt, role, stmt_span, doc_text, anchor):
    value = excel_value(stmt, role)
    base = {"value": value, "literal": False, "tier": "non_literal",
            "reason": "", "mode": None, "spans": [], "missing_fragments": []}
    if value is None:
        return {**base, "reason": REASON_EMPTY}
    if stmt_span is None:
        return {**base, "reason": REASON_NO_STMT}

    frags, mode = fragments_of(stmt[role], role)
    if mode == "split":
        # A ';'-separated cell may still occur verbatim as a whole.
        whole = locate_fragment(doc_text, stmt_span, value, role, anchor) if "[" not in value else None
        if whole:
            frags, mode = [{"excel": value, "lookup": value, "skip": None,
                            "bracket_stripped": False}], "whole"

    spans, missing = [], []
    for frag in frags:
        if frag["lookup"] is None:
            missing.append({"excel": frag["excel"], "why": frag["skip"]})
            continue
        hit = locate_fragment(doc_text, stmt_span, frag["lookup"], role, anchor)
        if hit is None:
            missing.append({"excel": frag["excel"], "why": "not_found"})
            continue
        spans.append({
            "span": (hit["start"], hit["end"]),
            "text": hit["text"],
            "fragment": frag["excel"],
            "match": _match_tier(frag["lookup"], hit["matched"]),
            "bracket_stripped": frag["bracket_stripped"],
            "adjust": hit["adjust"],
            "n_candidates": hit["n_candidates"],
        })

    # The same text can be named twice by one cell; keep one span.
    seen, uniq = set(), []
    for sp in spans:
        if sp["span"] not in seen:
            seen.add(sp["span"])
            uniq.append(sp)
    spans = uniq

    if not spans:
        all_bracketed = all(m["why"] == "bracketed" for m in missing)
        return {**base, "mode": mode, "missing_fragments": missing,
                "reason": REASON_BRACKETED if all_bracketed else REASON_NOT_FOUND}

    partial = mode == "split" or any(sp["bracket_stripped"] for sp in spans)
    tier = "partial" if partial else spans[0]["match"]
    if partial:
        mode = "split" if mode == "split" else "bracket_stripped"
    return {**base, "literal": True, "tier": tier, "mode": mode,
            "spans": spans, "missing_fragments": missing}


def extract_row(stmt, stmt_span, doc_text):
    row = {}
    for role in RESOLVE_ORDER:
        anchor = None
        for a in ANCHOR_OF.get(role, ()):
            if row.get(a) and row[a]["spans"]:
                anchor = row[a]["spans"][0]["span"]
                break
        row[role] = classify_cell(stmt, role, stmt_span, doc_text, anchor)
    return {role: row[role] for role in ROLE_KEYS}


# --- T / R assembly ----------------------------------------------------------

def drop_conflicting_bracket_spans(per_stmt):
    """A bracket-stripped span (`[Titulares de] calefactores` -> `calefactores`)
    is weaker evidence than a span the coder wrote out in full. When it
    overlaps an explicit span with a different label anywhere in the file
    (e.g. another row tags `calefactores` as DirectObject), drop it: flat NER
    can't hold both, and the explicit one is the reliable tag."""
    explicit = []
    for row in per_stmt.values():
        for role, info in row.items():
            for sp in info["spans"]:
                if not sp["bracket_stripped"]:
                    explicit.append((sp["span"][0], sp["span"][1], role))
    for row in per_stmt.values():
        for role, info in row.items():
            keep = []
            for sp in info["spans"]:
                s, e = sp["span"]
                clash = sp["bracket_stripped"] and any(
                    s < xe and xs < e and xrole != role for xs, xe, xrole in explicit)
                if clash:
                    info["missing_fragments"].append(
                        {"excel": sp["fragment"], "why": "conflicts_with_explicit_span",
                         "text": sp["text"]})
                else:
                    keep.append(sp)
            if len(keep) != len(info["spans"]):
                info["spans"] = keep
                if not keep:
                    info.update(literal=False, tier="non_literal", reason=REASON_CONFLICT)


def collect_entities_and_relations(statements, stmt_spans, doc_text):
    """T ids grouped by role (schema order), each in statement order. An
    identical (label, start, end) named by several rows is written once and
    shared. R lines: every schema relation, every span pair, same row."""
    per_stmt = {
        stmt["stmt_no"]: extract_row(stmt, stmt_spans[stmt["stmt_no"]][0], doc_text)
        for stmt in statements
    }
    drop_conflicting_bracket_spans(per_stmt)

    entities = []
    tid_of_key = {}
    for role in ROLE_KEYS:
        for stmt in statements:
            for sp in per_stmt[stmt["stmt_no"]][role]["spans"]:
                key = (LABEL_OF[role], *sp["span"])
                if key not in tid_of_key:
                    tid = len(entities) + 1
                    tid_of_key[key] = tid
                    entities.append({"tid": tid, "label": LABEL_OF[role],
                                     "start": sp["span"][0], "end": sp["span"][1],
                                     "text": sp["text"]})
                sp["tid"] = tid_of_key[key]

    relations = []
    seen = set()
    for stmt in statements:
        n = stmt["stmt_no"]
        row = per_stmt[n]
        for label, (a, b) in RELATIONS.items():
            for sa in row[a]["spans"]:
                for sb in row[b]["spans"]:
                    key = (label, sa["tid"], sb["tid"])
                    if key in seen:
                        continue
                    seen.add(key)
                    relations.append({"rid": len(relations) + 1, "label": label,
                                      "arg1": sa["tid"], "arg2": sb["tid"],
                                      "stmt_no": n, "roles": (a, b)})
    return per_stmt, entities, relations


def row_status(row):
    if all(row[role]["value"] is None for role in ROLE_KEYS):
        return "all_cells_empty"
    if all(row[role]["spans"] for role in CORE_ROLES):
        return "complete"
    n_lit = sum(bool(row[role]["spans"]) for role in ROLE_KEYS)
    return {0: "no_literal_span", 1: "single"}.get(n_lit, "partial")


# --- Reports -----------------------------------------------------------------

def assemble_outputs(statements, stmt_spans, per_stmt, relations):
    jsonl_rows, join_rows, edge_rows = [], [], []
    rel_by_stmt = {}
    for r in relations:
        rel_by_stmt.setdefault(r["stmt_no"], []).append(r)

    role_counts = {role: Counter() for role in ROLE_KEYS}

    def flag(kind, n, role, note, value="", tids=()):
        edge_rows.append({"kind": kind, "stmt_no": n, "element": role,
                          "excel_value": value or "",
                          "tid": " ".join(f"T{t}" for t in tids), "note": note})

    for stmt in statements:
        n = stmt["stmt_no"]
        row = per_stmt[n]
        stmt_span, stmt_how = stmt_spans[n]
        rels = rel_by_stmt.get(n, [])

        for role in ROLE_KEYS:
            info = row[role]
            value = info["value"]
            tids = [sp["tid"] for sp in info["spans"]]
            c = role_counts[role]
            if value is None:
                c["empty"] += 1
                if role in CORE_ROLES:
                    flag("empty_cell", n, role, f"Excel column {COLUMN_OF[role]} is empty")
                continue
            c[info["tier"]] += 1
            c["spans"] += len(tids)
            if info["reason"] == REASON_BRACKETED:
                c["bracketed"] += 1
            elif info["reason"] == REASON_NOT_FOUND:
                c["not_found"] += 1
            elif info["reason"] == REASON_NO_STMT:
                c["statement_not_found"] += 1
            elif info["reason"] == REASON_CONFLICT:
                c["conflict"] += 1
            for m in info["missing_fragments"]:
                if m["why"] == "conflicts_with_explicit_span":
                    flag("conflict_dropped", n, role,
                         f"bracket-stripped span {m['text']!r} dropped: another "
                         "component tags that text explicitly", value)
            if info["mode"] == "bracket_stripped" and tids:
                c["bracket_stripped"] += 1
            if info["mode"] == "split" and tids:
                c["split"] += 1
            if stmt_how == "anchored" and tids:
                c["from_anchored_statement"] += 1

            if not info["literal"]:
                flag("non_literal", n, role, info["reason"], value)
                continue
            if info["mode"] == "bracket_stripped":
                flag("bracket_stripped", n, role,
                     "only the unbracketed (explicit) part is tagged", value, tids)
            if info["mode"] == "split":
                miss = "; ".join(m["excel"] for m in info["missing_fragments"])
                flag("split", n, role,
                     f"{len(tids)} fragment span(s)" + (f"; not found: {miss}" if miss else ""),
                     value, tids)
            for sp in info["spans"]:
                if "snap_word_end" in sp["adjust"]:
                    c["snapped"] += 1
                    flag("snapped", n, role,
                         f"extended to word end: {sp['text']!r}", value, [sp["tid"]])
                if sp["n_candidates"] > 1:
                    flag("ambiguous", n, role,
                         f"{sp['n_candidates']} occurrences; picked the one closest to the anchor",
                         value, [sp["tid"]])
            head = PROPERTY_HEAD.get(role)
            if head and not row[head]["spans"]:
                flag("orphan_property", n, role,
                     f"property is literal but its head ({LABEL_OF[head]}) is not; "
                     "span kept without a HasProperty relation", value, tids)

        status = row_status(row)
        if status == "all_cells_empty":
            join_rows.append({"stmt_no": n, "status": status})
            continue

        n_literal = sum(bool(row[role]["spans"]) for role in ROLE_KEYS)
        roles_json = {}
        for role in ROLE_KEYS:
            info = row[role]
            roles_json[role] = {
                "excel":   info["value"],
                "literal": info["literal"],
                "tier":    info["tier"],
                "mode":    info["mode"],
                "reason":  info["reason"],
                "spans": [
                    {"tid": f"T{sp['tid']}", "span": list(sp["span"]), "text": sp["text"],
                     "fragment": sp["fragment"], "match": sp["match"],
                     "adjust": sp["adjust"]}
                    for sp in info["spans"]
                ],
                "missing_fragments": info["missing_fragments"],
            }

        jsonl_rows.append({
            "statement_no": n,
            "status": status,
            "statement_span": list(stmt_span) if stmt_span else None,
            "statement_match": stmt_how,
            "n_literal_roles": n_literal,
            "roles": roles_json,
            "references": {key: stmt.get(key) for key, _, _ in REFERENCE_COLUMNS},
            "relations": [
                {"label": r["label"], "rid": f"R{r['rid']}",
                 "arg1": f"T{r['arg1']}", "arg2": f"T{r['arg2']}",
                 "roles": list(r["roles"])}
                for r in rels
            ],
        })

        def joined(role, key):
            return " | ".join(str(sp[key]) for sp in roles_json[role]["spans"])

        join_rows.append({
            "stmt_no": n,
            "status": status,
            "statement_match": stmt_how,
            "n_literal_roles": n_literal,
            "n_relations": len(rels),
            **{key: stmt.get(key) or "" for key, _, _ in REFERENCE_COLUMNS},
            **{f"{role}_excel": row[role]["value"] or "" for role in ROLE_KEYS},
            **{f"{role}_tier": ("empty" if row[role]["value"] is None else row[role]["tier"])
               for role in ROLE_KEYS},
            **{f"{role}_tid": joined(role, "tid") for role in ROLE_KEYS},
            **{f"{role}_text": joined(role, "text") for role in ROLE_KEYS},
            **{f"{role}_reason": row[role]["reason"] for role in ROLE_KEYS},
        })

    return jsonl_rows, join_rows, edge_rows, role_counts


def cut_to_annotated_part(doc_text, stmt_spans, per_stmt, entities):
    """The preamble and chapters I-II have no coded statements. Output text
    starts at ANNOTATED_FROM; every offset (T lines, jsonl spans, statement
    spans) is shifted in place to that text. Fails instead of dropping a
    span or statement. Returns (output_text, cut_offset_in_document_txt)."""
    m = re.search(r"(?m)^[ \t]*" + re.escape(ANNOTATED_FROM), doc_text)
    if m is None:
        raise SystemExit(f"{ANNOTATED_FROM!r} not found in document.txt")
    cut = m.end() - len(ANNOTATED_FROM)
    early = [e["tid"] for e in entities if e["start"] < cut]
    early += [n for n, (span, _) in stmt_spans.items() if span and span[0] < cut]
    if early:
        raise SystemExit(f"spans/statements before {ANNOTATED_FROM!r}: {early[:5]}; not cutting")
    for e in entities:
        e["start"] -= cut
        e["end"] -= cut
    for row in per_stmt.values():
        for info in row.values():
            for sp in info["spans"]:
                sp["span"] = (sp["span"][0] - cut, sp["span"][1] - cut)
    for n, (span, how) in list(stmt_spans.items()):
        if span:
            stmt_spans[n] = ((span[0] - cut, span[1] - cut), how)
    return doc_text[cut:], cut


def write_outputs(doc_text, entities, relations, jsonl_rows, join_rows, edge_rows):
    t_lines = [t_line(e["tid"], e["label"], e["start"], e["end"], e["text"]) for e in entities]
    r_lines = [f"R{r['rid']}\t{r['label']} Arg1:T{r['arg1']} Arg2:T{r['arg2']}"
               for r in relations]
    write_lines(IG_ANN_PATH, t_lines + r_lines)
    write_doc_copy(doc_text, IG_TXT_PATH)
    # Spans-only twin (same T ids, no R lines): what the NER model trains on.
    write_lines(IG_SPANS_ANN_PATH, t_lines)
    write_doc_copy(doc_text, IG_SPANS_TXT_PATH)

    with open(IG_JSONL_PATH, "w", encoding="utf-8", newline="") as f:
        for row in jsonl_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    join_fields = (["stmt_no", "status", "statement_match", "n_literal_roles", "n_relations"]
                   + [key for key, _, _ in REFERENCE_COLUMNS]
                   + [f"{role}_{k}" for role in ROLE_KEYS
                      for k in ("excel", "tier", "tid", "text", "reason")])
    with open(JOIN_CSV_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=join_fields, restval="")
        w.writeheader()
        w.writerows(join_rows)

    edge_fields = ["kind", "stmt_no", "element", "excel_value", "tid", "note"]
    with open(EDGE_CASES_CSV_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=edge_fields)
        w.writeheader()
        w.writerows(edge_rows)


def write_literacy(role_counts, entities, relations, status_counter, stmt_match_counter):
    rel_counts = Counter(r["label"] for r in relations)
    ent_counts = Counter(e["label"] for e in entities)
    payload = {
        "roles": {},
        "relations": {label: rel_counts.get(label, 0) for label in RELATIONS},
        "statuses": dict(status_counter),
        "statement_match": dict(stmt_match_counter),
    }
    for role in ROLE_KEYS:
        c = role_counts[role]
        verbatim, fuzzy, partial, non_lit = (c["verbatim"], c["fuzzy"],
                                             c["partial"], c["non_literal"])
        with_val = verbatim + fuzzy + partial + non_lit
        ratio = (lambda x: x / with_val if with_val else 0.0)
        payload["roles"][role] = {
            "label": LABEL_OF[role],
            "column": COLUMN_OF[role],
            "verbatim": verbatim,
            "fuzzy": fuzzy,
            "partial": partial,
            "literal": verbatim + fuzzy + partial,
            "non_literal": non_lit,
            "non_literal_breakdown": {
                "bracketed": c["bracketed"],
                "not_found": c["not_found"],
                "statement_not_found": c["statement_not_found"],
                "conflict": c["conflict"],
            },
            "partial_breakdown": {
                "bracket_stripped": c["bracket_stripped"],
                "split": c["split"],
            },
            "snapped": c["snapped"],
            "from_anchored_statement": c["from_anchored_statement"],
            "empty": c["empty"],
            "with_value": with_val,
            "spans": ent_counts.get(LABEL_OF[role], 0),
            "verbatim_ratio": ratio(verbatim),
            "fuzzy_ratio": ratio(fuzzy),
            "partial_ratio": ratio(partial),
            "non_literal_ratio": ratio(non_lit),
        }
    with open(LITERACY_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return payload


def print_summary(statements, entities, relations, join_rows, edge_rows, literacy):
    print(f"Excel rows: {len(statements)}")
    print(f"Statement location: {literacy['statement_match']}")
    print("Row status:")
    for k, v in Counter(r.get("status") for r in join_rows).most_common():
        print(f"  {k}: {v}")
    print(f"T lines (spans): {len(entities)}")
    print(f"R lines (binary relations): {len(relations)}")
    for label in RELATIONS:
        print(f"  {label}: {literacy['relations'][label]}")
    print("Per role: cells verbatim + fuzzy + partial + non-literal of with-value -> spans")
    for role in ROLE_KEYS:
        r = literacy["roles"][role]
        print(f"  {r['label']}: {r['verbatim']} + {r['fuzzy']} + {r['partial']} + "
              f"{r['non_literal']} of {r['with_value']} -> {r['spans']} spans; "
              f"non-lit {r['non_literal_breakdown']}; partial {r['partial_breakdown']}; "
              f"snapped {r['snapped']}")
    print(f"Edge-case rows flagged: {len(edge_rows)}")
    for k, v in Counter(r["kind"] for r in edge_rows).most_common():
        print(f"  {k}: {v}")


def main():
    ensure_outputs_dir()

    doc_text = load_document_text()
    statements = load_statements()
    stmt_spans = compute_statement_spans(doc_text, statements)

    per_stmt, entities, relations = collect_entities_and_relations(
        statements, stmt_spans, doc_text
    )
    out_text, cut = cut_to_annotated_part(doc_text, stmt_spans, per_stmt, entities)
    jsonl_rows, join_rows, edge_rows, role_counts = assemble_outputs(
        statements, stmt_spans, per_stmt, relations
    )

    write_outputs(out_text, entities, relations, jsonl_rows, join_rows, edge_rows)
    with open(IG_OFFSET_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump({"source": "statements/data/document.txt",
                   "start_marker": ANNOTATED_FROM,
                   "start_offset": cut,
                   "note": "offsets in ig_components.* + start_offset = offsets in document.txt"},
                  f, ensure_ascii=False, indent=2)
    print(f"Output text starts at {ANNOTATED_FROM!r} (document.txt offset {cut}; "
          f"preamble + chapters I-II dropped, 0 spans there)")
    literacy = write_literacy(
        role_counts, entities, relations,
        Counter(r.get("status") for r in join_rows),
        Counter(how for _, how in stmt_spans.values()),
    )
    print_summary(statements, entities, relations, join_rows, edge_rows, literacy)
    for p in (IG_ANN_PATH, IG_SPANS_ANN_PATH, IG_JSONL_PATH, JOIN_CSV_PATH,
              EDGE_CASES_CSV_PATH, LITERACY_JSON_PATH):
        print(f"-> {p}")


if __name__ == "__main__":
    main()
