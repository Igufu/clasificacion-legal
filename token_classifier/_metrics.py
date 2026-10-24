"""Minimal span-level token-classification metrics (seqeval-compatible).

Reimplements the three seqeval functions we use so we don't depend on a
package whose `setup.py` doesn't build on Python 3.13 (Colab's default).

Semantics match seqeval:
  - A span is a maximal run of B-X [I-X]*.
  - A dangling I-X (no preceding B-X of the same label) is ignored.
  - Precision/recall/F1 are span-exact and label-exact.
"""

from collections import defaultdict


def _tags_to_spans(tags):
    """List[str BIO] -> list of (label, start, end) with end exclusive."""
    out = []
    i = 0
    n = len(tags)
    while i < n:
        t = tags[i]
        if t.startswith("B-"):
            lbl = t[2:]
            j = i + 1
            while j < n and tags[j] == f"I-{lbl}":
                j += 1
            out.append((lbl, i, j))
            i = j
        else:
            i += 1
    return out


def _collect_spans(seqs):
    """List[List[str]] -> {label: set of (sent_idx, start, end)}."""
    buckets = defaultdict(set)
    for si, seq in enumerate(seqs):
        for lbl, s, e in _tags_to_spans(seq):
            buckets[lbl].add((si, s, e))
    return buckets


def _prf_per_label(true_seqs, pred_seqs):
    """Returns {label: (precision, recall, f1, support)}."""
    t_by = _collect_spans(true_seqs)
    p_by = _collect_spans(pred_seqs)
    labels = sorted(set(t_by) | set(p_by))
    out = {}
    for lbl in labels:
        tp = len(p_by[lbl] & t_by[lbl])
        fp = len(p_by[lbl] - t_by[lbl])
        fn = len(t_by[lbl] - p_by[lbl])
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec  = tp / (tp + fn) if (tp + fn) else 0.0
        f1   = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        out[lbl] = (prec, rec, f1, len(t_by[lbl]))
    return out


def precision_score(true_seqs, pred_seqs, zero_division=0.0):
    t_by = _collect_spans(true_seqs)
    p_by = _collect_spans(pred_seqs)
    tp = fp = 0
    for lbl, p_spans in p_by.items():
        tp += len(p_spans & t_by[lbl])
        fp += len(p_spans - t_by[lbl])
    return tp / (tp + fp) if (tp + fp) else float(zero_division)


def recall_score(true_seqs, pred_seqs, zero_division=0.0):
    t_by = _collect_spans(true_seqs)
    p_by = _collect_spans(pred_seqs)
    tp = fn = 0
    for lbl, t_spans in t_by.items():
        tp += len(t_spans & p_by[lbl])
        fn += len(t_spans - p_by[lbl])
    return tp / (tp + fn) if (tp + fn) else float(zero_division)


def f1_score(true_seqs, pred_seqs, zero_division=0.0):
    p = precision_score(true_seqs, pred_seqs, zero_division)
    r = recall_score(true_seqs, pred_seqs, zero_division)
    return 2 * p * r / (p + r) if (p + r) else float(zero_division)


def classification_report(true_seqs, pred_seqs, zero_division=0.0, digits=4):
    """seqeval-style per-label table + micro / macro / weighted rows."""
    per = _prf_per_label(true_seqs, pred_seqs)
    width = max([len(l) for l in per] + [12])
    f = f"{{:>{width}}}  {{:>9}}  {{:>9}}  {{:>9}}  {{:>9}}"
    lines = [f.format("", "precision", "recall", "f1-score", "support"), ""]
    tot_tp = tot_fp = tot_fn = tot_sup = 0
    sum_p = sum_r = sum_f = 0.0
    weighted_f = 0.0
    for lbl, (p, r, fsc, sup) in per.items():
        lines.append(f.format(lbl, f"{p:.{digits}f}", f"{r:.{digits}f}",
                               f"{fsc:.{digits}f}", str(sup)))
        sum_p += p; sum_r += r; sum_f += fsc
        tot_sup += sup
        weighted_f += fsc * sup
        t_by = _collect_spans(true_seqs); p_by = _collect_spans(pred_seqs)
        tot_tp += len(p_by[lbl] & t_by[lbl])
        tot_fp += len(p_by[lbl] - t_by[lbl])
        tot_fn += len(t_by[lbl] - p_by[lbl])
    micro_p = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) else 0.0
    micro_r = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) else 0.0
    micro_f = 2 * micro_p * micro_r / (micro_p + micro_r) if (micro_p + micro_r) else 0.0
    n = len(per) or 1
    macro_p = sum_p / n; macro_r = sum_r / n; macro_f = sum_f / n
    weighted_f = weighted_f / tot_sup if tot_sup else 0.0
    lines.append("")
    lines.append(f.format("micro avg",    f"{micro_p:.{digits}f}", f"{micro_r:.{digits}f}",
                           f"{micro_f:.{digits}f}", str(tot_sup)))
    lines.append(f.format("macro avg",    f"{macro_p:.{digits}f}", f"{macro_r:.{digits}f}",
                           f"{macro_f:.{digits}f}", str(tot_sup)))
    lines.append(f.format("weighted avg", "", "",
                           f"{weighted_f:.{digits}f}", str(tot_sup)))
    return "\n".join(lines)
