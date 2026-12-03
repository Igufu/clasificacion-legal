"""Build the package to hand to whoever annotates in INCEpTION.

  inception_import/lista_revision.xlsx   what to review, in priority order, with
                                         the INCEpTION sentence number and the
                                         text to search for
  inception_import/paquete_inception/    folder to share: ig_components.tsv,
                                         ig_components_sample.tsv,
                                         instrucciones_inception.pdf, lista_revision.xlsx

Run after build_triples.py, validate_report.py, brat_to_tsv.py and after
printing instrucciones_inception.html to PDF.
"""
import csv
import json
import sys
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "statements" / "scripts"))

import openpyxl  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402

from brat_to_tsv import TOKEN_RE, parse_ann  # noqa: E402
from ig_schema import LABEL_OF  # noqa: E402
from paths import (  # noqa: E402
    EDGE_CASES_CSV_PATH,
    IG_ANN_PATH,
    IG_JSONL_PATH,
    IG_TXT_PATH,
    INCEPTION_BUNDLE_DIR,
    INCEPTION_GUIDE_PDF_PATH,
    INCEPTION_REVIEW_XLSX_PATH,
    INCEPTION_SAMPLE_TSV_PATH,
    INCEPTION_SPANS_TSV_PATH,
    INCEPTION_TSV_PATH,
)

NO_STMT = "statement span not found in document"
NOT_FOUND_PREFIX = "Excel value not found"
CONFLICT_PREFIX = "bracketed; its explicit part overlaps"

# (kind, predicate on edge row) -> (priority, short name, what to do)
REVIEW = [
    ("ambiguous", None, 1, "Ocurrencia elegida",
     "El texto aparece más de una vez en el párrafo. Confirmar que la marcada es la del statement."),
    ("conflict_dropped", None, 2, "Corchete en conflicto",
     "La parte explícita del corchete coincide con otro componente y se descartó. Decidir si aquí hay otro span."),
    ("non_literal", lambda r: r["note"].startswith(CONFLICT_PREFIX), 2, "Corchete en conflicto",
     "La celda quedó sin span por el conflicto. Decidir si corresponde anotar algo."),
    ("bracket_stripped", None, 3, "Solo parte explícita",
     "Se etiquetó solo lo que estaba fuera de los corchetes. Confirmar que ese texto cumple el rol."),
    ("split", None, 4, "Lista separada",
     "La celda tenía [AND]/[OR]/; y se separó. Agregar los fragmentos que falten."),
    ("snapped", None, 5, "Extendido a palabra",
     "El Excel cortaba la palabra y el span se extendió. Confirmar."),
    ("orphan_property", None, 6, "Property sin núcleo",
     "La Property está, su núcleo no. Anotar el núcleo si aparece con otras palabras."),
    ("non_literal", lambda r: r["note"] == NO_STMT, 7, "Statement no ubicado",
     "No se ubicó el párrafo. Anotar los componentes a mano."),
    ("non_literal", lambda r: r["note"].startswith(NOT_FOUND_PREFIX), 8, "No literal",
     "El Excel parafrasea. Anotar solo si el componente sí aparece en el texto con otras palabras."),
]


def sentence_index(text):
    """Map char offset -> INCEpTION sentence number (1-based), matching
    brat_to_tsv: one sentence per line that has at least one token."""
    starts = []
    pos = 0
    for line in text.split("\n"):
        if TOKEN_RE.search(line):
            starts.append((pos, pos + len(line)))
        pos += len(line) + 1

    def of(offset):
        lo, hi = 0, len(starts) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            s, e = starts[mid]
            if offset < s:
                hi = mid - 1
            elif offset > e:
                lo = mid + 1
            else:
                return mid + 1
        return lo + 1 if lo < len(starts) else len(starts)
    return of


