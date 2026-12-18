"""Herramientas PDF: unir, dividir, rotar, eliminar, reordenar, extraer texto, convertir y mas."""

import getpass
import io
import os

from rich.markup import escape
from rich.prompt import Prompt
from utils import console
from tools._file_helpers import safe_output_path as _safe_output_path


# ============================================================
# --- Logica (sin UI) ---
# ============================================================
#
# Funciones puras: reciben todo por parametro y devuelven datos
# (dict/list/tuple). No imprimen nada, no preguntan nada. Los
# errores se devuelven como dato ({"ok": False, "error": "..."})
# o se dejan propagar como excepcion. Pueden tocar disco, eso es
# trabajo real, no interfaz.


def _import_pypdf():
    """Import lazy de pypdf. Retorna el modulo o None (sin imprimir nada)."""
    try:
        import pypdf
        return pypdf
    except ImportError:
        return None


def _import_pillow():
    """Import lazy de Pillow. Retorna Image o None (sin imprimir nada)."""
    try:
        from PIL import Image
        return Image
    except ImportError:
        return None


def _import_pymupdf():
    """Import lazy de PyMuPDF (opcional). Retorna fitz o None (sin imprimir nada)."""
    try:
        import fitz
        return fitz
    except ImportError:
        return None


def _import_docx():
    """Import lazy de python-docx. Retorna la clase Document o None."""
    try:
        from docx import Document
        return Document
    except ImportError:
        return None


def pdf_to_word_do(fitz, Document, path, output, overwrite=False):
    """Convierte un PDF a Word (.docx) extrayendo el texto por bloques.

    Es extraccion de TEXTO simple (parrafos editables): NO reconstruye tablas ni
    columnas complejas (eso requeriria pdf2docx + opencv, que pesa mucho). Cada
    bloque de texto del PDF se agrega como un parrafo, en orden de lectura, con
    un salto de pagina entre paginas.

    Si overwrite=True (la interfaz ya confirmo reemplazar, p.ej. el dialogo
    nativo), se escribe en la ruta exacta; si no, se evita sobrescribir con un
    sufijo (_safe_output_path).

    Retorna dict {"ok": True, "output", "pages", "empty"(bool)} o
    {"ok": False, "error": "open_error"|"encrypted"|"convert_error", "detail"}.
    """
    try:
        doc = fitz.open(path)
    except Exception as e:  # noqa: BLE001 - archivo corrupto/invalido
        return {"ok": False, "error": "open_error", "detail": str(e)}

    # PDF cifrado: intentar con password vacio; si sigue cifrado, abortar.
    if doc.is_encrypted and not doc.authenticate(""):
        doc.close()
        return {"ok": False, "error": "encrypted"}

    try:
        word = Document()
        n_pages = doc.page_count
        con_texto = False
        for i in range(n_pages):
            page = doc.load_page(i)
            # (x0, y0, x1, y1, texto, block_no, block_type); block_type 1 = imagen.
            bloques = page.get_text("blocks")
            # Orden de lectura: arriba->abajo, luego izquierda->derecha.
            bloques.sort(key=lambda b: (round(b[1]), round(b[0])))
            for b in bloques:
                if len(b) >= 7 and b[6] != 0:
                    continue  # bloque de imagen, no de texto
                texto = (b[4] or "").strip()
                if texto:
                    word.add_paragraph(texto)
                    con_texto = True
            if i < n_pages - 1:
                word.add_page_break()

        if not overwrite:
            output = _safe_output_path(output)
        word.save(output)
        return {"ok": True, "output": output, "pages": n_pages, "empty": not con_texto}
    except Exception as e:  # noqa: BLE001 - error al leer paginas o guardar
        return {"ok": False, "error": "convert_error", "detail": str(e)}
    finally:
        doc.close()


MENSAJE_NO_CRYPTO = (
    "Este PDF usa cifrado AES y a esta versión le falta el componente para "
    "leerlo. Descarga la versión más reciente de SalvaGodinez."
)


def _abrir_reader(pypdf, path):
    """Crea el PdfReader y lo deja LEIBLE (descifra con password vacio).

    Retorna (reader, None) si se puede leer, o (None, dict_de_error) con el
    mismo formato que usan open_pdf/read_pdf_total:
      "no_crypto"  -> el PDF usa AES y falta `cryptography` en esta instalacion
      "corrupt"    -> no se pudo parsear (pypdf lanza de todo con PDFs raros)
      "encrypted"  -> exige una contrasena que no es la vacia

    Dos trampas de pypdf que antes dejaban la herramienta muda o mentirosa:
      - PdfReader() lanza DependencyError (no PdfReadError) con un PDF AES si
        falta `cryptography`; sin atraparla, el clic en "Elegir PDF" no hacia
        NADA en la GUI (la excepcion se perdia en el callback de tkinter).
      - `reader.is_encrypted` sigue en True aunque decrypt("") haya funcionado,
        asi que usarlo para decidir rechazaba todo PDF cifrado con clave de
        usuario vacia (muy comun: PDFs "protegidos" solo contra edicion).
        Lo que dice si se pudo abrir es el valor que devuelve decrypt().
    """
    try:
        reader = pypdf.PdfReader(path)
    except pypdf.errors.DependencyError as e:
        return None, {"ok": False, "error": "no_crypto", "detail": str(e)}
    except Exception as e:  # noqa: BLE001 - pypdf lanza de todo con PDFs danados
        return None, {"ok": False, "error": "corrupt", "detail": str(e)}

    if reader.is_encrypted:
        try:
            abierto = bool(reader.decrypt(""))
        except pypdf.errors.DependencyError as e:
            return None, {"ok": False, "error": "no_crypto", "detail": str(e)}
        except Exception:  # noqa: BLE001 - clave vacia no valida
            abierto = False
        if not abierto:
            return None, {"ok": False, "error": "encrypted"}
    return reader, None


def open_pdf(path):
    """Abre un PdfReader manejando corrupcion y cifrado (password vacio).

    Retorna dict:
      {"ok": True, "pypdf": pypdf, "reader": reader}
      {"ok": False, "error": "no_pypdf" | "not_found" | "corrupt" | "encrypted", "detail": opcional}
    """
    pypdf = _import_pypdf()
    if not pypdf:
        return {"ok": False, "error": "no_pypdf"}
    if not os.path.isfile(path):
        return {"ok": False, "error": "not_found"}
    # Un PDF cifrado no falla al abrir con PdfReader, pero tumba la app al
    # acceder a .pages: _abrir_reader lo descifra con password vacio (comun en
    # PDFs "protegidos" solo para edicion) o reporta por que no se pudo.
    reader, error = _abrir_reader(pypdf, path)
    if error:
        return error

    return {"ok": True, "pypdf": pypdf, "reader": reader}


