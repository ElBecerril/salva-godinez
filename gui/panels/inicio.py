"""Pantalla de bienvenida: lo primero que se ve al abrir la GUI.

No es una herramienta (no hereda de ToolPanel ni va en CATEGORIAS). Saluda,
baja el estres ("aqui se arregla") y lleva a cada categoria con una tarjeta.

Para navegar recibe un callback desde la App. NO importa gui.app: eso seria un
import circular (app importa los paneles).
"""

import datetime
import tkinter as tk
from tkinter import ttk

from gui import theme
from gui.base import ajustar_wraplength
from gui.iconos import ICONO_CATEGORIA, NOMBRE_CORTO, chip, iconos_de

# Nombres propios, sin acentos: no depender del locale de Windows (en una PC
# en ingles strftime diria "Tuesday").
_DIAS = ("LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO")
_MESES = ("ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO",
          "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE")

# Lo que se lee en cada tarjeta. Titulo corto + que se puede hacer ahi.
_TARJETAS = {
    "Archivos de Word y Excel": "Recuperar, unir, comparar y destrabar archivos",
    "Impresoras": "Destrabar la cola, probar y compartir en red",
    "USB, WiFi y Red": "Quitar virus, respaldar y ver claves WiFi",
    "Limpieza y mantenimiento": "Liberar espacio y ver datos del equipo",
    "Calculadoras y herramientas": "Finiquito, sueldo neto, PDF e imagenes",
}

_TIP = (
    "La impresora \"no hace nada\"? Casi siempre es la fila trabada. "
    "Usa Destrabar impresora antes de reiniciar."
)


def fecha_hoy(hoy: datetime.date | None = None) -> str:
    hoy = hoy or datetime.date.today()
    return f"{_DIAS[hoy.weekday()]}, {hoy.day} DE {_MESES[hoy.month - 1]}"


