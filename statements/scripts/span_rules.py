"""How one Excel cell becomes zero or more spans over the decree text.

These rules exist so the spans make clean, consistent NER gold data. None
of them invent text: every span is a substring of the statement paragraph
that the Excel cell (or an explicit fragment of it) names.

  1. Fragments. A cell is split on `[AND]` / `[OR]` / `;` / newline when it
     is not found as a whole. Each fragment is looked up on its own.
  2. Brackets. `[...]` marks words the coder supplied that are NOT in the
     text. The unbracketed remainder (`[Titulares de] Buses` -> `Buses`) is
     looked up; the bracketed words never are. Deontic is excluded: its
     remainder is a bare negation (`no [podrán]` -> `no`), not a modal.
  3. Matching. Whitespace, case and Spanish accents are folded.
  4. Word alignment. A span must start on a word boundary. If it ends
     inside a word, it is extended to the end of that word when at most
     MAX_SNAP characters are missing (truncated Excel cells such as
     `Medio Ambient`, inflections such as `podrá` -> `podrán`); otherwise
     the occurrence is rejected.
  5. Edges. Leading/trailing whitespace and `.,;:` are trimmed, as is a
     leading conjunction (`y en gramos ...` from a split cell), and a
     leading article is dropped from Attribute / DirectObject /
     IndirectObject, so the same entity always gets the same boundaries
     (`El Ministerio de ...` and `Ministerio de ...` both become
     `Ministerio de ...`).
  6. Occurrence. When a fragment occurs more than once in the paragraph,
     the occurrence closest to the row's anchor span (see ANCHOR_OF) wins;
     without an anchor, the first one.
"""

import re

from matching import BRACKET_RE, normalize_with_map, strip_diacritics_with_map

MAX_SNAP = 3
EDGE_CHARS = " \t\r\n.,;:"
FRAGMENT_SPLIT_RE = re.compile(r"\[\s*(?:AND|OR|XOR|Y|O)\s*\]|;|\n", re.IGNORECASE)
LOGICAL_MARKER_RE = re.compile(r"\[\s*(?:AND|OR|XOR|Y|O)\s*\]", re.IGNORECASE)
ARTICLE_RE = re.compile(r"(?:el|la|los|las|lo|un|una|unos|unas)\s+", re.IGNORECASE)
ARTICLE_TRIM_ROLES = {"attribute", "direct_object", "indirect_object"}
# Fragments of `A [AND] y B` cells can start with the conjunction itself.
CONJ_RE = re.compile(r"(?:y|e|o|u|ni)\s+", re.IGNORECASE)
NO_BRACKET_STRIP_ROLES = {"deontic"}
# A bracket-stripped remainder made only of these is not an entity.
STOPWORDS = {"no", "de", "del", "y", "o", "a", "en", "la", "el", "los", "las",
             "lo", "que", "para", "por", "con", "al"}

# Roles resolved in this order; each one's first span anchors the next ones.
RESOLVE_ORDER = (
    "attribute", "deontic", "direct_object", "indirect_object",
    "attribute_property", "direct_object_property", "indirect_object_property",
)
ANCHOR_OF = {
    "deontic":                  ("attribute",),
    "direct_object":            ("deontic", "attribute"),
    "indirect_object":          ("deontic", "attribute"),
    "attribute_property":       ("attribute",),
    "direct_object_property":   ("direct_object",),
    "indirect_object_property": ("indirect_object",),
}


def fold(s):
    ws, _ = normalize_with_map(s)
    folded, _ = strip_diacritics_with_map(ws)
    return folded


def _clean(piece):
    norm, _ = normalize_with_map(piece)
    return norm.strip(EDGE_CHARS)


