"""Funciones utilitarias compartidas entre searchers y tools."""

import atexit
import ctypes
import os
import string
import struct
import sys

from rich.console import Console

# Instancia compartida de Console para todo el proyecto. Se crea SIN archivo
# fijo a proposito: rich toma sys.stdout de forma dinamica, asi que si el modo
# texto crea una consola despues (asegurar_consola_texto) y redirige stdout,
# este console empieza a escribir ahi sin recrearse.
console = Console()


def asegurar_consola_texto() -> None:
    """Crea o adjunta una consola para el modo texto. Solo Windows.

    El .exe se compila como app de VENTANA (console=False): al abrir con la GUI
    no aparece ninguna consola negra. El truco viejo era compilar como consola y
    esconderla con ShowWindow(SW_HIDE), pero en Windows 11 eso ya NO funciona —
    la consola la hospeda Windows Terminal, que ignora ese hide, y la ventana
    negra quedaba detras de la GUI en vez de ocultarse.

    Como sin consola el modo texto no tendria donde imprimir, aqui se crea una
    SOLO cuando de verdad se usa (--consola, fallback de la GUI, o un crash):
    si el .exe se lanzo desde una cmd/PowerShell se reusa esa; si no, se crea
    una nueva. Luego se reconecta el stdio de Python a esa consola.
    """
    if os.name != "nt":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        ATTACH_PARENT_PROCESS = -1  # ctypes lo pasa como DWORD 0xFFFFFFFF
        if not kernel32.AttachConsole(ATTACH_PARENT_PROCESS):
            kernel32.AllocConsole()
        # La salida va en UTF-8 (con tildes): la consola debe interpretarla asi.
        # Sin esto, en cmd con cp850/cp437 (lo normal en Windows en espanol)
        # las tildes salian como "Ã³".
        # La pagina de codigos es de la consola, no del proceso: si no se
        # restaura al salir, la cmd del usuario se queda en 65001.
        cp_salida, cp_entrada = kernel32.GetConsoleOutputCP(), kernel32.GetConsoleCP()
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)
        if cp_salida:
            atexit.register(kernel32.SetConsoleOutputCP, cp_salida)
        if cp_entrada:
            atexit.register(kernel32.SetConsoleCP, cp_entrada)
        # Respetar redirecciones (> archivo, | tuberia): solo se reconecta un
        # flujo si no existe (el .exe de ventana no tiene) o es la consola.
        def _es_consola(flujo) -> bool:
            return flujo is None or (hasattr(flujo, "isatty") and flujo.isatty())
        if _es_consola(sys.stdout):
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace", buffering=1)
        if _es_consola(sys.stderr):
            sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace", buffering=1)
        if _es_consola(sys.stdin):
            sys.stdin = open("CONIN$", "r", encoding="utf-8", errors="replace")
    except OSError:
        # Si algo falla al montar la consola, el modo texto no imprimira, pero
        # la app no debe tumbarse por eso.
        pass


def ps_escape(value: str) -> str:
    """Escapa un valor para interpolacion segura en cadenas PowerShell con comillas dobles.

    Previene inyeccion de comandos via $(...), backticks y comillas.
    """
    # Orden: primero backtick (caracter de escape de PS), luego los demas
    value = value.replace("`", "``")
    value = value.replace('"', '`"')
    value = value.replace("$", "`$")
    # PowerShell trata como comillas las tipograficas (U+201C/D/E/F para dobles,
    # U+2018/9/A/B para simples). Un nombre de archivo con una de ellas cerraba
    # la cadena y permitia inyectar comandos. Windows las permite en nombres.
    for ch in "“”„‟‘’‚‛":
        value = value.replace(ch, "`" + ch)
    return value


def format_size(size_bytes: int) -> str:
    """Formatea bytes a unidad legible: '1.5 MB'."""
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def get_drives() -> list[str]:
    """Detecta las unidades de disco disponibles en Windows."""
    drives = []
    for letter in string.ascii_uppercase:
        path = f"{letter}:\\"
        if os.path.exists(path):
            drives.append(path)
    return drives


def read_lnk_target(lnk_path: str) -> str | None:
    """Lee la ruta destino de un archivo .lnk (shortcut de Windows).

    Implementacion basada en la especificacion [MS-SHLLINK] que extrae
    la ruta del LocalBasePath del formato Shell Link Binary (.lnk).
    """
    try:
        with open(lnk_path, "rb") as f:
            content = f.read()

        # Verificar magic number del formato .lnk
        if len(content) < 76:
            return None
        # HeaderSize debe ser 0x4C
        header_size = struct.unpack_from("<I", content, 0)[0]
        if header_size != 0x4C:
            return None

        # Flags en offset 0x14
        flags = struct.unpack_from("<I", content, 0x14)[0]
        has_link_target_id = flags & 0x01
        has_link_info = flags & 0x02

        offset = 0x4C  # Despues del header

        # Saltar LinkTargetIDList si existe
        if has_link_target_id:
            if offset + 2 > len(content):
                return None
            id_list_size = struct.unpack_from("<H", content, offset)[0]
            offset += 2 + id_list_size

        # Leer LinkInfo si existe
        if has_link_info:
            if offset + 20 > len(content):
                return None
            link_info_start = offset

            # LinkInfoFlags en offset+8: bit 0 = VolumeIDAndLocalBasePath
            link_info_flags = struct.unpack_from("<I", content, offset + 8)[0]
            if not (link_info_flags & 0x01):
                return None  # No hay ruta local (posible ruta de red)

            # LocalBasePathOffset esta en offset+16 dentro de LinkInfo
            local_base_path_offset = struct.unpack_from("<I", content, offset + 16)[0]

            path_start = link_info_start + local_base_path_offset
            if path_start >= len(content):
                return None

            # Leer string null-terminated (latin-1 para soportar acentos)
            end = content.index(b"\x00", path_start)
            path = content[path_start:end].decode("latin-1")
            if path and os.path.splitext(path)[1]:
                return path

        return None
    except (OSError, struct.error, ValueError):
        return None


def get_openpyxl():
    """Import lazy de openpyxl para no crashear si no esta instalado."""
    try:
        import openpyxl
        return openpyxl
    except ImportError:
        console.print(
            "[bold red]openpyxl no está instalado.[/bold red]\n"
            "[dim]Ejecuta: pip install openpyxl[/dim]"
        )
        return None


def deduplicate(results: list[dict]) -> list[dict]:
    """Elimina resultados duplicados por ruta."""
    seen = set()
    unique = []
    for r in results:
        key = r.get("ruta", "")
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique
