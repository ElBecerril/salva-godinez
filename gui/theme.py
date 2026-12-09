"""Paleta y estilos compartidos de la interfaz grafica.

Un solo lugar para colores y fuentes: si cada pantalla define lo suyo, la app
termina pareciendo cinco programas distintos pegados con cinta.

Criterio de diseno: el publico son oficinistas en monitores de oficina, muchas
veces malos y con brillo alto. Se prioriza CONTRASTE y tamano de letra legible
por encima de que se vea moderno.
"""

import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

# Paleta "cafe calido" (v2.10). Se eligio por votacion entre 3 maquetas: la
# fria/turquesa "se sentia como si te presionara", esta "da un efecto
# relajante". Importa: quien abre la app ya llega estresado (impresora trabada,
# Excel perdido). Sigue la regla de contraste alto: texto oscuro sobre crema.
BG = "#f8f1e7"          # fondo de ventana (crema)
BG_PANEL = "#f8f1e7"    # fondo del area de contenido
BG_CAMPO = "#fffdf9"    # fondo de campos, listas y tarjetas
BG_SIDEBAR = "#2e1f17"  # barra lateral (espresso)
BG_SIDEBAR_ACTIVO = "#4a3326"  # item seleccionado / hover de la barra
FG = "#2a1c15"          # texto principal
FG_SOFT = "#6b5546"     # texto secundario
FG_SIDEBAR = "#e3d3c4"  # texto de la barra lateral
FG_SIDEBAR_TITULO = "#e0a66f"  # encabezados de categoria en la barra
FG_SIDEBAR_SUAVE = "#a88a72"   # version y notas de la barra
ACCENT = "#8a4512"      # caramelo: accion principal
ACCENT_ACTIVO = "#6b350d"
ACCENT_SUAVE = "#f3e1cd"  # fondo de iconos/chips
ACCENT_TEXT = "#ffffff"
MARCA = "#1597b4"       # turquesa de la tacita. SOLO decoracion (logo): con
                        # texto blanco no llega al contraste minimo.
DANGER = "#b3261e"      # rojo: solo para acciones que borran
OK = "#1d6b35"          # verde: solo para confirmaciones de exito
BORDER = "#eadccb"
BOTON = "#efe3d4"        # boton normal (secundario)
BOTON_ACTIVO = "#e4d3bf"
BOTON_INACTIVO = "#f3ebe1"

# Recuadros de estado (EstadoLabel): fondo suave + texto oscuro del mismo tono.
ESTADO_INFO = ("#f1e6d8", "#4a3a30")
ESTADO_OK = ("#e4f1e6", "#1d4d27")
ESTADO_ALERTA = ("#fbe3df", "#8c1d17")
ESTADO_PADDING = (12, 8)

# Tarjeta de "tip" en Inicio: turquesa muy suave, el unico guino a la marca
# fuera del logo.
TIP_BG = "#e9f6f9"
TIP_BORDE = "#c4e6ee"
TIP_TITULO = "#0b6577"
TIP_FG = "#13323a"

FONT_BASE = ("Segoe UI", 11)
FONT_TITLE = ("Segoe UI", 18, "bold")
FONT_SUBTITLE = ("Segoe UI", 11)
FONT_SECTION = ("Segoe UI", 12, "bold")
FONT_MONO = ("Consolas", 10)


def _ruta_icono() -> Path:
    """Ruta del .ico tanto desde el codigo fuente como desde el .exe.

    En el .exe de PyInstaller los datos se extraen a sys._MEIPASS; el .spec
    empaqueta el .ico ahi con su mismo nombre.
    """
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "SalvaGodinez.ico"


def aplicar_icono(root: tk.Tk) -> None:
    """Pone la tacita en la barra de titulo y la de tareas.

    Sin esto Windows muestra la pluma por defecto de Tk: el .ico del .spec solo
    es el icono del ARCHIVO, no el de la ventana. Con `default=` lo heredan
    tambien las ventanas secundarias (Toplevel) y los cuadros de dialogo.
    Best-effort: fuera de Windows Tk no lee .ico, y un icono faltante no debe
    impedir que la app abra.
    """
    ruta = _ruta_icono()
    if not ruta.is_file():
        return
    try:
        root.iconbitmap(default=str(ruta))
    except tk.TclError:
        pass