def fragments_of(raw_value, role):
    """Split a raw Excel cell into lookup fragments.

    Returns (fragments, mode) where fragments is a list of
    {"excel": original fragment, "lookup": text to search or None,
     "skip": reason when lookup is None, "bracket_stripped": bool}
    and mode is "whole" or "split".
    """
    pieces = [raw_value]
    mode = "whole"
    if FRAGMENT_SPLIT_RE.search(raw_value):
        parts = [p for p in (_clean(x) for x in FRAGMENT_SPLIT_RE.split(raw_value)) if p]
        if len(parts) > 1:
            pieces, mode = parts, "split"

    def too_small(text):
        words = [w for w in fold(text).split() if w]
        return len(text) < 3 or all(w in STOPWORDS for w in words)

    out = []
    for piece in pieces:
        excel = _clean(piece)
        if mode == "split" and "[" not in excel and too_small(excel):
            out.append({"excel": excel, "lookup": None, "skip": "too_short",
                        "bracket_stripped": False})
            continue
        if "[" not in excel:
            out.append({"excel": excel, "lookup": excel, "skip": None,
                        "bracket_stripped": False})
            continue
        if role in NO_BRACKET_STRIP_ROLES:
            out.append({"excel": excel, "lookup": None, "skip": "bracketed",
                        "bracket_stripped": False})
            continue
        remainder = _clean(BRACKET_RE.sub(" ", excel))
        if too_small(remainder):
            out.append({"excel": excel, "lookup": None, "skip": "bracketed",
                        "bracket_stripped": False})
            continue
        out.append({"excel": excel, "lookup": remainder, "skip": None,
                    "bracket_stripped": True})
    return out, mode


def find_candidates(doc, seg, needle):
    """All folded occurrences of `needle` in doc[seg[0]:seg[1]] as original
    (start, end) offsets."""
    s0, e0 = seg
    text_ws, ws_map = normalize_with_map(doc[s0:e0])
    text_f, dia_map = strip_diacritics_with_map(text_ws)
    needle_f = fold(needle)
    if not needle_f:
        return []
    out = []
    i = text_f.find(needle_f)
    while i != -1:
        start = s0 + ws_map[dia_map[i]]
        end = s0 + ws_map[dia_map[i + len(needle_f) - 1]] + 1
        out.append((start, end))
        i = text_f.find(needle_f, i + 1)
    return out


def align_to_words(doc, start, end):
    """Returns (start, end, snapped) or None if the occurrence can't be
    word-aligned (starts mid-word, or the word continues > MAX_SNAP chars)."""
    if start > 0 and doc[start - 1].isalnum() and doc[start].isalnum():
        return None
    k = end
    while k < len(doc) and doc[k].isalnum() and doc[k - 1].isalnum():
        if k - end >= MAX_SNAP:
            return None
        k += 1
    return start, k, k != end


def trim_edges(doc, start, end, role):
    adjust = []
    s, e = start, end
    while s < e and doc[s] in EDGE_CHARS:
        s += 1
    while e > s and doc[e - 1] in EDGE_CHARS:
        e -= 1
    if (s, e) != (start, end):
        adjust.append("trim_punct")
    m = CONJ_RE.match(doc, s, e)
    if m and m.end() < e:
        s = m.end()
        adjust.append("trim_conjunction")
    if role in ARTICLE_TRIM_ROLES:
        m = ARTICLE_RE.match(doc, s, e)
        if m and m.end() < e:
            s = m.end()
            adjust.append("trim_article")
    return s, e, adjust


def _gap(cand, anchor):
    cs, ce = cand
    a_s, a_e = anchor
    if cs >= a_e:
        return cs - a_e
    if ce <= a_s:
        return a_s - ce
    return 0


def locate_fragment(doc, seg, lookup, role, anchor):
    """Best word-aligned occurrence of `lookup` inside `seg`.
    Returns {"start","end","text","snapped","adjust","n_candidates"} or None."""
    aligned = []
    for s, e in find_candidates(doc, seg, lookup):
        a = align_to_words(doc, s, e)
        if a is None or a[1] > seg[1]:
            continue
        if "\n" in doc[a[0]:a[1]] or "\r" in doc[a[0]:a[1]]:
            continue
        aligned.append(a)
    if not aligned:
        return None
    if anchor is not None:
        best = min(aligned, key=lambda a: _gap(a[:2], anchor))
    else:
        best = aligned[0]
    s, e, snapped = best
    s, e, adjust = trim_edges(doc, s, e, role)
    if s >= e:
        return None
    if snapped:
        adjust = ["snap_word_end"] + adjust
    return {"start": s, "end": e, "text": doc[s:e], "matched": doc[best[0]:best[1]],
            "adjust": adjust, "n_candidates": len(aligned)}
