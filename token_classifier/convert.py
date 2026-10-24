import csv
import json
import re
import sys
from collections import Counter

import spacy

from config import (
    DATASET_PATH,
    DOC_TXT_PATH,
    MISALIGN_LOG,
    SPACY_MODEL,
    TRIPLES_ANN,
    TRIPLES_JSONL,
    ensure_dirs,
)

TLINE_RE = re.compile(r"^T\d+\t(\S+) (\d+) (\d+)\t(.*)$")
CHAPTER_RE = re.compile(r"CAP[ÍI]TULO\s+([IVX]+)\s*:", re.UNICODE)
TARGET_LABELS = {"Attribute", "Deontic", "DirectObject"}
WORD_CHAR = re.compile(r"\w", re.UNICODE)


# -------------------- loaders --------------------

def load_doc():
    return DOC_TXT_PATH.read_text(encoding="utf-8")


def load_tiers():
    """Build map (label, start, end) -> tier using triples.jsonl."""
    tiers = {}
    with open(TRIPLES_JSONL, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            for role, label in (("attribute", "Attribute"),
                                 ("deontic",   "Deontic"),
                                 ("object",    "DirectObject")):
                span = row.get(f"{role}_span")
                tier = row.get(f"{role}_tier")
                if span and tier in ("verbatim", "fuzzy"):
                    tiers[(label, span[0], span[1])] = tier
    return tiers


def load_spans(tiers):
    """Read triples.ann T lines for the three target classes, dedupe exact
    (label, start, end) triples, attach `tier` from the jsonl, log entries
    whose boundaries cross a word."""
    seen = set()
    spans = []
    with open(TRIPLES_ANN, encoding="utf-8", newline="") as f:
        for raw in f:
            line = raw.rstrip("\r\n")
            m = TLINE_RE.match(line)
            if not m:
                continue
            label, s, e, text = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
            if label not in TARGET_LABELS:
                continue
            key = (label, s, e)
            if key in seen:
                continue
            seen.add(key)
            tier = tiers.get(key)
            if tier is None:
                # Shouldn't happen for the current triples.ann but don't drop.
                tier = "verbatim"
            spans.append({"label": label, "start": s, "end": e,
                          "text": text, "tier": tier})
    return spans


# -------------------- chapter / sentence splitting --------------------

def chapter_boundaries(doc_text):
    """Return [(chapter_id, start, end)] covering doc_text; preamble is '0'."""
    hits = [(m.group(1), m.start()) for m in CHAPTER_RE.finditer(doc_text)]
    if not hits:
        return [("0", 0, len(doc_text))]
    out = []
    if hits[0][1] > 0:
        out.append(("0", 0, hits[0][1]))
    for i, (cid, start) in enumerate(hits):
        end = hits[i + 1][1] if i + 1 < len(hits) else len(doc_text)
        out.append((cid, start, end))
    return out


def chapter_of(start, boundaries):
    for cid, cs, ce in boundaries:
        if cs <= start < ce:
            return cid
    return "0"


def spacy_sentences(nlp, text, text_offset=0):
    """Yield (sent_start, sent_end, [(word, w_start, w_end)…]) with character
    offsets relative to the full doc (text_offset + spaCy's `.idx`)."""
    doc = nlp(text)
    for sent in doc.sents:
        tokens = [(tok.text, text_offset + tok.idx, text_offset + tok.idx + len(tok.text))
                  for tok in sent if not tok.is_space]
        if not tokens:
            continue
        s_start = text_offset + sent.start_char
        s_end   = text_offset + sent.end_char
        yield s_start, s_end, tokens


# -------------------- boundary snapping --------------------

def snap_to_words(start, end, tokens, misalign_log, meta):
    """Snap (start, end) to the enclosing word boundaries using the sentence
    tokens. tokens: list of (word, w_start, w_end) at doc-level offsets.
    Returns (new_start, new_end, token_indices) or (None, None, []) if the
    span lands entirely between words. Appends to misalign_log if changed."""
    overlapping = [(i, w, ws, we) for i, (w, ws, we) in enumerate(tokens)
                   if ws < end and we > start]
    if not overlapping:
        misalign_log.append({**meta, "reason": "no overlapping token",
                             "orig_start": start, "orig_end": end,
                             "new_start": "", "new_end": ""})
        return None, None, []
    new_start = overlapping[0][2]
    new_end   = overlapping[-1][3]
    idx_range = [i for i, *_ in overlapping]
    if (new_start, new_end) != (start, end):
        misalign_log.append({**meta,
                             "reason": "snapped to word boundaries",
                             "orig_start": start, "orig_end": end,
                             "new_start": new_start, "new_end": new_end})
    return new_start, new_end, idx_range


# -------------------- main --------------------

def main():
    ensure_dirs()
    print(f"Loading spaCy '{SPACY_MODEL}'…", file=sys.stderr)
    nlp = spacy.load(SPACY_MODEL, disable=["ner", "lemmatizer"])

    doc_text = load_doc()
    tiers    = load_tiers()
    spans    = load_spans(tiers)
    print(f"Doc chars: {len(doc_text):,}  spans: {len(spans)}  tiers tracked: {len(tiers)}",
          file=sys.stderr)

    boundaries = chapter_boundaries(doc_text)
    print(f"Chapters: {[cid for cid, *_ in boundaries]}", file=sys.stderr)

    spans_by_start = sorted(spans, key=lambda s: (s["start"], s["end"]))

    misalign_log = []
    out_rows = []
    sent_idx = 0

    # Process chapter by chapter so sentence boundaries never cross a chapter.
    for cid, cs, ce in boundaries:
        chunk = doc_text[cs:ce]
        for s_start, s_end, tokens in spacy_sentences(nlp, chunk, text_offset=cs):
            # Collect spans whose doc-level range intersects this sentence.
            sent_spans_raw = [sp for sp in spans_by_start
                              if sp["start"] < s_end and sp["end"] > s_start]
            # Clip, snap to word boundaries, then convert to sentence-local offsets.
            kept = []
            for sp in sent_spans_raw:
                cs0, ce0 = max(sp["start"], s_start), min(sp["end"], s_end)
                meta = {"sent_id": f"s{sent_idx:05d}", "label": sp["label"],
                        "tier": sp["tier"], "orig_text": sp["text"]}
                ns, ne, _ = snap_to_words(cs0, ce0, tokens, misalign_log, meta)
                if ns is None:
                    continue
                kept.append({
                    "label": sp["label"],
                    "start": ns - s_start,
                    "end":   ne - s_start,
                    "text":  doc_text[ns:ne],
                    "tier":  sp["tier"],
                })
            # Serialize sentence row.
            words   = [tok[0] for tok in tokens]
            offsets = [[tok[1] - s_start, tok[2] - s_start] for tok in tokens]
            out_rows.append({
                "sent_id":    f"s{sent_idx:05d}",
                "chapter_id": cid,
                "sent_start": s_start,
                "sent_end":   s_end,
                "text":       doc_text[s_start:s_end],
                "words":      words,
                "offsets":    offsets,
                "spans":      kept,
            })
            sent_idx += 1

    # Write dataset.
    with open(DATASET_PATH, "w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Write misalignment log.
    with open(MISALIGN_LOG, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["sent_id", "label", "tier",
                                          "reason", "orig_start", "orig_end",
                                          "new_start", "new_end", "orig_text"])
        w.writeheader()
        w.writerows(misalign_log)

    # Summary.
    per_label = Counter()
    per_tier  = Counter()
    for r in out_rows:
        for sp in r["spans"]:
            per_label[sp["label"]] += 1
            per_tier[(sp["label"], sp["tier"])] += 1
    print(f"\nSentences: {len(out_rows)}", file=sys.stderr)
    print("Spans per label (post-snapping):", file=sys.stderr)
    for lbl in ("Deontic", "Attribute", "DirectObject"):
        v = per_label[lbl]
        vb = per_tier[(lbl, "verbatim")]
        fz = per_tier[(lbl, "fuzzy")]
        print(f"  {lbl:14s} {v:3d}  (verbatim={vb}, fuzzy={fz})", file=sys.stderr)
    print(f"Misalignment log rows: {len(misalign_log)}  → {MISALIGN_LOG}", file=sys.stderr)
    print(f"Dataset → {DATASET_PATH}", file=sys.stderr)


if __name__ == "__main__":
    main()
