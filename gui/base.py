"""Contrato base de las pantallas de la GUI y utilidades compartidas.

Aqui vive lo que NO debe reinventar cada pantalla: como se corre trabajo lento
sin congelar la ventana, y como se pide una confirmacion destructiva.
"""

import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from gui import theme
from gui.iconos import ICONO_CATEGORIA, NOMBRE_CORTO, chip, iconos_de


def ajustar_wraplength(etiqueta: ttk.Label, contenedor: tk.Misc, margen: int = 0) -> None:
    """Hace que el texto de `etiqueta` se parta al ANCHO REAL de `contenedor`.

    wraplength en tkinter es un ancho fijo en pixeles: un numero a ojo (820, 520)
    deja el texto cortado por el borde cuando la ventana es mas angosta, que es
    justo el caso del tamano minimo (900x560). Se recalcula en cada resize.
    """
    def _reajustar(evento) -> None:
        ancho = max(evento.width - margen, 200)
        if str(etiqueta.cget("wraplength")) != str(ancho):
            etiqueta.configure(wraplength=ancho)

    contenedor.bind("<Configure>", _reajustar, add="+")


# Widgets que ya mueven su propio contenido con la rueda (o cambian de valor con
# ella): si el puntero esta encima, la rueda es suya y el area de afuera no se
# mueve. Un tk.Canvas ajeno (la barra lateral) maneja su rueda por su cuenta.
_RUEDA_PROPIA = (tk.Text, tk.Listbox, tk.Canvas, ttk.Treeview, ttk.Combobox, ttk.Spinbox)


def _rueda_en_area(evento) -> None:
    """Manda la rueda del mouse al AreaDesplazable que esta bajo el puntero.

    Se busca por la POSICION del puntero y no por evento.widget: en Windows la
    rueda puede llegar al widget con el foco, que no es el que la persona esta
    viendo.
    """
    try:
        w = evento.widget.winfo_containing(evento.x_root, evento.y_root)
    except (KeyError, AttributeError, tk.TclError):
        return
    while w is not None:
        area = getattr(w, "_area_desplazable", None)
        if area is not None:
            area.desplazar_rueda(evento)
            return
        if isinstance(w, _RUEDA_PROPIA):
            return
        w = getattr(w, "master", None)