def apply_theme(root: tk.Misc) -> ttk.Style:
    """Aplica el tema a la ventana. Devuelve el Style ya configurado."""
    style = ttk.Style(root)

    # "clam" es el unico tema de ttk que respeta los colores que uno pide en
    # Windows; con el tema nativo, background de los widgets se ignora.
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg=BG)

    style.configure(".", font=FONT_BASE, background=BG, foreground=FG)
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=BG_PANEL)
    style.configure("Sidebar.TFrame", background=BG_SIDEBAR)

    style.configure("TLabel", background=BG, foreground=FG, font=FONT_BASE)
    style.configure("Panel.TLabel", background=BG_PANEL, foreground=FG)
    style.configure("Title.TLabel", background=BG_PANEL, foreground=FG, font=FONT_TITLE)
    style.configure("Subtitle.TLabel", background=BG_PANEL, foreground=FG_SOFT, font=FONT_SUBTITLE)
    style.configure("Section.TLabel", background=BG_PANEL, foreground=FG, font=FONT_SECTION)
    style.configure("Ok.TLabel", background=BG_PANEL, foreground=OK, font=FONT_SECTION)
    style.configure("Danger.TLabel", background=BG_PANEL, foreground=DANGER, font=FONT_BASE)
    for nombre, (fondo, texto) in (
        ("EstadoInfo", ESTADO_INFO), ("EstadoOk", ESTADO_OK), ("EstadoAlerta", ESTADO_ALERTA),
    ):
        style.configure(
            f"{nombre}.TLabel", background=fondo, foreground=texto,
            font=FONT_BASE, padding=ESTADO_PADDING,
        )

    style.configure(
        "TButton", font=FONT_BASE, padding=(14, 8),
        background=BOTON, foreground=FG, borderwidth=0,
    )
    style.map("TButton", background=[("active", BOTON_ACTIVO), ("disabled", BOTON_INACTIVO)])

    style.configure(
        "Accent.TButton", font=("Segoe UI", 11, "bold"), padding=(16, 9),
        background=ACCENT, foreground=ACCENT_TEXT, borderwidth=0,
    )
    style.map(
        "Accent.TButton",
        background=[("active", ACCENT_ACTIVO), ("disabled", "#cfae94")],
        foreground=[("disabled", "#f7eee5")],
    )

    # Rojo: reservado para lo que borra. Que se vea distinto no es decoracion,
    # es la senal de que ese boton no es como los demas.
    style.configure(
        "Danger.TButton", font=("Segoe UI", 11, "bold"), padding=(16, 9),
        background=DANGER, foreground="#ffffff", borderwidth=0,
    )
    style.map(
        "Danger.TButton",
        background=[("active", "#8c1d17"), ("disabled", "#dfb3b0")],
        foreground=[("disabled", "#f6eceb")],
    )

    style.configure("TEntry", fieldbackground=BG_CAMPO, padding=6)
    style.configure("TCheckbutton", background=BG_PANEL, foreground=FG, font=FONT_BASE)

    style.configure(
        "Treeview", background=BG_CAMPO, fieldbackground=BG_CAMPO,
        foreground=FG, rowheight=26, borderwidth=0,
    )
    style.configure(
        "Treeview.Heading", font=("Segoe UI", 10, "bold"),
        background=BOTON, foreground=FG, padding=6,
    )
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#ffffff")])

    style.configure("TProgressbar", background=ACCENT, troughcolor=BORDER, borderwidth=0)

    # Scroll de la barra lateral: del color de la barra, no el gris de clam.
    style.configure(
        "Sidebar.Vertical.TScrollbar", background=BG_SIDEBAR_ACTIVO,
        troughcolor=BG_SIDEBAR, bordercolor=BG_SIDEBAR, arrowcolor=FG_SIDEBAR_SUAVE,
        lightcolor=BG_SIDEBAR_ACTIVO, darkcolor=BG_SIDEBAR_ACTIVO,
    )
    style.map("Sidebar.Vertical.TScrollbar", background=[("active", "#5c4031")])

    return style
