"""brat (statements/data/ig_components.ann + .txt) -> WebAnno TSV 3.3 for
INCEpTION.

Writes three files:
  inception_import/ig_components.tsv          the whole decree (import this)
  inception_import/ig_components_sample.tsv   a short excerpt to test the
                                              project setup first
  inception_import/ig_components_spans.tsv    the whole decree, spans only (no
                                              relation layer)

Layout choices (they shape what an annotator can do by hand in INCEpTION):
  - the text is ig_components.txt, which build_triples.py already starts
    at "CAPÍTULO III:" (the preamble and chapters I-II have no coded
    statements), so TSV offsets equal the offsets in ig_components.ann;
  - one INCEpTION "sentence" per non-empty line of document.txt (= one
    paragraph / list item of the decree);
  - tokens are words (`\\w+`, keeping `19.300`, `MP2,5`, `III-8` together) and
    single punctuation marks, so a span boundary can always be moved to just
    before a comma or period; tokens are additionally cut at every span
    boundary from the .ann;
  - span layer  webanno.custom.IGComponent, string feature `label`
    relation layer webanno.custom.IGRelation, string feature `label`,
    attached to IGComponent. Override with --span-layer/--span-feature/
    --rel-layer/--rel-feature if your project uses other names.

The script re-reads the TSV it wrote and fails if any span or relation was
lost or changed.
"""
import argparse
import bisect
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "statements" / "scripts"))

from paths import (  # noqa: E402
    IG_ANN_PATH,
    IG_TXT_PATH,
    INCEPTION_SAMPLE_TSV_PATH as SAMPLE_OUT,
    INCEPTION_SPANS_TSV_PATH as SPANS_OUT,
    INCEPTION_TSV_PATH as OUT,
)

TOKEN_RE = re.compile(r"\w+(?:[.,'’/-]\w+)*|[^\w\s]")
# WebAnno TSV 3.3 reserved characters (token text and feature values).
TSV_SPECIAL = [("\\", "\\\\"), ("[", "\\["), ("]", "\\]"), ("|", "\\|"),
               ("_", "\\_"), ("->", "\\->"), (";", "\\;"), ("\t", "\\t"),
               ("\n", "\\n"), ("*", "\\*")]
TEXT_SPECIAL = [("\\", "\\\\"), ("\t", "\\t"), ("\n", "\\n")]


def escape(s, table):
    for a, b in table:
        s = s.replace(a, b)
    return s


def unescape(s, table):
    out, i = [], 0
    rev = sorted(((b, a) for a, b in table), key=lambda x: -len(x[0]))
    while i < len(s):
        for b, a in rev:
            if s.startswith(b, i):
                out.append(a)
                i += len(b)
                break
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def parse_ann(path):
    entities, relations = {}, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if parts[0].startswith("T"):
            label, begin, end = parts[1].split(" ")
            entities[parts[0]] = {"label": label, "begin": int(begin), "end": int(end)}
        elif parts[0].startswith("R"):
            label, a1, a2 = parts[1].split(" ")
            relations.append({"id": parts[0], "label": label,
                              "src": a1.split(":")[1], "tgt": a2.split(":")[1]})
    return entities, relations


def tokenize(text, cuts):
    """[(sentence_tokens)], each token (begin, end). One sentence per
    non-empty line; tokens from TOKEN_RE, split again at every offset in
    `cuts` that falls strictly inside a token."""
    cut_list = sorted(cuts)
    sentences = []
    pos = 0
    for line in text.split("\n"):
        line_start, pos = pos, pos + len(line) + 1
        toks = []
        for m in TOKEN_RE.finditer(line):
            b, e = line_start + m.start(), line_start + m.end()
            i = bisect.bisect_right(cut_list, b)
            while i < len(cut_list) and cut_list[i] < e:
                toks.append((b, cut_list[i]))
                b = cut_list[i]
                i += 1
            toks.append((b, e))
        if toks:
            sentences.append(toks)
    return sentences


def build_tsv(text, entities, relations, layers, with_relations=True):
    if not with_relations:
        relations = []
    span_layer, span_feat, rel_layer, rel_feat = layers
    cuts = {o for e in entities.values() for o in (e["begin"], e["end"])}
    sentences = tokenize(text, cuts)

    tok_at_begin, tok_at_end = {}, {}
    addr = {}
    for si, sent in enumerate(sentences, 1):
        for ti, (b, e) in enumerate(sent, 1):
            tok_at_begin[b] = (si, ti)
            tok_at_end[e] = (si, ti)
            addr[(si, ti)] = (b, e)

    span_id = {tid: int(tid[1:]) for tid in entities}
    span_col, rel_cols = {}, {}
    errors = []
    first_tok = {}
    for tid, ent in entities.items():
        a, z = tok_at_begin.get(ent["begin"]), tok_at_end.get(ent["end"])
        if a is None or z is None or a[0] != z[0]:
            errors.append(f"{tid} {ent} does not align to tokens of one line")
            continue
        first_tok[tid] = a
        for ti in range(a[1], z[1] + 1):
            span_col.setdefault((a[0], ti), []).append(
                f"{escape(ent['label'], TSV_SPECIAL)}[{span_id[tid]}]")
    for rel in relations:
        if rel["src"] not in first_tok or rel["tgt"] not in first_tok:
            errors.append(f"{rel['id']}: endpoint not written")
            continue
        src, tgt = first_tok[rel["src"]], first_tok[rel["tgt"]]
        rel_cols.setdefault(tgt, []).append((
            escape(rel["label"], TSV_SPECIAL),
            f"{src[0]}-{src[1]}[{span_id[rel['src']]}_{span_id[rel['tgt']]}]",
        ))
    if errors:
        raise SystemExit("TSV build failed:\n  " + "\n  ".join(errors[:20]))

    out = ["#FORMAT=WebAnno TSV 3.3", f"#T_SP={span_layer}|{span_feat}"]
    if with_relations:
        out.append(f"#T_RL={rel_layer}|{rel_feat}|BT_{span_layer}")
    out += ["", ""]
    for si, sent in enumerate(sentences, 1):
        sent_text = text[sent[0][0]:sent[-1][1]]
        out.append(f"#Text={escape(sent_text, TEXT_SPECIAL)}")
        for ti, (b, e) in enumerate(sent, 1):
            spans = span_col.get((si, ti))
            rels = rel_cols.get((si, ti))
            cols = [f"{si}-{ti}", f"{b}-{e}", escape(text[b:e], TSV_SPECIAL),
                    "|".join(spans) if spans else "_"]
            if with_relations:
                cols += ["|".join(r[0] for r in rels) if rels else "_",
                         "|".join(r[1] for r in rels) if rels else "_"]
            out.append("\t".join(cols) + "\t")
        if si < len(sentences):
            # Blank line only BETWEEN sentences: after a blank line the
            # INCEpTION reader expects another "#Text=" header, so a trailing
            # one fails with "Expected sentence header but got [END]".
            out.append("")
    return "\n".join(out) + "\n", len(sentences)


