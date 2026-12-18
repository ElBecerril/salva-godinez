"""Agregar paginas a un PDF (tools/pdf_tools.insert_pages_do).

Necesita pypdf y Pillow:

    python3 tests/test_pdf_agregar.py
"""

import os
import sys
import tempfile

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _RAIZ)

import pypdf  # noqa: E402
from PIL import Image  # noqa: E402

from tools import pdf_tools as P  # noqa: E402

fallos = 0


def check(nombre, cond, extra=""):
    global fallos
    fallos += not cond
    marca = "OK " if cond else "FAIL"
    detalle = f" -> {extra}" if not cond and extra else ""
    print(f"[{marca}] {nombre}{detalle}")


def crear_pdf(path, anchos, alto=792, clave=None):
    """Un PDF cuyas paginas se distinguen por el ancho."""
    w = pypdf.PdfWriter()
    for ancho in anchos:
        w.add_blank_page(ancho, alto)
    w.add_outline_item("Portada", 0)
    if clave:
        w.encrypt(user_password=clave, algorithm="AES-256")
    with open(path, "wb") as f:
        w.write(f)
    return path


def anchos(path):
    return [round(float(p.mediabox.width)) for p in pypdf.PdfReader(path).pages]


def insertar(base, fuentes, pos):
    ap = P.open_pdf(base)
    return P.insert_pages_do(ap["pypdf"], ap["reader"], base, fuentes, pos)


check("posicion: inicio y final",
      P.parse_insert_position("inicio", "", 5) == (0, None)
      and P.parse_insert_position("final", "", 5) == (5, None))
check("posicion: despues de la 2", P.parse_insert_position("despues", " 2 ", 5) == (2, None))
for malo in ("", "x", "0", "6", "-1"):
    pos, err = P.parse_insert_position("despues", malo, 5)
    check(f"posicion invalida {malo!r}", pos is None and bool(err))