def read_pdf_total(path):
    """Abre un PDF y retorna su total de paginas (maneja cifrado como open_pdf).

    Retorna dict {"ok": True, "pypdf", "reader", "total"} o
    {"ok": False, "error": "no_pypdf"|"not_found"|"corrupt"|"encrypted"|"no_crypto", "detail": opcional}.
    """
    pypdf = _import_pypdf()
    if not pypdf:
        return {"ok": False, "error": "no_pypdf"}
    if not os.path.isfile(path):
        return {"ok": False, "error": "not_found"}
    # Igual que open_pdf: un PDF cifrado no falla al abrir con PdfReader, pero
    # tumba len(reader.pages) con FileNotDecryptedError.
    reader, error = _abrir_reader(pypdf, path)
    if error:
        return error

    try:
        total = len(reader.pages)
    except Exception as e:
        return {"ok": False, "error": "corrupt", "detail": str(e)}
    return {"ok": True, "pypdf": pypdf, "reader": reader, "total": total}


def read_pdf_for_protect(path):
    """Abre un PDF sin manejo de cifrado, para el flujo proteger/desproteger.

    Retorna dict {"ok": True, "pypdf", "reader"} o
    {"ok": False, "error": "no_pypdf"|"not_found"|"read_error", "detail": opcional}.
    """
    pypdf = _import_pypdf()
    if not pypdf:
        return {"ok": False, "error": "no_pypdf"}
    if not os.path.isfile(path):
        return {"ok": False, "error": "not_found"}
    try:
        reader = pypdf.PdfReader(path)
    except pypdf.errors.DependencyError as e:
        return {"ok": False, "error": "no_crypto", "detail": str(e)}
    except Exception as e:  # noqa: BLE001 - pypdf lanza de todo con PDFs danados
        return {"ok": False, "error": "read_error", "detail": str(e)}
    return {"ok": True, "pypdf": pypdf, "reader": reader}


def parse_page_selection(selection: str, total: int):
    """Parsea seleccion de paginas tipo '1,3,5' o '2-4' o '1,3-5,8'.

    Retorna (indices, error): indices es un set 0-based si tuvo exito
    (error es None), o None si hubo error (error trae el mensaje).
    """
    indices = set()
    parts = selection.replace(" ", "").split(",")
    for part in parts:
        if "-" in part:
            try:
                start, end = part.split("-")
                start, end = int(start), int(end)
                if start < 1 or end > total or start > end:
                    return None, f"Rango inválido: {part}. El PDF tiene páginas 1-{total}."
                indices.update(range(start - 1, end))
            except ValueError:
                return None, f"Formato inválido: {part}. Usa: inicio-fin (ej: 2-4)"
        else:
            try:
                num = int(part)
                if num < 1 or num > total:
                    return None, f"Página {num} fuera de rango. El PDF tiene páginas 1-{total}."
                indices.add(num - 1)
            except ValueError:
                return None, f"Formato inválido: {part}. Usa números separados por comas."
    return indices, None


def parse_reorder(order_str: str, total: int):
    """Parsea el nuevo orden de paginas (ej: '3,1,2,5,4').

    Retorna (new_order, error): new_order es lista de ints 1-based si tuvo
    exito, o None si hubo error (error trae el mensaje).
    """
    try:
        new_order = [int(x.strip()) for x in order_str.split(",")]
    except ValueError:
        return None, "Formato inválido. Usa números separados por comas."
    if sorted(new_order) != list(range(1, total + 1)):
        return None, f"Debes incluir todas las páginas (1-{total}) exactamente una vez."
    return new_order, None


def parse_dpi(dpi_str: str):
    """Valida el DPI ingresado. Retorna (dpi, error)."""
    try:
        dpi = int(dpi_str)
        if dpi < 72 or dpi > 600:
            return None, "DPI debe estar entre 72 y 600."
    except ValueError:
        return None, "DPI inválido."
    return dpi, None


def get_pdf_metadata_fields(meta):
    """Extrae los campos con valor de un objeto metadata de pypdf.

    Retorna una lista de tuplas (label, value) solo con los campos
    que tienen valor.
    """
    fields = [
        ("Título", meta.title),
        ("Autor", meta.author),
        ("Asunto", meta.subject),
        ("Creador", meta.creator),
        ("Productor", meta.producer),
        ("Fecha creación", str(meta.creation_date) if meta.creation_date else None),
        ("Fecha modificación", str(meta.modification_date) if meta.modification_date else None),
    ]
    return [(label, value) for label, value in fields if value]


def merge_pdfs_do(paths, output, overwrite=False):
    """Une multiples PDFs (paths) en un solo archivo (output).

    Si overwrite=True (la interfaz YA confirmo reemplazar, p.ej. el dialogo
    nativo de Windows pregunto "el archivo existe, reemplazar?"), se escribe en
    la ruta exacta en vez de renombrar a "_1". El guard "no pisar un PDF de
    entrada" (same_as_input) SIEMPRE se respeta, con o sin overwrite.

    Retorna dict {"ok": True, "output", "total_pages", "warnings"} o
    {"ok": False, "error": "no_pypdf"|"same_as_input"|"no_pages"|"write_error",
     "detail": opcional, "warnings": [...]}.
    """
    pypdf = _import_pypdf()
    if not pypdf:
        return {"ok": False, "error": "no_pypdf"}

    input_abspaths = {os.path.abspath(p) for p in paths}
    if os.path.abspath(output) in input_abspaths:
        return {"ok": False, "error": "same_as_input"}

    if not overwrite:
        output = _safe_output_path(output)

    warnings = []
    try:
        writer = pypdf.PdfWriter()
        for path in paths:
            try:
                reader = pypdf.PdfReader(path)
                if reader.is_encrypted:
                    reader.decrypt("")
                for page in reader.pages:
                    writer.add_page(page)
            except Exception as e:
                warnings.append(f"PDF corrupto, cifrado o inválido: {os.path.basename(path)} — {e}")
                continue

        if len(writer.pages) == 0:
            return {"ok": False, "error": "no_pages", "warnings": warnings}

        with open(output, "wb") as f:
            writer.write(f)

        return {"ok": True, "output": output, "total_pages": len(writer.pages), "warnings": warnings}
    except (pypdf.errors.PdfReadError, OSError) as e:
        return {"ok": False, "error": "write_error", "detail": str(e), "warnings": warnings}


