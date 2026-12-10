"""Iconos PNG de la GUI (gui/assets/), cargados con tk.PhotoImage.

Los PNG se generan con scripts/generar_iconos.sh desde gui/assets/svg/ y se
commitean. Tk 8.6 lee PNG solo, asi que no hace falta Pillow.

Dos reglas que, si se rompen, fallan en silencio o truenan lejos de aqui:
  - Las imagenes se guardan en la INSTANCIA (una por ventana raiz), nunca en
    una variable del modulo: main.py puede cerrar la GUI y abrir otra raiz Tk,
    y una PhotoImage de la raiz muerta revienta con "image doesn't exist".
  - Hay que conservar la referencia mientras se use: si Python recolecta la
    PhotoImage, el widget se queda en blanco sin ningun error.

Un icono que falte devuelve None y la pantalla se dibuja sin el: nunca debe
impedir que la app abra.
"""

import tkinter as tk
from pathlib import Path

# En el .exe de PyInstaller, __file__ ya cae dentro de sys._MEIPASS y el .spec
# empaqueta gui/assets con la misma ruta relativa.
_ASSETS = Path(__file__).resolve().parent / "assets"

# Icono de cada categoria de la barra lateral / tarjetas de inicio. Va aparte
# de CATEGORIAS (gui/app.py) para no cambiar la forma de sus tuplas.
ICONO_CATEGORIA = {
    "Archivos de Word y Excel": "archivos",
    "Impresoras": "impresoras",
    "USB, WiFi y Red": "red",
    "Limpieza y mantenimiento": "limpieza",
    "PDF": "pdf",
    "Imágenes": "imagenes",
    "Calculadoras y herramientas": "calculadoras",
}


# Nombre corto de cada categoria para la barra lateral y las tarjetas: el
# nombre completo ("ARCHIVOS DE WORD Y EXCEL") no cabe en los 232px de la barra.
NOMBRE_CORTO = {
    "Archivos de Word y Excel": "Word y Excel",
    "Impresoras": "Impresoras",
    "USB, WiFi y Red": "USB, WiFi y red",
    "Limpieza y mantenimiento": "Limpieza",
    "PDF": "PDF",
    "Imágenes": "Imágenes",
    "Calculadoras y herramientas": "Calculadoras y más",
}


def chip(master: tk.Misc, imagen: tk.PhotoImage, fondo: str, relleno: int = 8) -> tk.Frame:
    """Icono dentro de un cuadro de color. Va en un Frame porque tk.Label
    ignora padx/pady cuando muestra solo una imagen."""
    caja = tk.Frame(master, bg=fondo, padx=relleno, pady=relleno)
    tk.Label(caja, image=imagen, bg=fondo, bd=0).pack()
    return caja


class Iconos:
    """Cache de PhotoImage atado a una ventana raiz."""

    def __init__(self, raiz: tk.Misc) -> None:
        self._raiz = raiz
        self._cache: dict[str, tk.PhotoImage | None] = {}
        # Con la ventana escalada (Windows al 125-150% con DPI awareness:
        # tk scaling 1.67-2.0, porque es dpi/72) se usan los @2x. Sin DPI
        # awareness Tk reporta 96 dpi (1.33) y Windows estira todo.
        try:
            self._doble = float(raiz.tk.call("tk", "scaling")) >= 1.6
        except (tk.TclError, ValueError):
            self._doble = False

    def get(self, nombre: str) -> tk.PhotoImage | None:
        """Devuelve el icono `nombre` (sin .png) o None si no existe."""
        if nombre in self._cache:
            return self._cache[nombre]
        imagen = None
        candidatos = [f"{nombre}@2x.png", f"{nombre}.png"] if self._doble else [f"{nombre}.png"]
        for archivo in candidatos:
            ruta = _ASSETS / archivo
            if not ruta.is_file():
                continue
            try:
                imagen = tk.PhotoImage(master=self._raiz, file=str(ruta))
                break
            except tk.TclError:
                continue
        self._cache[nombre] = imagen
        return imagen


def iconos_de(widget: tk.Misc) -> Iconos:
    """El cache de iconos de la ventana raiz de `widget` (se crea la 1a vez)."""
    raiz = widget.winfo_toplevel()
    cache = getattr(raiz, "_iconos_gui", None)
    if cache is None:
        cache = Iconos(raiz)
        raiz._iconos_gui = cache
    return cache
