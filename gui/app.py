"""Ventana principal de la GUI: barra lateral + area de contenido.

Es la interfaz que abre por default desde v2.5.0, con las 23 herramientas. El
modo texto (main.py) sigue disponible como fallback y desde el menu de la GUI.
"""

import functools
import tkinter as tk
from tkinter import messagebox, ttk

from gui import theme
from gui.iconos import ICONO_CATEGORIA, NOMBRE_CORTO, iconos_de
from gui.panels.inicio import PanelInicio
from gui.panels.carpetas_red import PanelCarpetasRed
from gui.panels.comparar_excel import PanelCompararExcel
from gui.panels.compartir_impresora import PanelCompartirImpresora
from gui.panels.contrasenas import PanelContrasenas
from gui.panels.datos_equipo import PanelDatosEquipo
from gui.panels.desbloquear import PanelDesbloquear
from gui.panels.destrabar_impresora import PanelDestrabarImpresora
from gui.panels.espacio import PanelEspacio
from gui.panels.imagenes import PanelImagenes
from gui.panels.impresoras_duplicadas import PanelImpresorasDuplicadas
from gui.panels.limpiar_celdas import PanelLimpiarCeldas
from gui.panels.pdf import PanelPdf
from gui.panels.prestaciones import PanelPrestaciones
from gui.panels.probar_impresora import PanelProbarImpresora
from gui.panels.rescate import PanelRescate
from gui.panels.retenciones import PanelRetenciones
from gui.panels.sueldo import PanelSueldo
from gui.panels.unir_excel import PanelUnirExcel
from gui.panels.usb_estado import PanelUsbEstado
from gui.panels.usb_expulsar import PanelUsbExpulsar
from gui.panels.usb_respaldo import PanelUsbRespaldo
from gui.panels.usb_virus import PanelUsbVirus
from gui.panels.wifi import PanelWifi

# Las herramientas se agrupan igual que en el menu de la consola: con 23 en una
# lista plana nadie encuentra nada, y la agrupacion que ya existe es la que la
# gente conoce. Cada categoria es (titulo, [clases de panel]).
CATEGORIAS: list[tuple[str, list]] = [
    ("Archivos de Word y Excel", [
        PanelRescate, PanelLimpiarCeldas, PanelUnirExcel,
        PanelCompararExcel, PanelDesbloquear,
    ]),
    ("Impresoras", [
        PanelDestrabarImpresora, PanelImpresorasDuplicadas,
        PanelProbarImpresora, PanelCompartirImpresora,
    ]),
    ("USB, WiFi y Red", [
        PanelUsbVirus, PanelUsbEstado, PanelUsbRespaldo,
        PanelWifi, PanelUsbExpulsar, PanelCarpetasRed,
    ]),
    ("Limpieza y mantenimiento", [
        PanelDatosEquipo, PanelEspacio,
    ]),
    ("PDF", [PanelPdf]),
    ("Imágenes", [PanelImagenes]),
    ("Calculadoras y herramientas", [
        PanelContrasenas, PanelPrestaciones,
        PanelSueldo, PanelRetenciones,
    ]),
]


# Cada pantalla sabe en que categoria vive (su cabecera muestra el icono y el
# nombre). Se asigna aqui y no en cada panel para que CATEGORIAS siga siendo la
# unica fuente de verdad.
for _titulo, _clases in CATEGORIAS:
    for _clase in _clases:
        _clase.CATEGORIA = _titulo


def _todos_los_paneles() -> list:
    return [clase for _, clases in CATEGORIAS for clase in clases]