class PanelInicio(ttk.Frame):
    TITULO = "Inicio"

    def __init__(self, master: tk.Misc, navegar, categorias) -> None:
        super().__init__(master, style="Panel.TFrame", padding=(28, 22))
        self._navegar = navegar
        self._iconos = iconos_de(self)
        self._franja()
        self._tarjetas(categorias)

    # ------------------------------------------------------------------

    def _franja(self) -> None:
        franja = tk.Frame(self, bg=theme.BG_SIDEBAR, padx=24, pady=18)
        franja.pack(fill="x")

        taza = self._iconos.get("taza_grande")
        if taza is not None:
            tk.Label(franja, image=taza, bg=theme.BG_SIDEBAR).pack(side="right", padx=(16, 0))

        textos = tk.Frame(franja, bg=theme.BG_SIDEBAR)
        textos.pack(side="left", fill="x", expand=True)
        tk.Label(
            textos, text=fecha_hoy(), bg=theme.BG_SIDEBAR, fg=theme.FG_SIDEBAR_TITULO,
            font=("Segoe UI", 9, "bold"), anchor="w",
        ).pack(fill="x")
        tk.Label(
            textos, text="Sirvete un cafe. Aqui se arregla.", bg=theme.BG_SIDEBAR,
            fg="#ffffff", font=("Segoe UI", 18, "bold"), anchor="w",
        ).pack(fill="x", pady=(4, 0))
        sub = tk.Label(
            textos, text="Elige un tema abajo. Nada se borra sin preguntarte primero.",
            bg=theme.BG_SIDEBAR, fg=theme.FG_SIDEBAR, font=("Segoe UI", 10),
            anchor="w", justify="left",
        )
        sub.pack(fill="x", pady=(4, 0))
        ajustar_wraplength(sub, textos)

    def _tarjetas(self, categorias) -> None:
        rejilla = ttk.Frame(self, style="Panel.TFrame")
        rejilla.pack(fill="both", expand=True, pady=(16, 0))
        for col in range(3):
            rejilla.columnconfigure(col, weight=1, uniform="tarjeta")

        # El corte de linea de los textos se calcula con el ancho de la REJILLA
        # (que lo fija la ventana), no con el de cada tarjeta: la tarjeta crece
        # segun su texto y el grid la vuelve a encoger, y ese ciclo dejaba el
        # texto partido mas ancho que la tarjeta (palabras cortadas al borde).
        self._textos: list[tk.Label] = []

        def _reajustar(evento) -> None:
            # /3 columnas, -12 de padx entre tarjetas, -32 padx y -4 del borde
            # de foco de la tarjeta, -6 de holgura.
            ancho = max(evento.width // 3 - 12 - 32 - 4 - 6, 80)
            for etiqueta in self._textos:
                if str(etiqueta.cget("wraplength")) != str(ancho):
                    etiqueta.configure(wraplength=ancho)

        rejilla.bind("<Configure>", _reajustar, add="+")

        celdas = [(t, c) for t, c in categorias if c and t in _TARJETAS]
        for i, (titulo_cat, clases) in enumerate(celdas):
            titulo, desc = NOMBRE_CORTO.get(titulo_cat, titulo_cat), _TARJETAS[titulo_cat]
            self._tarjeta(rejilla, i, titulo, desc, ICONO_CATEGORIA.get(titulo_cat), clases[0])
        self._tip(rejilla, len(celdas))

    def _tarjeta(self, rejilla, i, titulo, desc, icono, destino) -> None:
        tarjeta = tk.Frame(
            rejilla, bg=theme.BG_CAMPO, padx=16, pady=14, cursor="hand2",
            highlightthickness=2, highlightbackground=theme.BORDER,
            highlightcolor=theme.ACCENT, takefocus=1,
        )
        tarjeta.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)

        imagen = self._iconos.get(f"cat_{icono}") if icono else None
        partes = []
        if imagen is not None:
            caja = chip(tarjeta, imagen, theme.ACCENT_SUAVE)
            caja.pack(anchor="w")
            partes += [caja, *caja.winfo_children()]
        nombre = tk.Label(
            tarjeta, text=titulo, bg=theme.BG_CAMPO, fg=theme.FG,
            font=("Segoe UI", 12, "bold"), anchor="w", justify="left",
        )
        nombre.pack(fill="x", pady=(8, 2))
        partes.append(nombre)
        # A 900x560 "Calculadoras y mas" no cabe en una linea.
        self._textos.append(nombre)
        detalle = tk.Label(
            tarjeta, text=desc, bg=theme.BG_CAMPO, fg=theme.FG_SOFT,
            font=("Segoe UI", 9), anchor="w", justify="left",
        )
        detalle.pack(fill="x")
        partes.append(detalle)
        self._textos.append(detalle)

        def _ir(_e=None, destino=destino):
            tarjeta.focus_set()
            self._navegar(destino)

        # Click en cualquier parte de la tarjeta, y Enter/espacio con teclado.
        for w in [tarjeta, *partes]:
            w.bind("<Button-1>", _ir)
        tarjeta.bind("<Return>", _ir)
        tarjeta.bind("<space>", _ir)

    def _tip(self, rejilla, i) -> None:
        tip = tk.Frame(
            rejilla, bg=theme.TIP_BG, padx=16, pady=14,
            highlightthickness=1, highlightbackground=theme.TIP_BORDE,
        )
        tip.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)
        tk.Label(
            tip, text="TIP GODIN", bg=theme.TIP_BG, fg=theme.TIP_TITULO,
            font=("Segoe UI", 8, "bold"), anchor="w",
        ).pack(fill="x")
        texto = tk.Label(
            tip, text=_TIP, bg=theme.TIP_BG, fg=theme.TIP_FG,
            font=("Segoe UI", 9), anchor="w", justify="left",
        )
        texto.pack(fill="x", pady=(4, 0))
        self._textos.append(texto)
