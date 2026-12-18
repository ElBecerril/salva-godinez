"""Editar PDF > Agregar paginas, manejado como lo haria una persona.

Elige el PDF base, agrega otro PDF y contesta "2" cuando pregunta que hojas,
y revisa que el PDF que sale trae SOLO esa hoja en el lugar elegido. Los
dialogos (elegir archivo, preguntar hojas, avisos) se reemplazan por respuestas
fijas; todo lo demas es la ventana real.

Necesita pantalla, tkinter, pypdf y Pillow. Se omite si no hay pantalla:

    python3 tests/test_gui_pdf_agregar.py
"""

import os
import sys
import tempfile
import time
import tkinter as tk
from tkinter import ttk

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _RAIZ)

import pypdf  # noqa: E402

fallos = 0


def check(nombre, cond, extra=""):
    global fallos
    fallos += not cond
    marca = "OK " if cond else "FAIL"
    detalle = f" -> {extra}" if not cond and extra else ""
    print(f"[{marca}] {nombre}{detalle}")


try:
    probe = tk.Tk()
    probe.destroy()
except tk.TclError as e:
    print(f"[SKIP] sin pantalla o sin tkinter utilizable -> {e}")
    sys.exit(0)

import gui.actualizacion as _act  # noqa: E402
_act.arranque_gui = lambda *a, **k: None  # sin dialogos de origen ni red
from gui import app as gapp  # noqa: E402
from gui.panels import pdf as panel_pdf  # noqa: E402


def crear_pdf(path, anchos):
    w = pypdf.PdfWriter()
    for ancho in anchos:
        w.add_blank_page(ancho, 792)
    with open(path, "wb") as f:
        w.write(f)
    return path


def anchos(path):
    return [round(float(p.mediabox.width)) for p in pypdf.PdfReader(path).pages]


def hijos(w):
    for c in w.winfo_children():
        yield c
        yield from hijos(c)


def boton(raiz, texto):
    for w in hijos(raiz):
        if isinstance(w, ttk.Button) and w.cget("text") == texto:
            return w
    raise LookupError(texto)


def de_tipo(raiz, tipo):
    return [w for w in hijos(raiz) if isinstance(w, tipo)]


def doble_clic(w):
    """Doble clic sobre el primer renglon (event_generate no acepta <Double-...>)."""
    for _ in range(2):
        w.event_generate("<ButtonPress-1>", x=5, y=5, time=1000)
        w.event_generate("<ButtonRelease-1>", x=5, y=5, time=1000)


def esperar(app, cond, segundos=10):
    fin = time.time() + segundos
    while time.time() < fin:
        app.update()
        if cond():
            return True
        time.sleep(0.02)
    return False


# Respuestas fijas para los dialogos.
respuestas = {"base": None, "agregar": [], "hojas": []}
preguntas, errores, avisos = [], [], []


def _abrir_uno(**_k):
    return respuestas["base"]


def _abrir_varios(**_k):
    return tuple(respuestas["agregar"])


def _preguntar(titulo, prompt, **k):
    preguntas.append((prompt, k.get("initialvalue")))
    return respuestas["hojas"].pop(0) if respuestas["hojas"] else None


panel_pdf.filedialog.askopenfilename = _abrir_uno
panel_pdf.filedialog.askopenfilenames = _abrir_varios
panel_pdf.simpledialog.askstring = _preguntar

app = gapp.App("qa")
app.update()
app._mostrar(panel_pdf.PanelPdf)
app.update()
pdf = app._panel_actual
pdf.error = lambda titulo, msg: errores.append((titulo, msg))
pdf.aviso = lambda titulo, msg: avisos.append((titulo, msg))
indice = [op for op, _ in pdf.OPERACIONES].index("agregar")
pdf._lista.selection_clear(0, "end")
pdf._lista.selection_set(indice)
pdf._on_operacion()
app.update()
form = pdf._form_frame

with tempfile.TemporaryDirectory() as d:
    base = crear_pdf(os.path.join(d, "oficio.pdf"), [600, 601, 602])
    anexo = crear_pdf(os.path.join(d, "anexo.pdf"), [400, 401, 402])
    una = crear_pdf(os.path.join(d, "una.pdf"), [500])

    respuestas["base"] = base
    boton(form, "Elegir PDF...").invoke()
    check("abre el PDF base",
          esperar(app, lambda: any("oficio.pdf (3 páginas)" == w.cget("text")
                                   for w in de_tipo(form, ttk.Label))))

    lista = [w for w in de_tipo(form, tk.Listbox)][0]

    # Agregar un PDF de 3 hojas: pregunta cuales; se contesta primero algo que
    # no existe (debe avisar y volver a preguntar) y luego la hoja 2.
    respuestas["agregar"] = [anexo]
    respuestas["hojas"] = ["7", "2"]
    boton(form, "Agregar PDF o fotos...").invoke()
    check("pregunta qué hojas y muestra el total",
          esperar(app, lambda: lista.size() == 1)
          and len(preguntas) == 2 and "anexo.pdf tiene 3 hojas" in preguntas[0][0],
          preguntas)
    check("una hoja que no existe avisa y vuelve a preguntar",
          len(errores) == 1 and "1-3" in errores[0][1] and preguntas[1][1] == "7",
          (errores, preguntas))
    check("la lista dice qué hoja se va a agregar",
          lista.get(0) == "anexo.pdf  (solo hoja 2)", lista.get(0))
    check("no se queda el aviso de que está revisando",
          not pdf._estado.cget("text"), pdf._estado.cget("text"))

    # Un PDF de una sola hoja no pregunta nada.
    preguntas.clear()
    respuestas["agregar"] = [una]
    boton(form, "Agregar PDF o fotos...").invoke()
    check("un PDF de una hoja no pregunta",
          esperar(app, lambda: lista.size() == 2) and not preguntas
          and lista.get(1) == "una.pdf", (preguntas, lista.get(0, "end")))

    # Doble clic cambia la eleccion: ahora "todas".
    lista.selection_clear(0, "end")
    lista.selection_set(0)
    respuestas["hojas"] = [""]
    doble_clic(lista)
    app.update()
    check("doble clic cambia las hojas (vacío = todas)",
          lista.get(0) == "anexo.pdf  (todas sus hojas)", lista.get(0))
    respuestas["hojas"] = ["2"]
    doble_clic(lista)
    app.update()

    # Cancelar la pregunta no agrega ese PDF.
    respuestas["agregar"] = [anexo]
    respuestas["hojas"] = []  # None = Cancelar
    boton(form, "Agregar PDF o fotos...").invoke()
    esperar(app, lambda: "No se agregó" in pdf._estado.cget("text"))
    check("cancelar no agrega el PDF", lista.size() == 2, lista.get(0, "end"))

    # Despues de la pagina 1, y guardar.
    for w in de_tipo(form, ttk.Radiobutton):
        if w.cget("text") == "Después de la página:":
            w.invoke()
    [e for e in de_tipo(form, ttk.Entry)][0].insert(0, "1")
    boton(form, "Agregar y guardar copia").invoke()
    salida = os.path.join(d, "oficio_con_paginas.pdf")
    check("guarda la copia", esperar(app, lambda: bool(avisos)), (avisos, errores))
    check("trae solo la hoja 2 del anexo y la de una.pdf, después de la 1",
          os.path.exists(salida) and anchos(salida) == [600, 401, 500, 601, 602],
          anchos(salida) if os.path.exists(salida) else "no existe")

app.destroy()
print("\nRESULTADO: " + ("TODO VERDE" if not fallos else f"{fallos} FALLO(S)"))
sys.exit(1 if fallos else 0)