def read_back(tsv):
    """Minimal TSV 3.3 reader for this file's own layout: returns
    ({span_id: (label, begin, end)}, {(label, src_id, tgt_id)})."""
    spans, rels = {}, set()
    for line in tsv.splitlines():
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        b, e = map(int, cols[1].split("-"))
        if cols[3] != "_":
            for item in cols[3].split("|"):
                m = re.fullmatch(r"(.*)\[(\d+)\]", item)
                label, sid = unescape(m.group(1), TSV_SPECIAL), int(m.group(2))
                if sid in spans:
                    spans[sid] = (label, spans[sid][1], e)
                else:
                    spans[sid] = (label, b, e)
        if len(cols) > 5 and cols[4] != "_":
            for label, bt in zip(cols[4].split("|"), cols[5].split("|")):
                m = re.fullmatch(r"\d+-\d+\[(\d+)_(\d+)\]", bt)
                rels.add((unescape(label, TSV_SPECIAL), int(m.group(1)), int(m.group(2))))
    return spans, rels


def check_round_trip(tsv, entities, relations):
    spans, rels = read_back(tsv)
    want_spans = {int(t[1:]): (e["label"], e["begin"], e["end"]) for t, e in entities.items()}
    want_rels = {(r["label"], int(r["src"][1:]), int(r["tgt"][1:])) for r in relations}
    if spans != want_spans or rels != want_rels:
        raise SystemExit(
            f"round-trip mismatch: spans {len(spans)} vs {len(want_spans)}, "
            f"relations {len(rels)} vs {len(want_rels)}")


def sample_region(text, entities, relations, n_lines):
    """A contiguous excerpt starting at the line of the first span: n_lines
    lines, rebased to offset 0. Keeps spans fully inside and relations whose
    both ends are kept."""
    first = min(e["begin"] for e in entities.values())
    start = text.rfind("\n", 0, first) + 1
    end = start
    for _ in range(n_lines):
        nxt = text.find("\n", end + 1)
        if nxt == -1:
            end = len(text)
            break
        end = nxt
    ents = {t: {**e, "begin": e["begin"] - start, "end": e["end"] - start}
            for t, e in entities.items() if start <= e["begin"] and e["end"] <= end}
    rels = [r for r in relations if r["src"] in ents and r["tgt"] in ents]
    return text[start:end], ents, rels


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ann", type=Path, default=IG_ANN_PATH)
    ap.add_argument("--txt", type=Path, default=IG_TXT_PATH)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--sample-out", type=Path, default=SAMPLE_OUT)
    ap.add_argument("--spans-out", type=Path, default=SPANS_OUT)
    ap.add_argument("--sample-lines", type=int, default=25)
    ap.add_argument("--span-layer", default="webanno.custom.IGComponent")
    ap.add_argument("--span-feature", default="label")
    ap.add_argument("--rel-layer", default="webanno.custom.IGRelation")
    ap.add_argument("--rel-feature", default="label")
    args = ap.parse_args()
    layers = (args.span_layer, args.span_feature, args.rel_layer, args.rel_feature)

    text = args.txt.read_text(encoding="utf-8")
    entities, relations = parse_ann(args.ann)

    tsv, n_sent = build_tsv(text, entities, relations, layers)
    check_round_trip(tsv, entities, relations)
    args.out.write_text(tsv, encoding="utf-8", newline="\n")
    print(f"Wrote {args.out} ({n_sent} sentences, {len(entities)} spans, "
          f"{len(relations)} relations; round-trip OK)")

    s_text, s_ents, s_rels = sample_region(text, entities, relations, args.sample_lines)
    s_tsv, s_sent = build_tsv(s_text, s_ents, s_rels, layers)
    check_round_trip(s_tsv, s_ents, s_rels)
    args.sample_out.write_text(s_tsv, encoding="utf-8", newline="\n")
    print(f"Wrote {args.sample_out} ({s_sent} sentences, {len(s_ents)} spans, "
          f"{len(s_rels)} relations; round-trip OK)")

    # Spans-only twin: same spans, no relation layer in the header.
    sp_tsv, sp_sent = build_tsv(text, entities, relations, layers, with_relations=False)
    check_round_trip(sp_tsv, entities, [])
    args.spans_out.write_text(sp_tsv, encoding="utf-8", newline="\n")
    print(f"Wrote {args.spans_out} ({sp_sent} sentences, {len(entities)} spans, "
          f"no relations; round-trip OK)")


if __name__ == "__main__":
    main()