with tempfile.TemporaryDirectory() as d:
    r = lambda n: os.path.join(d, n)  # noqa: E731
    base = crear_pdf(r("base.pdf"), [600, 601, 602])
    extra = crear_pdf(r("extra.pdf"), [300, 301])
    antes = open(base, "rb").read()

    for pos, esperado in (
        (0, [300, 301, 600, 601, 602]),
        (1, [600, 300, 301, 601, 602]),
        (3, [600, 601, 602, 300, 301]),
    ):
        res = insertar(base, [extra], pos)
        check(f"inserta en la posicion {pos}",
              res["ok"] and anchos(res["output"]) == esperado
              and res["added"] == 2 and res["total_pages"] == 5, res)

    check("el original no se toca", open(base, "rb").read() == antes)
    check("no sobrescribe salidas anteriores",
          os.path.exists(r("base_con_paginas.pdf"))
          and os.path.exists(r("base_con_paginas_2.pdf")))
    marcadores = pypdf.PdfReader(r("base_con_paginas.pdf")).outline
    check("conserva los marcadores del original",
          [m.title for m in marcadores] == ["Portada"], marcadores)

    res = insertar(base, [base], 3)
    check("se puede agregar el mismo PDF",
          res["ok"] and anchos(res["output"]) == [600, 601, 602] * 2, res)

    # Solo algunas hojas de un PDF: (ruta, hojas).
    tres = crear_pdf(r("tres.pdf"), [400, 401, 402])
    res = insertar(base, [(tres, "2")], 1)
    check("agrega una sola hoja de otro PDF",
          res["ok"] and anchos(res["output"]) == [600, 401, 601, 602]
          and res["added"] == 1 and res["total_pages"] == 4, res)
    res = insertar(base, [(tres, "1,3"), (extra, "")], 3)
    check("varias hojas elegidas y otro PDF completo",
          res["ok"] and anchos(res["output"]) == [600, 601, 602, 400, 402, 300, 301]
          and res["added"] == 4, res)
    res = insertar(base, [(tres, " 2-3 ")], 0)
    check("rango de hojas con espacios",
          res["ok"] and anchos(res["output"]) == [401, 402, 600, 601, 602], res)
    previos = sorted(os.listdir(d))
    for malas in ("5", "0", "x", "3-1"):
        res = insertar(base, [extra, (tres, malas)], 1)
        check(f"hojas que no existen ({malas!r}) -> bad_pages sin crear nada",
              not res["ok"] and res.get("reason") == "bad_pages"
              and res["source"] == tres and res.get("detail")
              and sorted(os.listdir(d)) == previos, res)
    res = insertar(base, [(tres, "9")], 1)
    texto = P.mensaje_fuente(res)
    check("el mensaje dice cuál archivo y cuántas hojas tiene",
          texto.startswith("tres.pdf:") and "1-3" in texto, texto)

    # Foto grande apaisada, y foto de celular girada por EXIF.
    Image.new("RGB", (4000, 3000), "red").save(r("ancha.jpg"))
    exif = Image.Exif()
    exif[0x0112] = 6  # girar 90 grados
    Image.new("RGB", (4000, 3000), "blue").save(r("celular.jpg"), exif=exif)
    Image.new("RGBA", (100, 100), (0, 0, 0, 0)).save(r("transp.png"))
    res = insertar(base, [r("ancha.jpg"), r("celular.jpg"), r("transp.png"), extra], 1)
    check("mezcla de fotos y PDF en orden", res["ok"] and res["added"] == 5, res)
    if res["ok"]:
        pags = pypdf.PdfReader(res["output"]).pages
        tam = [(float(p.mediabox.width), float(p.mediabox.height)) for p in pags]
        ancha, celular = tam[1], tam[2]
        check("foto apaisada cabe en la hoja acostada",
              ancha[0] > ancha[1] and ancha[0] <= 793 and ancha[1] <= 601, ancha)
        check("foto de celular sale derecha y del tamano de la hoja",
              celular[1] > celular[0] and celular[0] <= 601 and celular[1] <= 793, celular)

    res = insertar(base, [(r("ancha.jpg"), "7")], 0)
    check("en una foto se ignoran las hojas", res["ok"] and res["added"] == 1, res)

    malo = r("roto.pdf")
    open(malo, "wb").write(b"esto no es un pdf")
    open(r("roto.jpg"), "wb").write(b"tampoco una foto")
    open(r("nota.txt"), "w").write("x")
    crear_pdf(r("clave.pdf"), [300], clave="secreto")
    previos = sorted(os.listdir(d))
    for fuente, razon in (
        (malo, "corrupt"), (r("roto.jpg"), "corrupt"), (r("clave.pdf"), "encrypted"),
        (r("nota.txt"), "unsupported"), (r("no_existe.pdf"), "not_found"),
    ):
        res = insertar(base, [extra, fuente], 1)
        check(f"fuente mala ({os.path.basename(fuente)}) -> {razon}",
              not res["ok"] and res.get("reason") == razon
              and res["source"] == fuente and razon in P.MENSAJES_FUENTE, res)
    check("si algo falla no se crea ningun archivo", sorted(os.listdir(d)) == previos)

    # Base cifrada solo contra edicion (clave de usuario vacia).
    w = pypdf.PdfWriter()
    w.add_blank_page(600, 792)
    w.encrypt(user_password="", owner_password="dueno", algorithm="AES-256")
    with open(r("protegido.pdf"), "wb") as f:
        w.write(f)
    res = insertar(r("protegido.pdf"), [extra], 1)
    check("base con clave de usuario vacia",
          res["ok"] and anchos(res["output"]) == [600, 300, 301], res)

    # Los campos de formulario de lo agregado deben seguir siendo campos.
    from pypdf.generic import (ArrayObject, DictionaryObject, NameObject,
                               NumberObject, TextStringObject)

    def con_campo(path, nombre):
        w = pypdf.PdfWriter()
        page = w.add_blank_page(600, 792)
        campo = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Tx"),
            NameObject("/T"): TextStringObject(nombre),
            NameObject("/V"): TextStringObject("lleno"),
            NameObject("/Rect"): ArrayObject([NumberObject(n) for n in (10, 10, 200, 40)]),
        })
        ref = w._add_object(campo)
        page[NameObject("/Annots")] = ArrayObject([ref])
        w._root_object[NameObject("/AcroForm")] = DictionaryObject(
            {NameObject("/Fields"): ArrayObject([ref])})
        w.write(path)
        return path

    res = insertar(con_campo(r("f_base.pdf"), "campo_base"),
                   [con_campo(r("f_extra.pdf"), "campo_extra"), extra], 1)
    campos = pypdf.PdfReader(res["output"]).get_fields() if res["ok"] else None
    check("conserva campos de formulario de base y agregado",
          res["ok"] and res["added"] == 3 and set(campos or {}) >= {"campo_base", "campo_extra"},
          (res, campos))

    # Escaneo en gris de 16 bits: la mitad oscura debe seguir oscura.
    gris = Image.new("I;16", (2, 1))
    gris.putdata([0, 32768])
    check("imagen de 16 bits no sale quemada",
          [p[0] for p in P._a_rgb(Image, gris).getdata()] == [0, 128])

    # Falla a media escritura: no queda ni el PDF ni el temporal.
    previos = sorted(os.listdir(d))
    original = pypdf.PdfWriter.write

    def disco_lleno(self, stream):
        stream.write(b"%PDF-")
        raise OSError("disco lleno")

    ap = P.open_pdf(base)
    pypdf.PdfWriter.write = disco_lleno
    try:
        res = P.insert_pages_do(ap["pypdf"], ap["reader"], base, [r("transp.png")], 0)
    finally:
        pypdf.PdfWriter.write = original
    check("si falla la escritura no queda nada a medias",
          not res["ok"] and sorted(os.listdir(d)) == previos, res)

    # images_to_pdf_do comparte la conversion a RGB.
    res = P.images_to_pdf_do(Image, [r("transp.png"), r("ancha.jpg")], r("imgs.pdf"))
    check("Imagenes a PDF sigue funcionando",
          res["ok"] and len(pypdf.PdfReader(r("imgs.pdf")).pages) == 2, res)

sys.exit(1 if fallos else 0)