def split_pdf_do(pypdf, reader, path, output_dir, mode, rango=None):
    """Ejecuta la division de un PDF ya abierto (individual o por rango)."""
    try:
        os.makedirs(output_dir, exist_ok=True)
    except OSError as e:
        return {"ok": False, "error": "write_error", "detail": str(e)}
    base_name = os.path.splitext(os.path.basename(path))[0]
    total = len(reader.pages)

    if mode == "individual":
        try:
            for i, page in enumerate(reader.pages, 1):
                writer = pypdf.PdfWriter()
                writer.add_page(page)
                out_path = _safe_output_path(os.path.join(output_dir, f"{base_name}_pag{i}.pdf"))
                with open(out_path, "wb") as f:
                    writer.write(f)
        except OSError as e:
            return {"ok": False, "error": "write_error", "detail": str(e)}
        return {"ok": True, "mode": "individual", "total": total, "output_dir": output_dir}

    # modo rango
    try:
        start, end = rango.split("-")
        start, end = int(start), int(end)
        if start < 1 or end > total or start > end:
            return {"ok": False, "error": "invalid_range", "total": total}
    except ValueError:
        return {"ok": False, "error": "invalid_format"}

    try:
        writer = pypdf.PdfWriter()
        for i in range(start - 1, end):
            writer.add_page(reader.pages[i])

        out_path = _safe_output_path(os.path.join(output_dir, f"{base_name}_pag{start}-{end}.pdf"))
        with open(out_path, "wb") as f:
            writer.write(f)
    except OSError as e:
        return {"ok": False, "error": "write_error", "detail": str(e)}
    except Exception as e:
        # Una pagina corrupta al copiarla puede lanzar errores de pypdf fuera
        # de OSError; que no tumbe la app (mismo criterio que rotate/delete/...).
        return {"ok": False, "error": "write_error", "detail": str(e)}
    return {"ok": True, "mode": "rango", "output": out_path, "pages": end - start + 1}


def rotate_pages_do(pypdf, reader, path, angle, indices):
    """Rota las paginas en `indices` (0-based) por `angle` grados y guarda copia."""
    try:
        writer = pypdf.PdfWriter()
        for i, page in enumerate(reader.pages):
            if i in indices:
                page.rotate(angle)
            writer.add_page(page)

        base_name = os.path.splitext(path)[0]
        output = _safe_output_path(f"{base_name}_rotado.pdf")
        with open(output, "wb") as f:
            writer.write(f)

        return {"ok": True, "output": output, "rotated_count": len(indices)}
    except (pypdf.errors.PdfReadError, OSError) as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def delete_pages_do(pypdf, reader, path, indices):
    """Elimina las paginas en `indices` (0-based) y guarda copia."""
    try:
        total = len(reader.pages)
        writer = pypdf.PdfWriter()
        for i, page in enumerate(reader.pages):
            if i not in indices:
                writer.add_page(page)

        base_name = os.path.splitext(path)[0]
        output = _safe_output_path(f"{base_name}_editado.pdf")
        with open(output, "wb") as f:
            writer.write(f)

        remaining = total - len(indices)
        return {"ok": True, "output": output, "deleted": len(indices), "remaining": remaining}
    except (pypdf.errors.PdfReadError, OSError) as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def reorder_pages_do(pypdf, reader, path, new_order):
    """Reordena las paginas segun `new_order` (lista 1-based) y guarda copia."""
    try:
        writer = pypdf.PdfWriter()
        for num in new_order:
            writer.add_page(reader.pages[num - 1])

        base_name = os.path.splitext(path)[0]
        output = _safe_output_path(f"{base_name}_reordenado.pdf")
        with open(output, "wb") as f:
            writer.write(f)

        return {"ok": True, "output": output}
    except (pypdf.errors.PdfReadError, OSError) as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def extract_text_do(pypdf, reader, path):
    """Extrae el texto de todas las paginas y lo guarda en un .txt."""
    try:
        text_parts = []
        for i, page in enumerate(reader.pages, 1):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(f"--- Página {i} ---\n{page_text}")

        if not text_parts:
            return {"ok": False, "error": "no_text"}

        full_text = "\n\n".join(text_parts)

        base_name = os.path.splitext(path)[0]
        output = _safe_output_path(f"{base_name}.txt")
        with open(output, "w", encoding="utf-8") as f:
            f.write(full_text)

        return {"ok": True, "output": output, "chars": len(full_text)}
    except (pypdf.errors.PdfReadError, OSError) as e:
        return {"ok": False, "error": "extract_error", "detail": str(e)}
    except Exception as e:
        return {"ok": False, "error": "extract_error", "detail": str(e)}


def _a_rgb(Image, img):
    """Devuelve la imagen en RGB (lo que admite un PDF), cerrando la anterior."""
    if img.mode == "RGB":
        return img
    # Escaneos en gris de 16 bits: convert() recorta a 255 y salen casi blancos.
    if img.mode.startswith("I;16"):
        gris = img.convert("I").point(lambda v: v * (1 / 256)).convert("L")
        img.close()
        img = gris
    # RGBA/P/LA → RGB sobre fondo blanco para no dejar transparencias en negro.
    if img.mode in ("RGBA", "P", "LA"):
        background = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
        img.close()
        return background
    converted = img.convert("RGB")
    img.close()
    return converted


# ============================================================
# --- Agregar paginas ---
# ============================================================

EXTENSIONES_IMAGEN = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
_CARTA = (612.0, 792.0)  # puntos


def parse_insert_position(modo: str, pagina_str: str, total: int):
    """Traduce donde insertar a "cuantas paginas del original van antes".

    modo: "inicio" | "final" | "despues" (usa pagina_str).
    Retorna (posicion, error): posicion entre 0 y total.
    """
    if modo == "inicio":
        return 0, None
    if modo == "final":
        return total, None
    try:
        num = int(pagina_str.strip())
    except ValueError:
        return None, "Escribe el número de página después de la cual van las nuevas."
    if num < 1 or num > total:
        return None, f"Página {num} fuera de rango. El PDF tiene páginas 1-{total}."
    return num, None


def _imagen_a_pagina(pypdf, Image, path, ancho, alto):
    """Convierte una imagen en una pagina PDF que cabe en (ancho, alto) puntos.

    Sin escalar, una foto de celular de 4000 px saldria como una pagina de
    metro y medio junto a las hojas carta del original.
    """
    from PIL import ImageOps

    with Image.open(path) as original:
        # Las fotos de celular guardan el giro en EXIF en vez de rotar los pixeles.
        img = _a_rgb(Image, ImageOps.exif_transpose(original))
        buf = io.BytesIO()
        try:
            img.save(buf, "PDF")
        finally:
            img.close()
    buf.seek(0)
    page = pypdf.PdfReader(buf).pages[0]
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    # Una imagen apaisada usa la hoja acostada.
    if (w > h) != (ancho > alto):
        ancho, alto = alto, ancho
    page.scale_by(min(ancho / w, alto / h))
    return page


def _tamano_visible(page):
    """(ancho, alto) de la pagina tal como se ve, contando su rotacion."""
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    return (h, w) if page.rotation % 180 else (w, h)