class AreaDesplazable(ttk.Frame):
    """Contenedor con barra de desplazamiento vertical que solo sale si hace falta.

    Es para resultados de largo variable (lo que encontro un analisis): con una
    ventana de oficina normal no caben y, con pack, lo ultimo que se empaqueta
    se queda sin lugar EN SILENCIO. Asi fue como "Limpiar lo que marque"
    desaparecia en Liberar espacio y habia que maximizar para verlo.

    El contenido va en `.interior`. El boton de accion NO va aqui adentro: va
    fuera, fijo abajo, para que siempre se vea aunque la lista sea larga.
    """

    _PASO = 20  # pixeles por "unidad" de desplazamiento

    def __init__(self, master: tk.Misc, **kwargs) -> None:
        super().__init__(master, style="Panel.TFrame", **kwargs)
        self._lienzo = tk.Canvas(
            self, bg=theme.BG_PANEL, highlightthickness=0, bd=0,
            yscrollincrement=self._PASO,
        )
        self._barra = ttk.Scrollbar(self, orient="vertical", command=self._lienzo.yview)
        self._lienzo.configure(yscrollcommand=self._barra.set)
        self._lienzo.pack(side="left", fill="both", expand=True)
        self._con_barra = False

        self.interior = ttk.Frame(self._lienzo, style="Panel.TFrame")
        self._ventana = self._lienzo.create_window((0, 0), window=self.interior, anchor="nw")
        self.interior.bind("<Configure>", self._ajustar, add="+")
        self._lienzo.bind("<Configure>", self._ajustar, add="+")

        # Marcas para que _rueda_en_area reconozca el lienzo y el interior.
        self._lienzo._area_desplazable = self
        self.interior._area_desplazable = self
        self._area_desplazable = self
        raiz = self.winfo_toplevel()
        if not getattr(raiz, "_rueda_de_areas", False):
            raiz._rueda_de_areas = True
            raiz.bind_all("<MouseWheel>", _rueda_en_area, add="+")
            raiz.bind_all("<Button-4>", _rueda_en_area, add="+")
            raiz.bind_all("<Button-5>", _rueda_en_area, add="+")

    def _ajustar(self, _evento=None) -> None:
        ancho = self._lienzo.winfo_width()
        alto_vista = self._lienzo.winfo_height()
        alto = self.interior.winfo_reqheight()
        # El interior mide lo mismo que el lienzo a lo ancho: si no, el texto
        # se corta por la derecha o la lista queda angosta.
        if ancho > 1:
            self._lienzo.itemconfigure(self._ventana, width=ancho)
        self._lienzo.configure(scrollregion=(0, 0, max(ancho, 1), max(alto, alto_vista)))
        # Al poner la barra el interior se hace mas angosto y solo puede crecer
        # hacia abajo; al quitarla, solo encoger. Por eso esto no oscila.
        sobra = alto > alto_vista + 1
        if sobra and not self._con_barra:
            self._barra.pack(side="right", fill="y", before=self._lienzo)
            self._con_barra = True
        elif not sobra and self._con_barra:
            self._barra.pack_forget()
            self._con_barra = False
            self._lienzo.yview_moveto(0)

    @property
    def tiene_barra(self) -> bool:
        return self._con_barra

    def al_inicio(self) -> None:
        """Regresa la vista arriba (despues de pintar resultados nuevos)."""
        self._lienzo.yview_moveto(0)

    def desplazar_rueda(self, evento) -> None:
        if not self._con_barra:
            return
        if getattr(evento, "num", None) == 4 or getattr(evento, "delta", 0) > 0:
            self._lienzo.yview_scroll(-3, "units")
        else:
            self._lienzo.yview_scroll(3, "units")

    def asomar(self, widget: tk.Misc) -> None:
        """Desplaza lo justo para que `widget` (dentro del interior) se vea."""
        self._lienzo.update_idletasks()
        y = widget.winfo_rooty() - self.interior.winfo_rooty()
        alto_total = max(self.interior.winfo_reqheight(), 1)
        arriba = self._lienzo.canvasy(0)
        alto_vista = self._lienzo.winfo_height()
        if y < arriba or y + widget.winfo_height() > arriba + alto_vista:
            self._lienzo.yview_moveto(max(y - 8, 0) / alto_total)


