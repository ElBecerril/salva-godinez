"""Pantallas con resultados de largo variable: el boton de accion siempre se ve.

En Liberar espacio en disco el boton "Limpiar lo que marque" se empaquetaba al
final de los resultados y, con la ventana de tamano normal (1120x720), pack lo
dejaba sin lugar: no se veia y habia que maximizar para limpiar. Impresoras
duplicadas tenia el mismo patron. Aqui se pintan resultados falsos (sin tocar
el disco ni las impresoras) a tamano normal y minimo, y se revisa que el boton
quede dentro de la ventana, que la lista larga tenga barra y que la rueda del
mouse la mueva. Tambien que la barra lateral asome la herramienta completa.

Se omite si no hay pantalla:

    python3 tests/test_gui_resultados_largos.py
"""

import os
import sys
import tempfile
import tkinter as tk

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _RAIZ)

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
from gui.panels import espacio, impresoras_duplicadas  # noqa: E402
from gui.panels.espacio import PanelEspacio  # noqa: E402
from gui.panels.impresoras_duplicadas import PanelImpresorasDuplicadas  # noqa: E402
from gui.panels.inicio import PanelInicio  # noqa: E402
from gui.panels.pdf import PanelPdf  # noqa: E402

espacio.is_admin = lambda: False
impresoras_duplicadas.is_admin = lambda: True

errores_tk = []
app = gapp.App("qa")
app.report_callback_exception = lambda e, v, tb: errores_tk.append(repr(v))
app.update()


def boton_visible(boton) -> bool:
    if not boton.winfo_ismapped() or boton.winfo_height() < 10:
        return False
    abajo = boton.winfo_rooty() + boton.winfo_height()
    return abajo <= app.winfo_rooty() + app.winfo_height() + 1


tmp = tempfile.mkdtemp()
descargas = []
for i in range(40):
    ruta = os.path.join(tmp, f"instalador_{i}.exe")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("x")
    descargas.append(ruta)

# --- Liberar espacio --------------------------------------------------------
for tam, geometria in (("normal", "1120x720+20+20"), ("minimo", "900x560+20+20")):
    app.geometry(geometria)
    app._mostrar(PanelEspacio)
    app.update()
    panel = app._panel_actual
    for n in (2, 40):
        panel._temp = (203_800_000, 2690, [])
        panel._update = (0, 0)
        panel._descargas = (3_800_000, n, descargas[:n])
        panel._papelera = (50_300_000, 7)
        panel._pintar_resultados()
        app.update()
        check(f"Liberar espacio ({tam}, {n} descargas): se ve 'Limpiar lo que marque'",
              boton_visible(panel._btn_limpiar))
    check(f"Liberar espacio ({tam}, 40 descargas): la lista tiene barra",
          panel.area.tiene_barra)

# Con poco resultado y ventana normal no sale barra de mas.
app.geometry("1120x720+20+20")
app.update()
panel._descargas = (3_800_000, 2, descargas[:2])
panel._pintar_resultados()
app.update()
check("Liberar espacio (normal, 2 descargas): sin barra de sobra", not panel.area.tiene_barra)

# Nada que limpiar: no queda el boton suelto.
panel._temp, panel._descargas, panel._papelera = (0, 0, []), (0, 0, []), (0, 0)
panel._pintar_resultados()
app.update()
check("Liberar espacio sin resultados: no muestra el boton", not panel._btn_limpiar.winfo_ismapped())

# La rueda del mouse mueve la lista larga (Linux manda Button-5 = abajo).
app.geometry("900x560+20+20")
panel._temp, panel._descargas, panel._papelera = (1, 1, []), (1, 40, descargas), (1, 1)
panel._pintar_resultados()
app.update()
antes = panel.area._lienzo.canvasy(0)
x = panel.area.winfo_rootx() + 40
y = panel.area.winfo_rooty() + 40
destino = app.winfo_containing(x, y)
if destino is not None:
    destino.event_generate("<Button-5>", x=5, y=5, rootx=x, rooty=y)
    app.update()
    check("la rueda baja la lista de resultados", panel.area._lienzo.canvasy(0) > antes)
else:
    print("[SKIP] la rueda: el puntero no cae sobre la ventana en este servidor X")

# --- Impresoras duplicadas ---------------------------------------------------
app._mostrar(PanelImpresorasDuplicadas)
app.update()
imp = app._panel_actual
fantasmas = [{"Name": f"HP LaserJet (Copia {i})", "_auto_candidate": True,
              "_ghost_reason": "copia duplicada"} for i in range(30)]
fantasmas.append({"Name": "Impresora rara", "_auto_candidate": False})
imp._pintar(fantasmas)
app.update()
check("Impresoras duplicadas (minimo, 30): se ve 'Eliminar las marcadas'",
      boton_visible(imp._btn_eliminar))

# --- Barra lateral ------------------------------------------------------------
app._lienzo_sidebar.yview_moveto(0)
app._mostrar(PanelInicio)
app._mostrar(PanelPdf)
app.update()
lienzo = app._lienzo_sidebar
arriba = lienzo.canvasy(0)
boton = app._botones[PanelPdf]
check("barra lateral: Editar PDF se ve completo al abrirlo",
      boton.winfo_y() >= arriba
      and boton.winfo_y() + boton.winfo_height() <= arriba + lienzo.winfo_height() + 1)

check("sin excepciones de tkinter", not errores_tk, errores_tk[:1])
app.destroy()

print()
if fallos:
    print(f"RESULTADO: {fallos} FALLO(S)")
    sys.exit(1)
print("RESULTADO: TODO VERDE")