class App(tk.Tk):
    def __init__(self, version: str = "") -> None:
        super().__init__()
        self.title("SalvaGodinez")
        theme.aplicar_icono(self)
        self._ajustar_tamano()
        theme.apply_theme(self)

        self._version = version
        self._panel_actual: ttk.Frame | None = None
        self._cache: dict[type, ttk.Frame] = {}
        self._botones: dict[type, ttk.Button] = {}
        # Encabezado de categoria de cada herramienta en la barra lateral: al
        # asomar una herramienta se alinea su categoria arriba.
        self._encabezados: dict[type, tk.Label] = {}
        # Pantallas que no se construyen solo con clase(master): Inicio necesita
        # con que navegar.
        self._fabricas = {
            PanelInicio: functools.partial(
                PanelInicio, navegar=self._mostrar, categorias=CATEGORIAS,
            ),
        }

        # Trabajos destructivos vivos. Los paneles lo suben y bajan via
        # run_async(destructivo=True); aqui solo se consulta al cerrar.
        self.jobs_destructivos = 0
        self.protocol("WM_DELETE_WINDOW", self._al_cerrar)

        # Por que se cerro la ventana: "salir" o "consola". main.py lo usa para
        # decidir si abre el menu de texto o termina.
        self.salida = "salir"

        self._construir()
        self._mostrar(PanelInicio)

        # Aviso de origen (una vez por version) + revision de actualizaciones,
        # ya como ventanas. Van con after() para que la ventana principal se
        # pinte primero y los dialogos salgan centrados sobre ella. Antes esto
        # vivia en la consola (main.arranque_comun) y obligaba a mostrar la
        # ventana negra al arrancar; ahora la consola puede esconderse de una.
        self.after(400, self._arranque_gui)

    def _arranque_gui(self) -> None:
        """Aviso de origen + auto-update en ventana. Best-effort: si falla, la
        app sigue abierta igual."""
        try:
            from gui.actualizacion import arranque_gui
            arranque_gui(self, self._version)
        except Exception:  # noqa: BLE001
            pass

    def _ajustar_tamano(self) -> None:
        """Elige un tamano que SI quepa en la pantalla, y centra la ventana.

        El tamano comodo es 1120x720, pero en una laptop de oficina de 1366x768
        una ventana de 720 de alto mas la barra de titulo (~40) y la barra de
        tareas (~48) no cabe: la ventana se dibuja mas alta que el area util y
        el boton de accion de abajo queda cortado. Se limita al espacio real de
        la pantalla, dejando margen para esas dos barras.
        """
        pref_w, pref_h = 1120, 720
        pantalla_w = self.winfo_screenwidth()
        pantalla_h = self.winfo_screenheight()

        ancho = min(pref_w, pantalla_w - 40)
        alto = min(pref_h, pantalla_h - 96)

        x = max((pantalla_w - ancho) // 2, 0)
        # El -48 sube la ventana medio ancho de la barra de tareas para que no
        # quede pegada a ella.
        y = max((pantalla_h - alto - 48) // 2, 0)

        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        # El minimo tambien baja: 600 de alto era mas de lo que cabe con la
        # ventana ya ajustada en pantallas chicas.
        self.minsize(900, min(560, alto))

    def _al_cerrar(self) -> None:
        """No dejar cerrar la ventana a media operacion de borrado.

        Cerrar mientras se borra dejaría la limpieza a la mitad sin que el
        usuario se entere de que quedo incompleta.
        """
        if getattr(self, "jobs_destructivos", 0) > 0:
            messagebox.showwarning(
                "Espera un momento",
                "Todavía se están limpiando archivos.\n\n"
                "Cerrar ahora dejaría la limpieza a medias. En cuanto termine "
                "puedes cerrar sin problema.",
                parent=self,
            )
            return
        # Despedida con el mensaje de apoyo, solo al cerrar para SALIR (no al
        # volver a consola, que tiene su propia despedida de texto). Si algo
        # falla al mostrarla, la ventana se cierra igual: nunca debe atorar el
        # cierre.
        if self.salida == "salir":
            try:
                from gui.despedida import mostrar_despedida
                mostrar_despedida(self)
            except Exception:  # noqa: BLE001
                pass
        self.destroy()

    def _conectar_rueda(self, lienzo, widgets) -> None:
        """Hace que la rueda del mouse desplace la lista de herramientas.

        Un area con scroll que no responde a la rueda se siente rota: la gente
        gira la rueda antes de buscar una barra con el cursor.

        Windows manda <MouseWheel> con delta multiplo de 120; X11 manda
        Button-4/5. Se atienden los dos porque el desarrollo es en Linux y la
        app corre en Windows.
        """
        def _scroll(delta: int) -> None:
            if lienzo.winfo_exists():
                lienzo.yview_scroll(delta, "units")

        def _windows(evento):
            _scroll(-1 if evento.delta > 0 else 1)

        for w in widgets:
            w.bind("<MouseWheel>", _windows, add="+")
            w.bind("<Button-4>", lambda _e: _scroll(-1), add="+")
            w.bind("<Button-5>", lambda _e: _scroll(1), add="+")

    def _volver_a_consola(self) -> None:
        """Cierra la ventana y le pide a main.py que abra el menu de texto."""
        if getattr(self, "jobs_destructivos", 0) > 0:
            messagebox.showwarning(
                "Espera un momento",
                "Todavía se están limpiando archivos.\n\n"
                "En cuanto termine puedes cambiar de modo sin problema.",
                parent=self,
            )
            return
        self.salida = "consola"
        self.destroy()

    def _construir(self) -> None:
        contenedor = ttk.Frame(self)
        contenedor.pack(fill="both", expand=True)

        sidebar = ttk.Frame(contenedor, style="Sidebar.TFrame", width=232)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # OJO: los widgets tk clasicos (no ttk) NO aceptan pady como tupla en
        # el constructor; el espaciado asimetrico va en el pack().
        iconos = iconos_de(self)
        marca = tk.Frame(sidebar, bg=theme.BG_SIDEBAR)
        marca.pack(fill="x", padx=20, pady=(20, 4))
        logo = iconos.get("logo")
        if logo is not None:
            tk.Label(marca, image=logo, bg=theme.BG_SIDEBAR).pack(side="left", padx=(0, 10))
        nombres = tk.Frame(marca, bg=theme.BG_SIDEBAR)
        nombres.pack(side="left", fill="x")
        tk.Label(
            nombres, text="SalvaGodinez", bg=theme.BG_SIDEBAR, fg="#ffffff",
            font=("Segoe UI", 13, "bold"), anchor="w",
        ).pack(fill="x")
        # El lema va abajo, a todo el ancho: al lado del logo no cabe.
        tk.Label(
            sidebar, text="La navaja suiza de la oficina", bg=theme.BG_SIDEBAR,
            fg=theme.FG_SIDEBAR_SUAVE, font=("Segoe UI", 8), anchor="w", padx=20,
        ).pack(fill="x", pady=(0, 14))

        # Inicio va fijo arriba, fuera del area con scroll: es la salida a la
        # portada y no debe perderse al bajar por la lista.
        self._botones[PanelInicio] = self._boton_sidebar(
            sidebar, "Inicio", lambda: self._mostrar(PanelInicio),
            imagen=iconos.get("sb_inicio"),
        )
        self._botones[PanelInicio].pack(fill="x", pady=(0, 4))
        # Raya que separa lo fijo (Inicio) de la lista que se desplaza. Sin
        # ella, la herramienta que queda a medias arriba de la lista parecia
        # tapada por Inicio en vez de "hay mas arriba".
        tk.Frame(sidebar, bg=theme.SEPARADOR_SIDEBAR, height=1).pack(fill="x", padx=12)

        # Lo del fondo se empaqueta ANTES: si no, la lista (que expande) se come
        # el espacio y el boton de volver al modo texto queda fuera de la vista.
        self._pie_sidebar = ttk.Frame(sidebar, style="Sidebar.TFrame")
        self._pie_sidebar.pack(side="bottom", fill="x")
        # Misma raya abajo: la ultima herramienta visible se corta contra ella
        # (hay mas abajo), no contra "Volver al modo texto".
        tk.Frame(sidebar, bg=theme.SEPARADOR_SIDEBAR, height=1).pack(
            side="bottom", fill="x", padx=12, pady=(0, 4))

        # Con 23 herramientas la barra no cabe en pantallas chicas de oficina,
        # asi que va dentro de un area con scroll.
        area = ttk.Frame(sidebar, style="Sidebar.TFrame")
        area.pack(side="top", fill="both", expand=True)

        # La barra se empaqueta PRIMERO para que se reserve su ancho. Si se
        # empaqueta despues del lienzo, este ya ocupo todo y la barra queda
        # fuera de la vista: hay scroll, pero invisible.
        barra = ttk.Scrollbar(area, orient="vertical", style="Sidebar.Vertical.TScrollbar")
        barra.pack(side="right", fill="y")

        lienzo = tk.Canvas(area, bg=theme.BG_SIDEBAR, highlightthickness=0)
        lienzo.pack(side="left", fill="both", expand=True)
        barra.configure(command=lienzo.yview)
        lienzo.configure(yscrollcommand=barra.set)

        lista = tk.Frame(lienzo, bg=theme.BG_SIDEBAR)
        ventana = lienzo.create_window((0, 0), window=lista, anchor="nw")

        def _al_cambiar_lista(_e=None) -> None:
            lienzo.configure(scrollregion=lienzo.bbox("all"))

        def _al_cambiar_lienzo(evento) -> None:
            # La lista debe medir lo mismo que el lienzo (ya sin la barra), o
            # los botones se cortan a lo ancho.
            lienzo.itemconfigure(ventana, width=evento.width)

        _con_rueda = [lienzo, lista]

        lista.bind("<Configure>", _al_cambiar_lista)
        lienzo.bind("<Configure>", _al_cambiar_lienzo)
        self._lienzo_sidebar = lienzo

        for titulo, clases in CATEGORIAS:
            if not clases:
                continue
            icono = iconos.get(f"sb_{ICONO_CATEGORIA.get(titulo, '')}")
            encabezado = tk.Label(
                lista, text=(" " if icono else "") + NOMBRE_CORTO.get(titulo, titulo).upper(), bg=theme.BG_SIDEBAR, fg=theme.FG_SIDEBAR_TITULO,
                font=("Segoe UI", 8, "bold"), anchor="w", padx=20,
                image=icono or "", compound="left",
            )
            encabezado.pack(fill="x", pady=(14, 4))

            for clase in clases:
                b = self._boton_sidebar(lista, clase.TITULO, lambda c=clase: self._mostrar(c))
                b.pack(fill="x")
                self._botones[clase] = b
                self._encabezados[clase] = encabezado
                _con_rueda.append(b)

        if self._version:
            tk.Label(
                sidebar, text=f"v{self._version}", bg=theme.BG_SIDEBAR,
                fg=theme.FG_SIDEBAR_SUAVE, font=("Segoe UI", 9), anchor="w", padx=20,
            ).pack(in_=self._pie_sidebar, side="bottom", fill="x", pady=(0, 14))

        # Puerta de regreso al menu de texto. Va al fondo de la barra porque no
        # es una herramienta; es cambiar de modo.
        self._boton_sidebar(
            sidebar, "Volver al modo texto", self._volver_a_consola,
        ).pack(in_=self._pie_sidebar, side="bottom", fill="x", pady=(0, 4))

        self._conectar_rueda(lienzo, _con_rueda + [etiqueta for etiqueta in lista.winfo_children()])

        self.contenido = ttk.Frame(contenedor, style="Panel.TFrame")
        self.contenido.pack(side="left", fill="both", expand=True)

    def _asomar_en_sidebar(self, boton, encabezado=None) -> None:
        """Desplaza la lista de la barra para que `boton` quede a la vista.

        Se alinea arriba el ENCABEZADO de su categoria (LIMPIEZA, PDF...) si
        con eso el boton cabe: queda un corte limpio y se ve donde estas. Antes
        se bajaba a ojo (y - 40) y arriba quedaba una herramienta partida a la
        mitad, como tapada por Inicio.
        """
        lienzo = self._lienzo_sidebar
        lienzo.update_idletasks()
        region = lienzo.bbox("all")
        if not region:
            return
        alto_total = region[3] - region[1]
        y, alto_vista = boton.winfo_y(), lienzo.winfo_height()
        visible_desde = lienzo.canvasy(0)
        if alto_total <= alto_vista or visible_desde <= y <= visible_desde + alto_vista - boton.winfo_height():
            return
        destino = max(y - 8, 0)
        if encabezado is not None:
            desde_encabezado = max(encabezado.winfo_y() - 6, 0)
            if y + boton.winfo_height() - desde_encabezado <= alto_vista:
                destino = desde_encabezado
        lienzo.yview_moveto(destino / alto_total)

    def _boton_sidebar(self, master, texto, comando, imagen=None) -> tk.Button:
        """Boton plano de la barra lateral (herramientas, Inicio, modo texto)."""
        return tk.Button(
            master, text=(" " + texto) if imagen else texto, anchor="w", padx=20, pady=8,
            bg=theme.BG_SIDEBAR, fg=theme.FG_SIDEBAR, bd=0,
            activebackground=theme.BG_SIDEBAR_ACTIVO, activeforeground="#ffffff",
            highlightthickness=0, font=("Segoe UI", 10), cursor="hand2",
            wraplength=200, justify="left", command=comando,
            image=imagen or "", compound="left",
        )

    def _mostrar(self, clase) -> None:
        if self._panel_actual is not None:
            self._panel_actual.pack_forget()

        # Se cachea la instancia: recrear la pantalla en cada clic perderia lo
        # que el usuario ya habia escrito o buscado.
        panel = self._cache.get(clase)
        if panel is None:
            panel = self._fabricas.get(clase, clase)(self.contenido)
            self._cache[clase] = panel

        panel.pack(fill="both", expand=True)
        self._panel_actual = panel

        # Si se llego desde una tarjeta de Inicio, la herramienta puede estar
        # abajo en la lista: se desplaza para que se vea donde estas.
        boton = self._botones.get(clase)
        if boton is not None and boton.master is not self._lienzo_sidebar.master:
            self._asomar_en_sidebar(boton, self._encabezados.get(clase))

        for c, boton in self._botones.items():
            activo = c is clase
            boton.configure(
                bg=theme.BG_SIDEBAR_ACTIVO if activo else theme.BG_SIDEBAR,
                fg="#ffffff" if activo else theme.FG_SIDEBAR,
            )


def run(version: str = "") -> str:
    """Abre la ventana principal.

    Returns:
        "salir" si el usuario cerro la app, o "consola" si pidio volver al
        menu de texto.
    """
    app = App(version)
    app.mainloop()
    return getattr(app, "salida", "salir")
