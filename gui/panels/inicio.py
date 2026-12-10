"""Pantalla de bienvenida: lo primero que se ve al abrir la GUI.

No es una herramienta (no hereda de ToolPanel ni va en CATEGORIAS). Saluda,
saluda sin estres y lleva a cada categoria con una tarjeta.

Para navegar recibe un callback desde la App. NO importa gui.app: eso seria un
import circular (app importa los paneles).
"""

import datetime
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

from gui import theme
from gui.base import ajustar_wraplength
from gui.iconos import ICONO_CATEGORIA, NOMBRE_CORTO, chip, iconos_de

# Nombres propios, sin acentos: no depender del locale de Windows (en una PC
# en ingles strftime diria "Tuesday").
_DIAS = ("LUNES", "MARTES", "MIÉRCOLES", "JUEVES", "VIERNES", "SÁBADO", "DOMINGO")
_MESES = ("ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO",
          "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE")

# Lo que se lee en cada tarjeta. Titulo corto + que se puede hacer ahi.
_TARJETAS = {
    "Archivos de Word y Excel": "Recuperar, unir, comparar y destrabar archivos",
    "Impresoras": "Destrabar la cola, probar y compartir en red",
    "USB, WiFi y Red": "Quitar virus, respaldar y ver claves WiFi",
    "Limpieza y mantenimiento": "Liberar espacio y ver datos del equipo",
    "PDF": "Unir, dividir, ordenar, proteger y convertir PDF",
    "Imágenes": "Convertir fotos a JPG, PNG, WEBP y más",
    "Calculadoras y herramientas": "Finiquito, sueldo neto, honorarios y contraseñas",
}

# Saludo por dia de la semana (suave, sin chistes pesados). Cortos: la franja
# se ve apretada a 900x560.
_SALUDOS = (
    "Lunes: a destrabar la semana. ¿Qué se descompuso?",
    "Martes tranquilo. ¿Qué se descompuso?",
    "A media semana. ¿Qué se descompuso?",
    "Jueves, ya casi. ¿Qué se descompuso?",
    "¡Viernes! Dejemos todo listo. ¿Qué se descompuso?",
    "Sábado de guardia. ¿Qué se descompuso?",
    "Domingo, ¿en serio? Va, ¿qué se descompuso?",
)

# Un tip distinto cada dia (rota por fecha, no al azar: no cambia mientras la
# ventana esta abierta).
_TIPS = (
    "¿La impresora \"no hace nada\"? Casi siempre es la fila trabada. "
    "Usa Destrabar impresora antes de reiniciar.",
    "¿Word se cerró sin guardar? Prueba Recuperar archivos perdidos: a veces la "
    "autorrecuperación te salva el día.",
    "¿Te faltó una hoja en el PDF? Editar PDF > Agregar páginas la mete donde va.",
    "¿Un archivo \"está en uso\" y no lo puedes borrar? Desbloquear archivo en uso te dice quién lo tiene.",
    "¿Poco espacio en disco? Liberar espacio en disco te dice cuánto puedes recuperar.",
    "Antes de formatear una USB, respalda. Después de quitarle el virus, también. ;)",
    "Los PDF con contraseña se protegen (y desprotegen) desde Editar PDF.",
)
_TIP = _TIPS[0]


def saludo_hoy(hoy: datetime.date | None = None) -> str:
    return _SALUDOS[(hoy or datetime.date.today()).weekday()]


