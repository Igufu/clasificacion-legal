"""Convert brat (.ann + .txt) to WebAnno TSV v3.3 for INCEpTION import.

Target layers (must exist in the project):
  - Span layer:     webanno.custom.Entity   (feature: value)
  - Relation layer: webanno.custom.Relation (feature: value, attaches to Entity)
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
TXT = HERE / "document.txt"
ANN = HERE / "document.ann"
OUT = HERE / "document.tsv"

SPAN_LAYER = "webanno.custom.Entity"
REL_LAYER = "webanno.custom.Relation"
SPAN_FEATURE = "Value"
REL_FEATURE = "Value"


def parse_ann(path):
    entities = {}
    relations = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if parts[0].startswith("T"):
            tid = parts[0]
            type_offsets = parts[1].split(" ", 2)
            label = type_offsets[0]
            begin = int(type_offsets[1])
            end = int(type_offsets[2].split(";")[0])
            entities[tid] = {"label": label, "begin": begin, "end": end}
        elif parts[0].startswith("R"):
            rid = parts[0]
            type_args = parts[1].split(" ")
            rlabel = type_args[0]
            arg1 = type_args[1].split(":")[1]
            arg2 = type_args[2].split(":")[1]
            relations.append({"id": rid, "label": rlabel, "src": arg1, "tgt": arg2})
    return entities, relations


def tokenize(text, span_cuts):
    """Return list of sentences, each a list of (begin, end, token_str).

    Sentences break at blank lines ONLY when the break is not inside any span.
    Tokens break at whitespace, with span start/end offsets forced as breaks so
    every span aligns to token boundaries.
    """
    forced = set()
    for b, e in span_cuts:
        forced.add(b)
        forced.add(e)
    forced.add(0)
    forced.add(len(text))

    # Build raw tokens honoring span boundaries + whitespace.
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        if text[i].isspace():
            i += 1
            continue
        start = i
        while i < n and not text[i].isspace():
            i += 1
            if i in forced:
                break
        tokens.append((start, i, text[start:i]))

    # Group tokens into sentences on blank-line boundaries.
    blank_positions = []
    for m in re.finditer(r"\n[ \t]*\n", text):
        blank_positions.append(m.start())
    span_ranges = [(b, e) for b, e in span_cuts if b < e]

    def inside_span(pos):
        for b, e in span_ranges:
            if b <= pos < e:
                return True
        return False

    valid_breaks = sorted({p for p in blank_positions if not inside_span(p)})

    sentences = []
    current = []
    bi = 0
    for tok in tokens:
        while bi < len(valid_breaks) and tok[0] >= valid_breaks[bi]:
            if current:
                sentences.append(current)
                current = []
            bi += 1
        current.append(tok)
    if current:
        sentences.append(current)
    return sentences


def main():
    text = TXT.read_text(encoding="utf-8")
    entities, relations = parse_ann(ANN)

    span_cuts = [(e["begin"], e["end"]) for e in entities.values()]
    sentences = tokenize(text, span_cuts)

    # Index tokens by char offset so we can map spans to token IDs quickly.
    # token_lookup[(begin, end)] -> (sent_idx, tok_idx) with 1-based numbering.
    token_lookup = {}
    for si, sent in enumerate(sentences, 1):
        for ti, (b, e, _s) in enumerate(sent, 1):
            token_lookup[(b, e)] = (si, ti)

    def tokens_in_span(begin, end):
        """Return list of (sent_idx, tok_idx) covering [begin, end)."""
        hits = []
        for si, sent in enumerate(sentences, 1):
            if not sent:
                continue
            if sent[-1][1] <= begin or sent[0][0] >= end:
                continue
            for ti, (b, e, _s) in enumerate(sent, 1):
                if b >= begin and e <= end:
                    hits.append((si, ti))
        return hits

    # Assign a stable integer span ID to every entity (1-based).
    span_ids = {}
    for idx, tid in enumerate(sorted(entities, key=lambda t: int(t[1:])), 1):
        span_ids[tid] = idx

    # Map tokens -> list of (span_id, label).
    token_spans = {(si, ti): [] for si, sent in enumerate(sentences, 1) for ti, _ in enumerate(sent, 1)}
    for tid, info in entities.items():
        toks = tokens_in_span(info["begin"], info["end"])
        if not toks:
            print(f"WARN: {tid} ({info['label']} {info['begin']}-{info['end']}) "
                  f"did not align to any token", file=sys.stderr)
            continue
        sid = span_ids[tid]
        for key in toks:
            token_spans[key].append((sid, info["label"]))

    # Build relation columns per token. Format: value|<src_tok>[src_spanId_tgt_spanId]
    # One target token per relation; we attach the relation annotation on the
    # FIRST token of the target span, pointing back to the FIRST token of the source.
    token_rels = {(si, ti): [] for si, sent in enumerate(sentences, 1) for ti, _ in enumerate(sent, 1)}
    for rid, rel in [(r["id"], r) for r in relations]:
        src = rel["src"]
        tgt = rel["tgt"]
        if src not in entities or tgt not in entities:
            continue
        src_toks = tokens_in_span(entities[src]["begin"], entities[src]["end"])
        tgt_toks = tokens_in_span(entities[tgt]["begin"], entities[tgt]["end"])
        if not src_toks or not tgt_toks:
            continue
        src_key = src_toks[0]
        tgt_key = tgt_toks[0]
        src_sid = span_ids[src]
        tgt_sid = span_ids[tgt]
        token_rels[tgt_key].append({
            "label": rel["label"],
            "src_tok": src_key,
            "src_sid": src_sid,
            "tgt_sid": tgt_sid,
        })

    # Emit TSV.
    out_lines = []
    out_lines.append("#FORMAT=WebAnno TSV 3.3")
    out_lines.append(f"#T_SP={SPAN_LAYER}|{SPAN_FEATURE}")
    out_lines.append(f"#T_RL={REL_LAYER}|{REL_FEATURE}|BT_{SPAN_LAYER}")
    out_lines.append("")
    out_lines.append("")

    non_empty = [(si, s) for si, s in enumerate(sentences, 1) if s]
    for sent_pos, (si, sent) in enumerate(non_empty):
        first_b = sent[0][0]
        last_e = sent[-1][1]
        sent_text = text[first_b:last_e].replace("\\", "\\\\").replace("\n", "\\n").replace("|", "\\|")
        out_lines.append(f"#Text={sent_text}")
        for ti, (b, e, s) in enumerate(sent, 1):
            tok_id = f"{si}-{ti}"
            tok_offset = f"{b}-{e}"
            tok_text = s.replace("\\", "\\\\").replace("|", "\\|")

            spans = token_spans.get((si, ti), [])
            if spans:
                span_col = "|".join(f"{lbl}[{sid}]" for sid, lbl in spans)
            else:
                span_col = "_"

            rels = token_rels.get((si, ti), [])
            if rels:
                rel_vals = []
                rel_tgts = []
                for r in rels:
                    rel_vals.append(r["label"])
                    rel_tgts.append(
                        f"{r['src_tok'][0]}-{r['src_tok'][1]}[{r['src_sid']}_{r['tgt_sid']}]"
                    )
                rel_val_col = "|".join(rel_vals)
                rel_tgt_col = "|".join(rel_tgts)
            else:
                rel_val_col = "_"
                rel_tgt_col = "_"

            out_lines.append(f"{tok_id}\t{tok_offset}\t{tok_text}\t{span_col}\t{rel_val_col}\t{rel_tgt_col}\t")
        if sent_pos < len(non_empty) - 1:
            out_lines.append("")

    OUT.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(sentences)} sentences, "
          f"{len(entities)} entities, {len(relations)} relations)")


if __name__ == "__main__":
    main()