def insert_pages_do(pypdf, reader, path, sources, position):
    """Inserta PDFs y/o imagenes (`sources`, en orden) dentro de un PDF abierto.

    Cada elemento de `sources` es una ruta o una tupla (ruta, hojas). `hojas`
    solo aplica a PDF: "3", "2-4" o "1,3-5" mete solo esas hojas de ese PDF;
    vacio o None mete todas. Asi se puede agregar UNA hoja de otro PDF sin
    tener que extraerla antes con Dividir.

    `position` es cuantas paginas del original quedan antes de lo nuevo (0 = al
    principio). Guarda una copia. Si un archivo a agregar falla no se escribe
    nada: un PDF al que le faltan hojas sin que se note es peor que un error.

    Retorna {"ok": True, "output", "added", "total_pages"} o
    {"ok": False, "error": "source_error", "source", "reason"[, "detail"]} o
    {"ok": False, "error": <detalle>}.
    """
    try:
        writer = pypdf.PdfWriter(clone_from=reader)
        total = len(writer.pages)
        if total:
            vecina = writer.pages[min(max(position - 1, 0), total - 1)]
            ancho, alto = _tamano_visible(vecina)
        else:
            ancho, alto = _CARTA

        index = position
        for item in sources:
            source, hojas = item if isinstance(item, tuple) else (item, None)
            hojas = (hojas or "").strip()

            def fallo(reason, detail=None):
                res = {"ok": False, "error": "source_error",
                       "source": source, "reason": reason}
                if detail:
                    res["detail"] = detail
                return res

            if not os.path.isfile(source):
                return fallo("not_found")
            ext = os.path.splitext(source)[1].lower()
            try:
                if ext == ".pdf":
                    extra, error = _abrir_reader(pypdf, source)
                    if error:
                        return fallo(error["error"])
                    elegidas = None
                    if hojas:
                        indices, err = parse_page_selection(hojas, len(extra.pages))
                        if err:
                            return fallo("bad_pages", err)
                        elegidas = sorted(indices)
                    # merge (y no pagina por pagina) para que los campos de
                    # formulario de lo agregado sigan funcionando.
                    antes = len(writer.pages)
                    writer.merge(position=index, fileobj=extra, pages=elegidas,
                                 import_outline=False)
                    index += len(writer.pages) - antes
                elif ext in EXTENSIONES_IMAGEN:
                    Image = _import_pillow()
                    if not Image:
                        return fallo("no_pillow")
                    page = _imagen_a_pagina(pypdf, Image, source, ancho, alto)
                    writer.insert_page(page, index)
                    index += 1
                else:
                    return fallo("unsupported")
            except Exception:  # noqa: BLE001 - pypdf/Pillow lanzan de todo
                return fallo("corrupt")

        base_name = os.path.splitext(path)[0]
        output = _safe_output_path(f"{base_name}_con_paginas.pdf")
        # Se escribe aparte y se renombra: con el disco lleno o la red caida no
        # debe quedar un PDF a medias con cara de terminado.
        temporal = output + ".tmp"
        try:
            with open(temporal, "wb") as f:
                writer.write(f)
            os.replace(temporal, output)
        finally:
            if os.path.exists(temporal):
                os.remove(temporal)

        return {"ok": True, "output": output, "added": index - position,
                "total_pages": len(writer.pages)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


MENSAJES_FUENTE = {
    "not_found": "no se encontró el archivo.",
    "corrupt": "está dañado o no es un archivo válido.",
    "encrypted": "está protegido con contraseña; quítasela primero.",
    "no_crypto": "usa un cifrado que esta versión no puede abrir.",
    "no_pillow": "falta la librería Pillow para leer imágenes.",
    "unsupported": "no es un PDF ni una imagen JPG, PNG, BMP o WEBP.",
    "bad_pages": "esas hojas no existen en ese PDF.",
}


def mensaje_fuente(resultado: dict) -> str:
    """Mensaje para el usuario de un error "source_error" de insert_pages_do."""
    texto = MENSAJES_FUENTE[resultado["reason"]]
    if resultado.get("detail"):
        texto = f"{texto} {resultado['detail']}"
    return f"{os.path.basename(resultado['source'])}: {texto}"


def images_to_pdf_do(Image, paths, output):
    """Convierte una lista de imagenes a un solo PDF."""
    images = []
    try:
        for p in paths:
            images.append(_a_rgb(Image, Image.open(p)))

        if len(images) == 1:
            images[0].save(output, "PDF")
        else:
            images[0].save(output, "PDF", save_all=True, append_images=images[1:])

        return {"ok": True, "output": output, "count": len(images)}
    except Exception as e:
        return {"ok": False, "error": str(e)}
    finally:
        for img in images:
            try:
                img.close()
            except Exception:
                pass


def pdf_to_images_do(fitz, path, fmt, dpi, output_dir):
    """Convierte cada pagina de un PDF a imagen."""
    try:
        os.makedirs(output_dir, exist_ok=True)
    except OSError as e:
        return {"ok": False, "error": "write_error", "detail": str(e)}
    doc = None
    try:
        doc = fitz.open(path)
        base_name = os.path.splitext(os.path.basename(path))[0]
        zoom = dpi / 72
        matrix = fitz.Matrix(zoom, zoom)

        page_count = len(doc)
        for i, page in enumerate(doc, 1):
            pix = page.get_pixmap(matrix=matrix)
            ext = "png" if fmt == "png" else "jpg"
            out_path = _safe_output_path(os.path.join(output_dir, f"{base_name}_pag{i}.{ext}"))
            if fmt == "jpg":
                pix.save(out_path, jpg_quality=95)
            else:
                pix.save(out_path)

        return {"ok": True, "output_dir": output_dir, "count": page_count, "dpi": dpi}
    except Exception as e:
        return {"ok": False, "error": str(e)}
    finally:
        if doc is not None:
            doc.close()


def unprotect_pdf_do(pypdf, reader, password, base_name):
    """Quita la proteccion de un PDF ya abierto (cifrado) con `password`."""
    try:
        if not reader.decrypt(password):
            return {"ok": False, "error": "wrong_password"}
    except Exception:
        return {"ok": False, "error": "wrong_password_or_corrupt"}

    try:
        writer = pypdf.PdfWriter()
        for page in reader.pages:
            writer.add_page(page)

        output = _safe_output_path(f"{base_name}_desprotegido.pdf")
        with open(output, "wb") as f:
            writer.write(f)
    except OSError as e:
        return {"ok": False, "error": "write_error", "detail": str(e)}
    except Exception as e:
        return {"ok": False, "error": "write_error", "detail": str(e)}

    return {"ok": True, "output": output}


def protect_pdf_do(pypdf, reader, password, base_name):
    """Agrega proteccion con `password` a un PDF ya abierto (sin cifrar)."""
    try:
        writer = pypdf.PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.encrypt(password)

        output = _safe_output_path(f"{base_name}_protegido.pdf")
        with open(output, "wb") as f:
            writer.write(f)
    except OSError as e:
        return {"ok": False, "error": "write_error", "detail": str(e)}
    except Exception as e:
        return {"ok": False, "error": "write_error", "detail": str(e)}

    return {"ok": True, "output": output}


def clean_metadata_do(pypdf, reader, path):
    """Reescribe el PDF sin metadatos."""
    try:
        writer = pypdf.PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.add_metadata({
            "/Title": "",
            "/Author": "",
            "/Subject": "",
            "/Creator": "",
            "/Producer": "",
        })

        base_name = os.path.splitext(path)[0]
        output = _safe_output_path(f"{base_name}_limpio.pdf")
        with open(output, "wb") as f:
            writer.write(f)

        return {"ok": True, "output": output}
    except (pypdf.errors.PdfReadError, OSError) as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ============================================================
# --- Interfaz de consola ---
# ============================================================
#
# Adaptadores: preguntan al usuario (Prompt/Confirm/getpass), llaman a la
# logica de arriba y muestran resultados. Ninguna decision de negocio vive
# aca, solo el dialogo con el usuario.


def _get_pypdf():
    """Import lazy de pypdf para no crashear si no está instalado."""
    pypdf = _import_pypdf()
    if not pypdf:
        console.print(
            "[bold red]pypdf no está instalado.[/bold red]\n"
            "[dim]Ejecuta: pip install pypdf[/dim]"
        )
    return pypdf


def _get_pillow():
    """Import lazy de Pillow para no crashear si no está instalado."""
    Image = _import_pillow()
    if not Image:
        console.print(
            "[bold red]Pillow no está instalado.[/bold red]\n"
            "[dim]Ejecuta: pip install Pillow[/dim]"
        )
    return Image


def _get_pymupdf():
    """Import lazy de PyMuPDF (opcional, para PDF a imagenes)."""
    fitz = _import_pymupdf()
    if not fitz:
        console.print(
            "[bold red]PyMuPDF no está instalado.[/bold red]\n"
            "[dim]Ejecuta: pip install PyMuPDF[/dim]\n"
            "[dim]Esta dependencia es opcional y solo se necesita para 'PDF a Imágenes'.[/dim]"
        )
    return fitz


def _open_pdf_reader(prompt_text="[bold]Ruta del PDF[/bold]"):
    """Pide ruta al usuario, valida y abre PdfReader.

    Retorna (pypdf, reader, path) o None si falla.
    """
    pypdf = _get_pypdf()
    if not pypdf:
        return None

    path = Prompt.ask(prompt_text).strip().strip('"')
    result = open_pdf(path)
    if not result["ok"]:
        if result["error"] == "not_found":
            console.print("[red]Archivo no encontrado.[/red]")
        elif result["error"] == "corrupt":
            console.print(f"[red]Error al leer PDF (archivo corrupto o inválido): {escape(str(result['detail']))}[/red]")
        elif result["error"] == "encrypted":
            console.print("[red]El PDF está protegido con contraseña y no se puede procesar.[/red]")
        elif result["error"] == "no_crypto":
            console.print(f"[red]{MENSAJE_NO_CRYPTO}[/red]")
        else:
            console.print("[red]No se pudo abrir el PDF.[/red]")
        return None

    return result["pypdf"], result["reader"], path


def merge_pdfs() -> None:
    """Une multiples archivos PDF en uno solo."""
    pypdf = _get_pypdf()
    if not pypdf:
        return

    console.print("\n[bold cyan]Unir PDFs[/bold cyan]")
    console.print("[dim]Agrega todos los PDFs que necesites, no hay límite.[/dim]")
    console.print("[dim]Ingresa las rutas una por línea (línea vacía para terminar):[/dim]\n")

    paths = []
    while True:
        path = Prompt.ask(f"  [bold]PDF {len(paths) + 1}[/bold] (vacío para terminar)", default="").strip().strip('"')
        if not path:
            break
        if not os.path.isfile(path):
            console.print(f"  [red]Archivo no encontrado: {escape(path)}[/red]")
            continue
        paths.append(path)

    if len(paths) < 2:
        console.print("[yellow]Se necesitan al menos 2 PDFs para unir.[/yellow]")
        return

    output = Prompt.ask(
        "[bold]Ruta del PDF de salida[/bold]",
        default=os.path.join(os.path.dirname(paths[0]), "unido.pdf"),
    ).strip().strip('"')

    result = merge_pdfs_do(paths, output)

    for w in result.get("warnings", []):
        console.print(f"  [red]{escape(w)}[/red]")

    if not result["ok"]:
        if result["error"] == "same_as_input":
            console.print(
                "[red]La ruta de salida no puede ser igual a uno de los PDFs de entrada "
                "(se perdería el original). Elige otra ruta.[/red]"
            )
        elif result["error"] == "no_pages":
            console.print("[red]No se pudieron leer páginas de ninguno de los PDFs.[/red]")
        elif result["error"] == "write_error":
            console.print(f"[red]Error al unir PDFs: {escape(str(result['detail']))}[/red]")
        return

    console.print(f"\n[bold green]PDF unido creado: {escape(result['output'])} ({result['total_pages']} páginas)[/bold green]")


def split_pdf() -> None:
    """Divide un PDF en paginas individuales o por rango."""
    pypdf = _get_pypdf()
    if not pypdf:
        return

    console.print("\n[bold cyan]Dividir PDF[/bold cyan]")
    console.print("[dim]Separa un PDF en páginas individuales o extrae un rango específico.[/dim]")

    path = Prompt.ask("[bold]Ruta del PDF a dividir[/bold]").strip().strip('"')

    open_result = read_pdf_total(path)
    if not open_result["ok"]:
        if open_result["error"] == "not_found":
            console.print("[red]Archivo no encontrado.[/red]")
        elif open_result["error"] == "corrupt":
            console.print(f"[red]Error al leer PDF (archivo corrupto o inválido): {escape(str(open_result['detail']))}[/red]")
        elif open_result["error"] == "encrypted":
            console.print(
                "[red]El PDF está protegido con contraseña. Usa primero la opción "
                "'Proteger/Desproteger PDF' para quitarle la protección.[/red]"
            )
        elif open_result["error"] == "no_crypto":
            console.print(f"[red]{MENSAJE_NO_CRYPTO}[/red]")
        else:
            console.print("[red]No se pudo abrir el PDF.[/red]")
        return

    pypdf, reader, total = open_result["pypdf"], open_result["reader"], open_result["total"]
    console.print(f"[dim]El PDF tiene {total} páginas.[/dim]")

    mode = Prompt.ask(
        "[bold]Modo[/bold]",
        choices=["individual", "rango"],
        default="individual",
    )

    output_dir = Prompt.ask(
        "[bold]Carpeta de salida[/bold]",
        default=os.path.join(os.path.dirname(path), "pdf_dividido"),
    ).strip().strip('"')

    if mode == "individual":
        exec_result = split_pdf_do(pypdf, reader, path, output_dir, mode)
    else:
        rango = Prompt.ask("[bold]Rango (ej: 1-5)[/bold]").strip()
        exec_result = split_pdf_do(pypdf, reader, path, output_dir, mode, rango)

    if not exec_result["ok"]:
        if exec_result["error"] == "write_error":
            console.print(f"[red]Error al escribir archivo (revisa permisos o espacio en disco): {escape(str(exec_result['detail']))}[/red]")
        elif exec_result["error"] == "invalid_range":
            console.print(f"[red]Rango inválido. El PDF tiene páginas 1-{total}.[/red]")
        elif exec_result["error"] == "invalid_format":
            console.print("[red]Formato inválido. Usa: inicio-fin (ej: 1-5)[/red]")
        return

    if exec_result["mode"] == "individual":
        console.print(f"\n[bold green]{exec_result['total']} archivos creados en: {escape(exec_result['output_dir'])}[/bold green]")
    else:
        console.print(f"\n[bold green]PDF creado: {escape(exec_result['output'])} ({exec_result['pages']} páginas)[/bold green]")


def rotate_pages() -> None:
    """Rota paginas de un PDF (90, 180 o 270 grados)."""
    console.print("\n[bold cyan]Rotar Páginas[/bold cyan]")
    console.print("[dim]Rota todas o algunas páginas de un PDF.[/dim]")

    result = _open_pdf_reader("[bold]Ruta del PDF a rotar[/bold]")
    if not result:
        return
    pypdf, reader, path = result

    total = len(reader.pages)
    console.print(f"[dim]El PDF tiene {total} páginas.[/dim]")

    angle = Prompt.ask(
        "[bold]Ángulo de rotación[/bold]",
        choices=["90", "180", "270"],
        default="90",
    )
    angle = int(angle)

    scope = Prompt.ask(
        "[bold]Páginas a rotar[/bold] (todas / rango ej: 1,3,5 o 2-4)",
        default="todas",
    ).strip()

    # Determinar indices de paginas a rotar
    if scope.lower() == "todas":
        indices = list(range(total))
    else:
        indices, error = parse_page_selection(scope, total)
        if indices is None:
            console.print(f"[red]{escape(str(error))}[/red]")
            return

    exec_result = rotate_pages_do(pypdf, reader, path, angle, indices)
    if not exec_result["ok"]:
        console.print(f"[red]Error al rotar PDF: {escape(str(exec_result['error']))}[/red]")
        return

    console.print(
        f"\n[bold green]PDF rotado creado: {escape(exec_result['output'])} "
        f"({exec_result['rotated_count']} páginas rotadas {angle}°)[/bold green]"
    )


def delete_pages() -> None:
    """Elimina paginas especificas de un PDF."""
    console.print("\n[bold cyan]Eliminar Páginas[/bold cyan]")
    console.print("[dim]Elimina páginas específicas de un PDF.[/dim]")

    result = _open_pdf_reader("[bold]Ruta del PDF[/bold]")
    if not result:
        return
    pypdf, reader, path = result

    total = len(reader.pages)
    console.print(f"[dim]El PDF tiene {total} páginas.[/dim]")

    selection = Prompt.ask(
        "[bold]Páginas a eliminar[/bold] (ej: 1,3,5 o 2-4)",
    ).strip()

    indices, error = parse_page_selection(selection, total)
    if indices is None:
        console.print(f"[red]{escape(str(error))}[/red]")
        return

    if len(indices) >= total:
        console.print("[red]No puedes eliminar todas las páginas del PDF.[/red]")
        return

    exec_result = delete_pages_do(pypdf, reader, path, indices)
    if not exec_result["ok"]:
        console.print(f"[red]Error al editar PDF: {escape(str(exec_result['error']))}[/red]")
        return

    console.print(
        f"\n[bold green]PDF creado: {escape(exec_result['output'])} "
        f"({exec_result['deleted']} páginas eliminadas, {exec_result['remaining']} restantes)[/bold green]"
    )


def reorder_pages() -> None:
    """Reordena las paginas de un PDF."""
    console.print("\n[bold cyan]Reordenar Páginas[/bold cyan]")
    console.print("[dim]Cambia el orden de las páginas de un PDF.[/dim]")

    result = _open_pdf_reader("[bold]Ruta del PDF[/bold]")
    if not result:
        return
    pypdf, reader, path = result

    total = len(reader.pages)
    console.print(f"[dim]El PDF tiene {total} páginas. Orden actual: {','.join(str(i) for i in range(1, total + 1))}[/dim]")

    order_str = Prompt.ask(
        f"[bold]Nuevo orden[/bold] (ej: 3,1,2,5,4 — debe incluir las {total} páginas)",
    ).strip()

    new_order, error = parse_reorder(order_str, total)
    if new_order is None:
        console.print(f"[red]{escape(str(error))}[/red]")
        return

    exec_result = reorder_pages_do(pypdf, reader, path, new_order)
    if not exec_result["ok"]:
        console.print(f"[red]Error al reordenar PDF: {escape(str(exec_result['error']))}[/red]")
        return

    console.print(f"\n[bold green]PDF reordenado creado: {escape(exec_result['output'])}[/bold green]")


def extract_text() -> None:
    """Extrae el texto de un PDF a un archivo .txt."""
    console.print("\n[bold cyan]Extraer Texto[/bold cyan]")
    console.print("[dim]Extrae todo el texto de un PDF a un archivo de texto.[/dim]")

    result = _open_pdf_reader("[bold]Ruta del PDF[/bold]")
    if not result:
        return
    pypdf, reader, path = result

    total = len(reader.pages)
    console.print(f"[dim]El PDF tiene {total} páginas.[/dim]")

    exec_result = extract_text_do(pypdf, reader, path)
    if not exec_result["ok"]:
        if exec_result["error"] == "no_text":
            console.print("[yellow]No se pudo extraer texto del PDF (puede ser un PDF escaneado/imagen).[/yellow]")
        elif exec_result["error"] == "extract_error":
            console.print(f"[red]Error al extraer texto: {escape(str(exec_result['detail']))}[/red]")
        return

    console.print(f"\n[bold green]Texto extraído: {escape(exec_result['output'])} ({exec_result['chars']:,} caracteres)[/bold green]")


def images_to_pdf() -> None:
    """Convierte imagenes (JPG/PNG/BMP/WEBP) a un PDF."""
    Image = _get_pillow()
    if not Image:
        return

    console.print("\n[bold cyan]Imágenes a PDF[/bold cyan]")
    console.print("[dim]Convierte imágenes a un solo PDF. Formatos: JPG, PNG, BMP, WEBP.[/dim]")
    console.print("[dim]Ingresa las rutas una por línea (línea vacía para terminar):[/dim]\n")

    valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    paths = []
    while True:
        path = Prompt.ask(f"  [bold]Imagen {len(paths) + 1}[/bold] (vacío para terminar)", default="").strip().strip('"')
        if not path:
            break
        if not os.path.isfile(path):
            console.print(f"  [red]Archivo no encontrado: {escape(path)}[/red]")
            continue
        ext = os.path.splitext(path)[1].lower()
        if ext not in valid_exts:
            console.print(f"  [red]Formato no soportado: {escape(ext)}. Usa JPG, PNG, BMP o WEBP.[/red]")
            continue
        paths.append(path)

    if not paths:
        console.print("[yellow]No se agregaron imágenes.[/yellow]")
        return

    output = Prompt.ask(
        "[bold]Ruta del PDF de salida[/bold]",
        default=os.path.join(os.path.dirname(paths[0]), "imágenes.pdf"),
    ).strip().strip('"')
    output = _safe_output_path(output)

    exec_result = images_to_pdf_do(Image, paths, output)
    if not exec_result["ok"]:
        console.print(f"[red]Error al crear PDF (posible imagen inválida o demasiado grande): {escape(str(exec_result['error']))}[/red]")
        return

    console.print(f"\n[bold green]PDF creado: {escape(exec_result['output'])} ({exec_result['count']} imágenes)[/bold green]")


def pdf_to_images() -> None:
    """Convierte cada pagina de un PDF a imagen (PNG/JPG)."""
    fitz = _get_pymupdf()
    if not fitz:
        return

    console.print("\n[bold cyan]PDF a Imágenes[/bold cyan]")
    console.print("[dim]Convierte cada página de un PDF a imagen PNG o JPG.[/dim]")

    path = Prompt.ask("[bold]Ruta del PDF[/bold]").strip().strip('"')
    if not os.path.isfile(path):
        console.print("[red]Archivo no encontrado.[/red]")
        return

    fmt = Prompt.ask(
        "[bold]Formato de salida[/bold]",
        choices=["png", "jpg"],
        default="png",
    )

    dpi_str = Prompt.ask("[bold]DPI[/bold] (resolución)", default="150").strip()
    dpi, error = parse_dpi(dpi_str)
    if dpi is None:
        console.print(f"[red]{escape(str(error))}[/red]")
        return

    output_dir = Prompt.ask(
        "[bold]Carpeta de salida[/bold]",
        default=os.path.join(os.path.dirname(path), "pdf_imagenes"),
    ).strip().strip('"')

    exec_result = pdf_to_images_do(fitz, path, fmt, dpi, output_dir)
    if not exec_result["ok"]:
        console.print(f"[red]Error al convertir PDF a imágenes: {escape(str(exec_result['error']))}[/red]")
        return

    console.print(
        f"\n[bold green]{exec_result['count']} imágenes creadas en: {escape(exec_result['output_dir'])} "
        f"({exec_result['dpi']} DPI)[/bold green]"
    )


def pdf_to_word() -> None:
    """Convierte un PDF a Word (.docx) extrayendo su texto."""
    fitz = _get_pymupdf()
    if not fitz:
        return
    Document = _import_docx()
    if not Document:
        console.print(
            "[red]Esta versión no incluye python-docx, necesario para crear el "
            "archivo Word.[/red]"
        )
        return

    console.print("\n[bold cyan]PDF a Word[/bold cyan]")
    console.print(
        "[dim]Extrae el texto del PDF a un .docx editable. Es texto simple: no "
        "reconstruye tablas ni columnas complejas.[/dim]"
    )

    path = Prompt.ask("[bold]Ruta del PDF[/bold]").strip().strip('"')
    if not os.path.isfile(path):
        console.print("[red]Archivo no encontrado.[/red]")
        return

    output = Prompt.ask(
        "[bold]Ruta del Word de salida[/bold]",
        default=os.path.splitext(path)[0] + ".docx",
    ).strip().strip('"')

    exec_result = pdf_to_word_do(fitz, Document, path, output)
    if not exec_result["ok"]:
        if exec_result["error"] == "encrypted":
            console.print(
                "[red]El PDF está protegido con password. Desprotégelo primero "
                "(opción Proteger/Desproteger PDF).[/red]"
            )
        else:
            console.print(
                f"[red]No se pudo convertir el PDF a Word: "
                f"{escape(str(exec_result.get('detail', exec_result['error'])))}[/red]"
            )
        return

    if exec_result.get("empty"):
        console.print(
            "[yellow]El PDF no tenía texto seleccionable (puede ser un escaneo o "
            "imagen); el Word quedó vacío.[/yellow]"
        )
    console.print(
        f"\n[bold green]Word creado: {escape(exec_result['output'])} "
        f"({exec_result['pages']} páginas)[/bold green]"
    )


def protect_pdf() -> None:
    """Protege o desprotege un PDF con password."""
    console.print("\n[bold cyan]Proteger/Desproteger PDF[/bold cyan]")
    console.print("[dim]Agrega o quita protección con password a un PDF.[/dim]")

    pypdf = _get_pypdf()
    if not pypdf:
        return

    path = Prompt.ask("[bold]Ruta del PDF[/bold]").strip().strip('"')
    if not os.path.isfile(path):
        console.print("[red]Archivo no encontrado.[/red]")
        return

    open_result = read_pdf_for_protect(path)
    if not open_result["ok"]:
        if open_result["error"] == "no_crypto":
            console.print(f"[red]{MENSAJE_NO_CRYPTO}[/red]")
        else:
            console.print(f"[red]Error al leer PDF: {escape(str(open_result.get('detail', '')))}[/red]")
        return
    pypdf, reader = open_result["pypdf"], open_result["reader"]

    base_name = os.path.splitext(path)[0]

    if reader.is_encrypted:
        # Desproteger
        console.print("[dim]El PDF está protegido con password.[/dim]")
        password = getpass.getpass("Password actual: ")

        exec_result = unprotect_pdf_do(pypdf, reader, password, base_name)
        if not exec_result["ok"]:
            if exec_result["error"] == "wrong_password":
                console.print("[red]Password incorrecto.[/red]")
            elif exec_result["error"] == "wrong_password_or_corrupt":
                console.print("[red]Password incorrecto o PDF corrupto.[/red]")
            elif exec_result["error"] == "write_error":
                console.print(f"[red]Error al guardar PDF (revisa permisos o espacio en disco): {escape(str(exec_result['detail']))}[/red]")
            return

        console.print(f"\n[bold green]PDF desprotegido creado: {escape(exec_result['output'])}[/bold green]")
    else:
        # Proteger
        console.print("[dim]El PDF no tiene protección.[/dim]")
        password = getpass.getpass("Nueva password: ")
        if not password:
            console.print("[yellow]Password vacío, operación cancelada.[/yellow]")
            return

        confirm = getpass.getpass("Confirmar password: ")
        if password != confirm:
            console.print("[red]Las passwords no coinciden.[/red]")
            return

        exec_result = protect_pdf_do(pypdf, reader, password, base_name)
        if not exec_result["ok"]:
            console.print(f"[red]Error al guardar PDF (revisa permisos o espacio en disco): {escape(str(exec_result['detail']))}[/red]")
            return

        console.print(f"\n[bold green]PDF protegido creado: {escape(exec_result['output'])}[/bold green]")


def pdf_metadata() -> None:
    """Muestra y permite limpiar los metadatos de un PDF."""
    console.print("\n[bold cyan]Ver/Limpiar Metadatos[/bold cyan]")
    console.print("[dim]Muestra información del PDF y permite limpiar metadatos.[/dim]")

    result = _open_pdf_reader("[bold]Ruta del PDF[/bold]")
    if not result:
        return
    pypdf, reader, path = result

    total = len(reader.pages)
    meta = reader.metadata

    console.print(f"\n[bold]Información del PDF:[/bold]")
    console.print(f"  Páginas: {total}")

    if meta:
        fields = get_pdf_metadata_fields(meta)
        if fields:
            for label, value in fields:
                console.print(f"  {label}: {escape(str(value))}")
        else:
            console.print("  [dim]No hay metadatos adicionales.[/dim]")
    else:
        console.print("  [dim]No hay metadatos.[/dim]")

    action = Prompt.ask(
        "\n[bold]¿Limpiar metadatos?[/bold]",
        choices=["si", "no"],
        default="no",
    )

    if action == "si":
        exec_result = clean_metadata_do(pypdf, reader, path)
        if not exec_result["ok"]:
            console.print(f"[red]Error al limpiar metadatos: {escape(str(exec_result['error']))}[/red]")
            return
        console.print(f"\n[bold green]PDF sin metadatos creado: {escape(exec_result['output'])}[/bold green]")


def insert_pages() -> None:
    """Agrega paginas (de otros PDF o imagenes) dentro de un PDF."""
    console.print("\n[bold cyan]Agregar páginas a un PDF[/bold cyan]\n")
    opened = _open_pdf_reader("[bold]Ruta del PDF al que le vas a agregar páginas[/bold]")
    if not opened:
        return
    pypdf, reader, path = opened
    try:
        total = len(reader.pages)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]No se pudo leer el PDF: {escape(str(e))}[/red]")
        return
    console.print(f"[dim]El PDF tiene {total} páginas.[/dim]")
    console.print("[dim]¿Qué quieres agregar? PDF o imágenes, uno por línea (línea vacía para terminar):[/dim]\n")

    sources = []
    while True:
        source = Prompt.ask(f"  [bold]Archivo {len(sources) + 1}[/bold] (vacío para terminar)", default="").strip().strip('"')
        if not source:
            break
        if not os.path.isfile(source):
            console.print(f"  [red]Archivo no encontrado: {escape(source)}[/red]")
            continue
        ext = os.path.splitext(source)[1].lower()
        if ext != ".pdf" and ext not in EXTENSIONES_IMAGEN:
            console.print("  [red]Solo PDF o imágenes JPG, PNG, BMP o WEBP.[/red]")
            continue
        if ext == ".pdf":
            hojas = Prompt.ask(
                "  [bold]¿Qué hojas de ese PDF?[/bold] (Enter = todas, ej: 3 o 2-4)",
                default="",
            ).strip()
            sources.append((source, hojas))
        else:
            sources.append(source)

    if not sources:
        console.print("[yellow]No se agregó ningún archivo.[/yellow]")
        return

    donde = Prompt.ask(
        "[bold]¿Después de qué página?[/bold] (0 = al principio)", default=str(total)
    ).strip()
    if donde == "0":
        position, error = parse_insert_position("inicio", "", total)
    else:
        position, error = parse_insert_position("despues", donde, total)
    if error:
        console.print(f"[red]{error}[/red]")
        return

    result = insert_pages_do(pypdf, reader, path, sources, position)
    if not result["ok"]:
        if result["error"] == "source_error":
            console.print(f"[red]{escape(mensaje_fuente(result))}[/red]")
        else:
            console.print(f"[red]Error al agregar páginas: {escape(str(result['error']))}[/red]")
        return

    console.print(
        f"\n[bold green]PDF creado: {escape(result['output'])} "
        f"(+{result['added']}, {result['total_pages']} páginas en total)[/bold green]"
    )