def tip_hoy(hoy: datetime.date | None = None) -> str:
    return _TIPS[(hoy or datetime.date.today()).toordinal() % len(_TIPS)]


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
        franja = tk.Frame(self, bg=theme.BG_SIDEBAR, padx=24, pady=14)
        franja.pack(fill="x")

        taza = self._iconos.get("taza_grande")
        if taza is not None:
            lbl_taza = tk.Label(franja, image=taza, bg=theme.BG_SIDEBAR)
            lbl_taza.pack(side="right", padx=(16, 0))
            # Easter egg: 7 clics rapidos a la tacita.
            self._clics_taza = 0
            lbl_taza.bind("<Button-1>", self._clic_taza)

        textos = tk.Frame(franja, bg=theme.BG_SIDEBAR)
        textos.pack(side="left", fill="x", expand=True)
        tk.Label(
            textos, text=fecha_hoy(), bg=theme.BG_SIDEBAR, fg=theme.FG_SIDEBAR_TITULO,
            font=("Segoe UI", 9, "bold"), anchor="w",
        ).pack(fill="x")
        titulo = tk.Label(
            textos, text=saludo_hoy(), bg=theme.BG_SIDEBAR,
            fg="#ffffff", font=("Segoe UI", 16, "bold"), anchor="w", justify="left",
        )
        titulo.pack(fill="x", pady=(4, 0))
        ajustar_wraplength(titulo, textos)
        sub = tk.Label(
            textos, text="Elige un tema y te llevamos a la herramienta. Nada se borra sin preguntarte.",
            bg=theme.BG_SIDEBAR, fg=theme.FG_SIDEBAR, font=("Segoe UI", 10),
            anchor="w", justify="left",
        )
        sub.pack(fill="x", pady=(4, 0))
        ajustar_wraplength(sub, textos)

    def _clic_taza(self, _evento=None) -> None:
        self._clics_taza += 1
        if self._clics_taza >= 7:
            self._clics_taza = 0
            self.after(0, lambda: messagebox.showinfo(
                "Pausa de café",
                "Tomate 5 minutos, que el equipo no se va a arreglar más rápido "
                "por estar mirándolo. Gracias por usar SalvaGodinez.",
                parent=self,
            ))

    def _tarjetas(self, categorias) -> None:
        rejilla = ttk.Frame(self, style="Panel.TFrame")
        rejilla.pack(fill="both", expand=True, pady=(10, 0))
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
        # La seccion PDF va destacada, a todo lo ancho y arriba de las demas.
        for titulo_cat, clases in celdas:
            if titulo_cat == "PDF":
                self._estrella(rejilla, clases[0], ICONO_CATEGORIA.get(titulo_cat))
        celdas = [(t, c) for t, c in celdas if t != "PDF"]
        for i, (titulo_cat, clases) in enumerate(celdas):
            titulo, desc = NOMBRE_CORTO.get(titulo_cat, titulo_cat), _TARJETAS[titulo_cat]
            self._tarjeta(rejilla, i + 3, titulo, desc, ICONO_CATEGORIA.get(titulo_cat), clases[0])
        self._tip(rejilla, len(celdas) + 3)
        # Los textos se vuelven a partir DESPUES del <Configure>, por eso se
        # mide en diferido y tambien cuando cambia la rejilla.
        for w in (self, rejilla):
            w.bind("<Configure>", lambda _e: self.after_idle(self._acomodar_tip), add="+")

    def _acomodar_tip(self) -> None:
        """El tip es adorno: si no cabe completo se quita, no se corta."""
        alto_tip = self._caja_tip.winfo_reqheight() + 8
        necesario = self.winfo_reqheight()
        if not self._caja_tip.winfo_manager():
            necesario += alto_tip
        if necesario > self.winfo_height():
            self._caja_tip.grid_remove()
        else:
            self._caja_tip.grid()

    def _estrella(self, rejilla, destino, icono) -> None:
        tarjeta = tk.Frame(
            rejilla, bg=theme.ACCENT_SUAVE, padx=16, pady=10, cursor="hand2",
            highlightthickness=2, highlightbackground=theme.ACCENT,
            highlightcolor=theme.ACCENT, takefocus=1,
        )
        tarjeta.grid(row=0, column=0, columnspan=3, sticky="nsew", padx=6, pady=4)
        partes = []
        imagen = self._iconos.get(f"cat_{icono}") if icono else None
        if imagen is not None:
            caja = chip(tarjeta, imagen, theme.BG_CAMPO)
            caja.pack(side="left", padx=(0, 14))
            partes += [caja, *caja.winfo_children()]
        textos = tk.Frame(tarjeta, bg=theme.ACCENT_SUAVE)
        textos.pack(side="left", fill="x", expand=True)
        partes.append(textos)
        titulo = tk.Label(
            textos, text="Tus PDF, sin subirlos a internet", bg=theme.ACCENT_SUAVE,
            fg=theme.FG, font=("Segoe UI", 13, "bold"), anchor="w", justify="left",
        )
        titulo.pack(fill="x")
        detalle = tk.Label(
            textos, text=_TARJETAS["PDF"], bg=theme.ACCENT_SUAVE, fg=theme.FG_SOFT,
            font=("Segoe UI", 9), anchor="w", justify="left",
        )
        detalle.pack(fill="x", pady=(2, 0))
        partes += [titulo, detalle]
        ajustar_wraplength(detalle, textos)

        def _ir(_e=None):
            tarjeta.focus_set()
            self._navegar(destino)

        for w in [tarjeta, *partes]:
            w.bind("<Button-1>", _ir)
        tarjeta.bind("<Return>", _ir)
        tarjeta.bind("<space>", _ir)

    def _tarjeta(self, rejilla, i, titulo, desc, icono, destino) -> None:
        tarjeta = tk.Frame(
            rejilla, bg=theme.BG_CAMPO, padx=16, pady=9, cursor="hand2",
            highlightthickness=2, highlightbackground=theme.BORDER,
            highlightcolor=theme.ACCENT, takefocus=1,
        )
        tarjeta.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=4)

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
        nombre.pack(fill="x", pady=(5, 1))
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
            rejilla, bg=theme.TIP_BG, padx=16, pady=9,
            highlightthickness=1, highlightbackground=theme.TIP_BORDE,
        )
        self._caja_tip = tip
        tip.grid(row=i // 3, column=0, columnspan=3, sticky="nsew", padx=6, pady=4)
        tk.Label(
            tip, text="TIP GODIN", bg=theme.TIP_BG, fg=theme.TIP_TITULO,
            font=("Segoe UI", 8, "bold"), anchor="w",
        ).pack(side="left", anchor="n", padx=(0, 12))
        texto = tk.Label(
            tip, text=tip_hoy(), bg=theme.TIP_BG, fg=theme.TIP_FG,
            font=("Segoe UI", 9), anchor="w", justify="left",
        )
        texto.pack(side="left", fill="x", expand=True)
        ajustar_wraplength(texto, texto, margen=8)