class ToolPanel(ttk.Frame):
    """Base de cada pantalla de herramienta.

    Cada subclase define TITULO y DESCRIPCION (texto plano, sin jerga: lo lee
    alguien que no sabe que es un directorio) e implementa build().

    REGLA DE ORO: una pantalla NUNCA reimplementa un calculo ni una operacion
    de archivos. Importa la funcion de logica del modulo de tools/ o searchers/
    correspondiente y solo la presenta. Si la logica que necesitas no existe
    todavia, se agrega en tools/, no aqui.
    """

    TITULO = "Herramienta"
    DESCRIPCION = ""
    CATEGORIA = ""  # la asigna gui/app.py; ver _cabecera

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, style="Panel.TFrame", padding=(28, 22))
        self._jobs: list[threading.Thread] = []
        self._cabecera()
        self.body = ttk.Frame(self, style="Panel.TFrame")
        self.body.pack(fill="both", expand=True, pady=(18, 0))
        self.build()

    def _cabecera(self) -> None:
        # Icono de la categoria + su nombre arriba del titulo. CATEGORIA la
        # asigna gui/app.py desde CATEGORIAS; un panel suelto (tests) no la
        # tiene y se dibuja solo con el titulo.
        fila = ttk.Frame(self, style="Panel.TFrame")
        fila.pack(anchor="w", fill="x")
        icono = None
        if self.CATEGORIA:
            icono = iconos_de(self).get(f"cat_{ICONO_CATEGORIA.get(self.CATEGORIA, '')}")
        if icono is not None:
            chip(fila, icono, theme.ACCENT_SUAVE, relleno=12).pack(side="left", padx=(0, 14))
        textos = ttk.Frame(fila, style="Panel.TFrame")
        textos.pack(side="left", fill="x", expand=True)
        if self.CATEGORIA:
            ttk.Label(
                textos, text=NOMBRE_CORTO.get(self.CATEGORIA, self.CATEGORIA),
                style="Subtitle.TLabel",
            ).pack(anchor="w")
        ttk.Label(textos, text=self.TITULO, style="Title.TLabel").pack(anchor="w")
        if not self.DESCRIPCION:
            return

        desc = ttk.Label(
            self, text=self.DESCRIPCION, style="Subtitle.TLabel", justify="left",
        )
        desc.pack(anchor="w", fill="x", pady=(6, 0))

        # wraplength en tkinter es un ancho FIJO en pixeles: si se deja un
        # numero a ojo, el texto se corta en ventanas angostas y deja hueco en
        # las anchas. Se recalcula con el ancho real del panel.
        def _reajustar(evento) -> None:
            # 56 = el padding horizontal del panel (28 por lado) + margen.
            ancho = max(evento.width - 72, 200)
            if desc.cget("wraplength") != ancho:
                desc.configure(wraplength=ancho)

        self.bind("<Configure>", _reajustar)

    def build(self) -> None:
        """Construye el contenido dentro de self.body. La implementa la subclase."""
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Trabajo en segundo plano
    # ------------------------------------------------------------------

    def run_async(self, work, on_done, on_progress=None, destructivo=False) -> None:
        """Corre work() en otro hilo y entrega el resultado en el hilo de la UI.

        Escanear el disco o hablar con PowerShell tarda segundos. Si eso corre
        en el hilo de tkinter, la ventana se congela y Windows la marca como
        "no responde", que para el usuario significa "se trabo, la mato".

        tkinter NO es thread-safe: desde el hilo de trabajo esta PROHIBIDO
        tocar widgets. Por eso el resultado viaja por una cola y se entrega en
        el hilo principal via after().

        Args:
            work: callable sin argumentos, se ejecuta en el hilo de trabajo.
                Si acepta un parametro, recibe un callback de progreso.
            on_done: callable(ok: bool, resultado). Corre en el hilo de la UI.
                Si ok es False, resultado es la excepcion.
            on_progress: opcional, callable(*args) invocado en el hilo de la UI
                cada vez que work reporta avance.
            destructivo: True si el trabajo BORRA o mueve archivos del usuario.
                Cambia dos cosas: el hilo deja de ser daemon (Python no termina
                hasta que acabe) y se le avisa a la ventana para que no se deje
                cerrar mientras corre. Un hilo daemon muere de golpe al cerrar
                la app, y morir a la mitad de un borrado deja al usuario con
                media operacion hecha y sin saberlo.
        """
        cola: queue.Queue = queue.Queue()

        def _progress(*args) -> None:
            cola.put(("progress", args))

        def _worker() -> None:
            try:
                # Una excepcion aqui NO debe matar la app: viaja a la UI como
                # dato y la pantalla decide como mostrarla.
                resultado = work(_progress) if on_progress else work()
                cola.put(("done", resultado))
            except Exception as e:  # noqa: BLE001 - se reporta, no se traga
                cola.put(("error", e))

        def _drenar() -> None:
            entregado = False
            try:
                while True:
                    tipo, carga = cola.get_nowait()
                    if tipo == "progress":
                        # No entregar progreso a un panel ya destruido, y que un
                        # on_progress que lance (p.ej. TclError si el widget
                        # murio a media operacion) NO mate el sondeo: si _drenar
                        # muere aqui, el "done" nunca llega y, en un trabajo
                        # destructivo, el contador se queda arriba y la ventana
                        # queda imposible de cerrar. El on_done tiene su propia
                        # red (baja el contador antes de pintar).
                        if on_progress and self.winfo_exists():
                            try:
                                on_progress(*carga)
                            except Exception:  # noqa: BLE001 - se ignora, no mata el sondeo
                                pass
                    else:
                        entregado = True
                        # Bajar el contador ANTES de on_done: si la pantalla
                        # falla al pintar el resultado, la ventana igual debe
                        # poder cerrarse. Y va aqui, en el hilo de la UI, no en
                        # el worker: llamar a winfo_toplevel() desde el hilo de
                        # trabajo revienta con "main thread is not in main loop"
                        # y dejaria el contador arriba para siempre — la ventana
                        # nunca se volveria a dejar cerrar.
                        if destructivo:
                            self._fin_destructivo(raiz)
                        # Si la pantalla ya no existe no hay a quien entregarle
                        # el resultado, pero el contador YA bajo arriba, que es
                        # lo que importa para poder cerrar la ventana.
                        if self.winfo_exists():
                            on_done(tipo == "done", carga)
            except queue.Empty:
                pass
            if not entregado:
                # Se sondea desde la ventana RAIZ, no desde el panel: si el
                # panel se destruye a medio trabajo, sus callbacks de after()
                # dejan de dispararse EN SILENCIO (no lanza excepcion) y el
                # contador se quedaria arriba para siempre, dejando la ventana
                # imposible de cerrar. La raiz sobrevive a los paneles.
                raiz.after(80, _drenar)

        # Se resuelve UNA vez, aqui en el hilo de la UI: el sondeo se agenda
        # sobre la raiz para que sobreviva a la destruccion del panel.
        raiz = self.winfo_toplevel()

        if destructivo:
            self._inicio_destructivo(raiz)

        hilo = threading.Thread(target=_worker, daemon=not destructivo)
        self._jobs.append(hilo)
        hilo.start()
        raiz.after(80, _drenar)

    # Contador de trabajos destructivos vivos, guardado en la ventana raiz para
    # que esta pueda consultarlo antes de dejarse cerrar. Ambos metodos corren
    # SIEMPRE en el hilo de la UI, asi que no hace falta candado.

    # La raiz llega por parametro, ya resuelta desde run_async: pedirla con
    # self.winfo_toplevel() fallaria justo en el caso que hay que cubrir, que
    # es el panel destruido a medio trabajo.

    def _inicio_destructivo(self, raiz) -> None:
        raiz.jobs_destructivos = getattr(raiz, "jobs_destructivos", 0) + 1

    def _fin_destructivo(self, raiz) -> None:
        raiz.jobs_destructivos = max(getattr(raiz, "jobs_destructivos", 1) - 1, 0)

    # ------------------------------------------------------------------
    # Confirmaciones
    # ------------------------------------------------------------------

    def confirmar_destructivo(self, titulo: str, mensaje: str) -> bool:
        """Pide confirmacion para algo que borra. El default SIEMPRE es No.

        No usar para preguntas normales: este dialogo es la ultima linea antes
        de tocar archivos del usuario. Ver las reglas del proyecto sobre
        operaciones destructivas.
        """
        return messagebox.askyesno(
            titulo, mensaje, icon="warning", default="no", parent=self,
        )

    def aviso(self, titulo: str, mensaje: str) -> None:
        messagebox.showinfo(titulo, mensaje, parent=self)

    def error(self, titulo: str, mensaje: str) -> None:
        messagebox.showerror(titulo, mensaje, parent=self)


class EstadoLabel(ttk.Label):
    """Mensaje de estado en un recuadro de color segun el tipo (info/exito/alerta).

    Solo cambia el ESTILO (fondo + padding), nunca `foreground=` directo: un
    color puesto en el widget le gana al del estilo y quedaria pegado. Vacio
    vuelve a Panel.TLabel sin padding, para no pintar una caja de color vacia.
    """

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, text="", style="Panel.TLabel", wraplength=760, justify="left")
        # El padding del recuadro se come ancho: el texto se parte antes.
        ajustar_wraplength(self, master, margen=2 * theme.ESTADO_PADDING[0] + 4)

    def _mostrar(self, texto: str, estilo: str) -> None:
        if not texto:
            self.limpiar()
            return
        self.configure(text=texto, style=estilo)

    def info(self, texto: str) -> None:
        self._mostrar(texto, "EstadoInfo.TLabel")

    def exito(self, texto: str) -> None:
        self._mostrar(texto, "EstadoOk.TLabel")

    def alerta(self, texto: str) -> None:
        self._mostrar(texto, "EstadoAlerta.TLabel")

    def limpiar(self) -> None:
        self.configure(text="", style="Panel.TLabel")