def pdf_menu() -> None:
    """Sub-menu de herramientas PDF."""
    while True:
        console.print(
            "\n[bold cyan]Herramientas PDF[/bold cyan]\n"
            "  [bold]1[/bold]  - Unir PDFs\n"
            "  [bold]2[/bold]  - Dividir PDF\n"
            "  [bold]3[/bold]  - Rotar Páginas\n"
            "  [bold]4[/bold]  - Eliminar Páginas\n"
            "  [bold]5[/bold]  - Reordenar Páginas\n"
            "  [bold]6[/bold]  - Extraer Texto\n"
            "  [bold]7[/bold]  - Imágenes a PDF\n"
            "  [bold]8[/bold]  - PDF a Imágenes\n"
            "  [bold]9[/bold]  - Proteger/Desproteger PDF\n"
            "  [bold]10[/bold] - Ver/Limpiar Metadatos\n"
            "  [bold]11[/bold] - PDF a Word\n"
            "  [bold]12[/bold] - Word/Excel/PowerPoint a PDF\n"
            "  [bold]13[/bold] - Agregar Páginas\n"
            "  [bold]0[/bold]  - Volver"
        )
        choice = Prompt.ask("[bold cyan]Opción[/bold cyan]", default="0")

        if choice == "1":
            merge_pdfs()
        elif choice == "2":
            split_pdf()
        elif choice == "3":
            rotate_pages()
        elif choice == "4":
            delete_pages()
        elif choice == "5":
            reorder_pages()
        elif choice == "6":
            extract_text()
        elif choice == "7":
            images_to_pdf()
        elif choice == "8":
            pdf_to_images()
        elif choice == "9":
            protect_pdf()
        elif choice == "10":
            pdf_metadata()
        elif choice == "11":
            pdf_to_word()
        elif choice == "12":
            # Import local: office_to_pdf importa de este modulo
            # (_safe_output_path), asi que importarlo arriba seria circular.
            from tools.office_to_pdf import office_to_pdf_menu
            office_to_pdf_menu()
        elif choice == "13":
            insert_pages()
        elif choice == "0":
            break
        else:
            console.print("[red]Opción no válida.[/red]")
