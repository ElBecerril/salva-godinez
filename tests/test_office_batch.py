"""Conversion Office a PDF por lote (tools/office_to_pdf).

La conversion real necesita Windows con Office; aqui se sustituye
office_to_pdf_do para probar la logica del lote. Solo necesita rich:

    python3 tests/test_office_batch.py
"""

import os
import sys
import tempfile

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _RAIZ)

from tools import office_to_pdf as O  # noqa: E402

fallos = 0


def check(nombre, cond, extra=""):
    global fallos
    fallos += not cond
    marca = "OK " if cond else "FAIL"
    detalle = f" -> {extra}" if not cond and extra else ""
    print(f"[{marca}] {nombre}{detalle}")


with tempfile.TemporaryDirectory() as d:
    for n in ("b.DOCX", "a.doc", "~$a.doc", "hoja.xlsx", "notas.txt", "d.csv", "f.pdf"):
        open(os.path.join(d, n), "w").close()
    os.mkdir(os.path.join(d, "sub.docx"))
    nombres = [os.path.basename(p) for p in O.list_office_files(d)]
    check("carpeta: solo documentos, sin bloqueos ni txt/csv",
          nombres == ["a.doc", "b.DOCX", "hoja.xlsx"], nombres)

llamadas = []
respuestas = {}
original = O.office_to_pdf_do


def falso(path, output=None, overwrite=False):
    llamadas.append((path, output, overwrite))
    error = respuestas.get(path)
    if error:
        return {"ok": False, "error": error, "detail": ""}
    return {"ok": True, "output": output or path + ".pdf"}


O.office_to_pdf_do = falso
try:
    respuestas = {"b.docx": "password"}
    avances = []
    r = O.office_to_pdf_batch_do(["a.docx", "b.docx", "c.docx"],
                                 progress=lambda *a: avances.append(a))
    check("un fallo no detiene el lote",
          len(r["done"]) == 2 and len(r["failed"]) == 1 and not r["fatal"], r)
    check("avance por archivo",
          [a[:2] for a in avances] == [(1, 3), (2, 3), (3, 3)], avances)
    check("nunca sobrescribe", not any(c[2] for c in llamadas), llamadas)

    llamadas.clear()
    respuestas = {}
    O.office_to_pdf_batch_do([os.path.join("x", "inf.docx")], "salida")
    check("carpeta de destino",
          llamadas[0][1] == os.path.join("salida", "inf.pdf"), llamadas)

    llamadas.clear()
    respuestas = {"a.docx": "no_office"}
    r = O.office_to_pdf_batch_do(["a.docx", "b.docx"])
    check("sin Office se detiene en el primero",
          len(llamadas) == 1 and r["fatal"] == "no_office" and r["skipped"] == ["b.docx"], r)
finally:
    O.office_to_pdf_do = original

sys.exit(1 if fallos else 0)