def review_rows():
    # ig_components.txt is exactly the text the TSV is built from, so these
    # sentence numbers match what INCEpTION shows.
    text = IG_TXT_PATH.read_text(encoding="utf-8")
    sent_of = sentence_index(text)
    entities, _ = parse_ann(IG_ANN_PATH)
    stmt_span = {}
    with open(IG_JSONL_PATH, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            stmt_span[row["statement_no"]] = row["statement_span"]
    with open(EDGE_CASES_CSV_PATH, encoding="utf-8", newline="") as f:
        edges = list(csv.DictReader(f))

    out = []
    for e in edges:
        for kind, pred, prio, name, todo in REVIEW:
            if e["kind"] == kind and (pred is None or pred(e)):
                break
        else:
            continue  # empty cells, bracketed-only cells: nothing to do
        n = int(e["stmt_no"])
        tids = e["tid"].split()
        spans = [entities[t] for t in tids if t in entities]
        span_text = " | ".join(text[s["begin"]:s["end"]] for s in spans)
        if spans:
            sent = sent_of(spans[0]["begin"])
        elif stmt_span.get(n):
            sent = sent_of(stmt_span[n][0])
        else:
            sent = None
        search = span_text or (
            " ".join(text[stmt_span[n][0]:stmt_span[n][1]].split()[:8]) if stmt_span.get(n) else "")
        out.append({
            "prioridad": prio,
            "tipo": name,
            "statement": n,
            "oración en INCEpTION": sent if sent is not None else "—",
            "rol": LABEL_OF.get(e["element"], e["element"]),
            "texto marcado": span_text,
            "buscar": search,
            "celda Excel": e["excel_value"],
            "qué hacer": todo,
            "hecho": "",
        })
    out.sort(key=lambda r: (r["prioridad"], r["statement"]))
    return out


def write_xlsx(rows, path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "revisar"
    cols = list(rows[0].keys())
    ws.append(cols)
    for r in rows:
        ws.append([r[c] for c in cols])
    widths = {"prioridad": 9, "tipo": 20, "statement": 10, "oración en INCEpTION": 12,
              "rol": 20, "texto marcado": 40, "buscar": 40, "celda Excel": 50,
              "qué hacer": 60, "hecho": 8}
    for i, c in enumerate(cols, 1):
        letter = openpyxl.utils.get_column_letter(i)
        ws.column_dimensions[letter].width = widths.get(c, 15)
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="E8EEF5")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    summary = wb.create_sheet("resumen")
    summary.append(["prioridad", "tipo", "casos", "qué hacer"])
    seen = {}
    for r in rows:
        key = (r["prioridad"], r["tipo"])
        seen.setdefault(key, [0, r["qué hacer"]])[0] += 1
    for (prio, name), (count, todo) in sorted(seen.items()):
        summary.append([prio, name, count, todo])
    for i, w in enumerate((9, 22, 8, 90), 1):
        summary.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    for cell in summary[1]:
        cell.font = Font(bold=True)
    wb.save(path)
    return seen


def main():
    rows = review_rows()
    counts = write_xlsx(rows, INCEPTION_REVIEW_XLSX_PATH)
    print(f"Wrote {INCEPTION_REVIEW_XLSX_PATH} ({len(rows)} rows)")
    for (prio, name), (count, _) in sorted(counts.items()):
        print(f"  {prio} {name}: {count}")

    if not INCEPTION_GUIDE_PDF_PATH.exists():
        raise SystemExit(f"Missing {INCEPTION_GUIDE_PDF_PATH}; print instrucciones_inception.html to PDF first.")
    members = [INCEPTION_TSV_PATH, INCEPTION_SAMPLE_TSV_PATH, INCEPTION_SPANS_TSV_PATH,
               INCEPTION_GUIDE_PDF_PATH, INCEPTION_REVIEW_XLSX_PATH]
    INCEPTION_BUNDLE_DIR.mkdir(exist_ok=True)
    for p in members:
        shutil.copy2(p, INCEPTION_BUNDLE_DIR / p.name)
    print(f"Copied to {INCEPTION_BUNDLE_DIR}: " + ", ".join(p.name for p in members))


if __name__ == "__main__":
    main()
