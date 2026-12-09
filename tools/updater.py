"""
Auto-updater: verifica GitHub Releases y ofrece descargar nueva version.
"""

import glob
import hashlib
import json
import os
import re
import ssl
import sys
import tempfile
import urllib.request

from rich.panel import Panel
from rich.progress import Progress, BarColumn, DownloadColumn, TransferSpeedColumn
from rich.prompt import Confirm
from rich.markup import escape
from utils import console

REPO = "ElBecerril/salva-godinez"
GITHUB_API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"

# Limite maximo razonable para el .exe del updater (evita descargas
# descontroladas o respuestas maliciosas con Content-Length falso/ausente).
MAX_DOWNLOAD_SIZE = 200 * 1024 * 1024  # 200 MB

# Llave PUBLICA de minisign con la que se firman los releases (la privada vive
# offline en la maquina del autor, nunca en el repo ni en GitHub Secrets).
#
# Mientras este vacia, el updater se comporta como siempre: verifica el SHA-256
# publicado en las notas del Release y nada mas. En cuanto se pegue aqui la
# llave, la firma pasa a ser OBLIGATORIA (fail-closed): un release sin .minisig
# valido deja de instalarse. Por eso se activa cuando ya haya al menos un
# release firmado; si no, el updater se rompe para todos los que tengan la
# version vieja.
#
# Es solo la segunda linea del archivo minisign.pub (el base64), sin el
# "untrusted comment:".
#
# Activa desde v2.9.0 (key id 1711E34BADA12B30). Los .exe anteriores no la
# traen y siguen actualizandose solo con SHA-256; de v2.9.0 en adelante, toda
# actualizacion debe venir firmada o no se instala.
MINISIGN_PUBLIC_KEY = "RWQwK6GtS+MRF6SeD1s+jwKuGr9dv6nXhN3uhmzyM21fxZPtCFmjD7K4"


# --- Logica (sin UI) ---


_SSL_CTX = None


def _get_ssl_context() -> ssl.SSLContext:
    """Contexto SSL con CA certs empaquetados (certifi).

    En el .exe congelado (PyInstaller/Windows), el modulo `ssl` no encuentra
    los certificados raiz del sistema, asi que `urlopen` contra
    https://api.github.com fallaba con CERTIFICATE_VERIFY_FAILED y el chequeo
    de actualizaciones volvia vacio EN SILENCIO (por eso el dialogo "no salia"
    sin haber tocado nunca la red con exito). certifi trae su propio bundle de
    CAs (el de Mozilla) y se empaqueta en el .exe, garantizando la
    verificacion en cualquier entorno.

    `import certifi` es perezoso a proposito: si no esta disponible (dev en
    Linux sin instalarlo), se cae al contexto por defecto del sistema, que ahi
    si funciona. La verificacion de certificado NUNCA se desactiva.
    """
    global _SSL_CTX
    if _SSL_CTX is None:
        try:
            import certifi
            _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            _SSL_CTX = ssl.create_default_context()
    return _SSL_CTX


def _get_desktop_path() -> str:
    """Ruta REAL del Escritorio, resolviendo la redireccion de OneDrive (KFM).

    En oficinas con Microsoft 365, OneDrive suele redirigir el Escritorio a
    `~/OneDrive/Desktop` (o `Escritorio`); el `~/Desktop` hardcodeado ya no
    existe, y el move de la actualizacion fallaba con FileNotFoundError DESPUES
    de haber verificado bien la descarga (el usuario veia "no se pudo
    descargar" con el hash correcto). `SHGetKnownFolderPath` devuelve la ruta
    real. Fuera de Windows (dev) o si algo falla, cae a `~/Desktop`.
    """
    try:
        import ctypes

        class _GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", ctypes.c_ulong),
                ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        # FOLDERID_Desktop = {B4BFCC3A-DB2C-424C-B029-7FE99A87C641}
        folderid_desktop = _GUID(
            0xB4BFCC3A, 0xDB2C, 0x424C,
            (ctypes.c_ubyte * 8)(0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41),
        )
        path_ptr = ctypes.c_wchar_p()
        res = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(folderid_desktop), 0, None, ctypes.byref(path_ptr)
        )
        if res == 0 and path_ptr.value:
            path = path_ptr.value
            ctypes.windll.ole32.CoTaskMemFree(path_ptr)
            if os.path.isdir(path):
                return path
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Desktop")


def _parse_version(tag: str) -> tuple:
    """'v3.0.0' -> (3, 0, 0); tolera sufijos tipo '-beta'/'-rc1'.

    Antes se hacia `int(x) for x in tag.lstrip("vV").split(".")`, que lanzaba
    ValueError con un tag no estrictamente numerico (p.ej. 'v2.6.0-beta') y
    mataba el chequeo de actualizaciones EN SILENCIO en la GUI (misma clase de
    fallo que el bug de SSL). Ahora se extrae la parte numerica inicial; si el
    tag no trae una version reconocible se devuelve (0,), que nunca se
    interpreta como mas nueva que la local (fail-safe: mejor no ofrecer update
    que tronar el chequeo).
    """
    match = re.match(r"v?(\d+(?:\.\d+)*)", tag.strip())
    if not match:
        return (0,)
    return tuple(int(x) for x in match.group(1).split("."))


def _signed_version_matches(trusted_comment: str, remote_tag: str) -> bool:
    """Compara la version dentro del trusted comment firmado contra el tag remoto.

    El trusted comment SI esta firmado (a diferencia del untrusted comment), asi
    que es seguro usarlo para atar la firma a una version concreta. Sin esto,
    quien tome la cuenta de GitHub puede publicar un release con un tag nuevo
    (p.ej. "v99.0.0") que sirva el .exe VIEJO con su .minisig legitimo: la
    firma pasa (es real) pero corresponde a otra version -> downgrade/
    congelamiento silencioso.

    Se espera el formato usado al firmar (`-t "SalvaGodinez vX.Y.Z"`), tolerando
    espacios extra y que la 'v' venga o no. Si el comentario no trae una version
    reconocible se rechaza (fail-closed): mejor no actualizar que aceptar una
    firma sin version verificable.
    """
    match = re.search(r"SalvaGodinez\s+v?(\d+(?:\.\d+)*)", trusted_comment or "", re.IGNORECASE)
    if not match:
        return False
    return _parse_version(match.group(1)) == _parse_version(remote_tag)


def _sanitizar_tag(tag: str) -> str:
    """Limpia un tag remoto para usarlo en un nombre de archivo local.

    El tag viene del Release remoto (controlado por quien tenga la cuenta de
    GitHub) y se usaba crudo en `SalvaGodinez_{tag}.exe`; un tag como
    "v1/../x" o con caracteres de control podria escaparse del Escritorio o
    confundir al filesystem. Solo se permiten letras, numeros, punto, guion y
    guion bajo; todo lo demas se reemplaza por '_'.
    """
    return re.sub(r"[^0-9A-Za-z._-]", "_", tag)


def _extract_sha256(body: str, filename: str) -> str | None:
    """Extrae hash SHA-256 del body del Release.

    Busca patrones como:
        abc123...  SalvaGodinez.exe        (formato sha256sum, el preferido)
        SHA-256: abc123...
        SHA-256:
        ```
        abc123...
        ```                                 (hash dentro de un bloque markdown)
    """
    if not body:
        return None
    # Primero el patron que ata el hash al filename del asset (mas
    # especifico): <hex>  <filename>. Se intenta antes del patron generico
    # para no agarrar el hash de otro asset cuando el body lista varios.
    # [\s`]+ tolera un backtick de cierre entre el hash y el nombre (formato
    # `<hex>` <archivo>), ademas de los espacios del formato sha256sum.
    match = re.search(rf"([0-9a-fA-F]{{64}})[\s`]+\S*{re.escape(filename)}", body)
    if match:
        return match.group(1).lower()
    # Fallback: una etiqueta "SHA-256" seguida del hash, TOLERANDO lo que haya
    # en medio (dos puntos, saltos de linea, y hasta un bloque de codigo ```).
    # Antes se exigia "SHA-256:\s*<hex>" en la misma linea, y un hash dentro de
    # un fence markdown quedaba fuera de alcance -> el updater rechazaba la
    # actualizacion por "sin firma" aunque el hash SI estuviera en las notas
    # (bug real cazado en la VM). Los lookarounds fijan el hash a EXACTAMENTE
    # 64 hex (no agarra un hash mas largo). DOTALL para que `.` cruce saltos.
    match = re.search(
        r"SHA-?256.*?(?<![0-9a-fA-F])([0-9a-fA-F]{64})(?![0-9a-fA-F])",
        body, re.DOTALL | re.IGNORECASE,
    )
    if match:
        return match.group(1).lower()
    return None


def fetch_latest_release() -> dict:
    """Consulta la API de GitHub Releases por el ultimo release.

    Returns:
        {"ok": True, "data": <json decodificado>} o
        {"ok": False, "error": str(e)}.
    """
    try:
        req = urllib.request.Request(
            GITHUB_API_URL,
            headers={"User-Agent": "SalvaGodinez-Updater"},
        )
        with urllib.request.urlopen(req, timeout=5, context=_get_ssl_context()) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {"ok": True, "data": data}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def check_update_available(current_version: str, release_data: dict) -> dict:
    """Compara la version local contra la del release remoto.

    Returns:
        dict con "disponible" (bool) y "remote_tag" (str, puede ser "").
    """
    remote_tag = release_data.get("tag_name", "")
    if not remote_tag:
        return {"disponible": False, "remote_tag": ""}

    local_tuple = _parse_version(current_version)
    remote_tuple = _parse_version(remote_tag)

    return {"disponible": remote_tuple > local_tuple, "remote_tag": remote_tag}


def get_exe_asset(release_data: dict) -> dict | None:
    """Devuelve el asset .exe del release, o None si no hay."""
    assets = release_data.get("assets", [])
    return next((a for a in assets if a["name"].endswith(".exe")), None)


def get_sig_asset(release_data: dict, exe_name: str) -> dict | None:
    """Devuelve el asset con la firma minisign del .exe, o None.

    Se busca `<nombre del exe>.minisig`, que es como lo nombra minisign por
    defecto. Se cae a cualquier .minisig del release por si el asset se subio
    con otro nombre.
    """
    assets = release_data.get("assets", [])
    exacto = f"{exe_name}.minisig"
    return (
        next((a for a in assets if a["name"] == exacto), None)
        or next((a for a in assets if a["name"].endswith(".minisig")), None)
    )


def _fetch_text(url: str, max_bytes: int = 8192) -> str | None:
    """Baja un archivo chico de texto (la firma). None si falla.

    Tope de tamano porque un .minisig legitimo son ~300 bytes: si el servidor
    manda 2 GB, algo esta mal y no hay razon para tragarselo.
    """
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SalvaGodinez-Updater"})
        with urllib.request.urlopen(req, timeout=15, context=_get_ssl_context()) as resp:
            return resp.read(max_bytes).decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001 - sin red, 404, timeout: todo es "no hay firma"
        return None


def download_update(
    url: str,
    filename: str,
    expected_sha256: str | None = None,
    progress_callback=None,
    sig_url: str | None = None,
    expected_version: str | None = None,
) -> dict:
    """Descarga un archivo a una ubicacion temporal, lo verifica y lo instala.

    El orden es deliberado por seguridad: se descarga primero a un archivo
    temporal (el Escritorio no se toca todavia), se verifica el SHA-256 y
    SOLO si la verificacion es exitosa se mueve el archivo temporal a su
    ubicacion final en el Escritorio. Si el Release no incluye un hash de
    referencia, la actualizacion se RECHAZA (no se instala nada que no se
    pueda verificar). Solo despues de confirmar que ese move fue exitoso se
    borran las versiones anteriores del Escritorio; asi, si el move falla,
    las versiones viejas siguen intactas.

    Args:
        url: URL de descarga del asset.
        filename: nombre con el que se guardara en el Escritorio.
        expected_sha256: hash de referencia extraido del Release, o None.
        progress_callback: opcional, callable(written, total) invocado tras
            cada chunk leido (total puede ser 0 si no se conoce).
        sig_url: URL del .minisig del asset, o None si el Release no trae uno.
        expected_version: tag remoto (p.ej. "v2.9.0") contra el que se compara
            el trusted comment firmado, para que la firma no pueda reusarse en
            un release con tag distinto (downgrade/congelamiento). Solo aplica
            cuando MINISIGN_PUBLIC_KEY esta activa; si se omite (None) la
            actualizacion se rechaza fail-closed igual que sin firma.

    Returns:
        dict con al menos "ok" (bool) y "reason" (str, codigo de motivo) y,
        segun el caso, "dest", "actual_hash", "expected_sha256",
        "removed_old" (lista de rutas eliminadas), "old_errors" (lista de
        (ruta, error) para versiones anteriores que no se pudieron borrar).
    """
    desktop = _get_desktop_path()
    dest = os.path.join(desktop, filename)

    # El temporal se crea EN EL MISMO directorio que el destino (el Escritorio),
    # no en %TEMP%, para que el paso final sea un rename ATOMICO en el mismo
    # volumen (os.replace) en vez de una copia cross-volume (shutil.move) que,
    # si se interrumpe a la mitad, dejaria un .exe truncado que "ya paso" la
    # verificacion. Con esto, un corte a media descarga solo deja un .tmp
    # inofensivo; el .exe final aparece completo o no aparece.
    try:
        os.makedirs(desktop, exist_ok=True)
    except OSError:
        pass
    tmp_fd, tmp_path = tempfile.mkstemp(prefix="salvagodinez_update_", suffix=".tmp", dir=desktop)
    os.close(tmp_fd)

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SalvaGodinez-Updater"})
        # `with` sobre la respuesta: los returns tempranos de abajo
        # (too_large_header / too_large_stream) salian sin cerrar el socket,
        # que quedaba colgado hasta que el GC lo recogiera.
        with urllib.request.urlopen(req, timeout=30, context=_get_ssl_context()) as resp:
            total = int(resp.headers.get("Content-Length", 0))

            if total > MAX_DOWNLOAD_SIZE:
                return {
                    "ok": False,
                    "reason": "too_large_header",
                    "max_size": MAX_DOWNLOAD_SIZE,
                }

            sha256 = hashlib.sha256()
            written = 0

            with open(tmp_path, "wb") as f:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > MAX_DOWNLOAD_SIZE:
                        return {
                            "ok": False,
                            "reason": "too_large_stream",
                            "max_size": MAX_DOWNLOAD_SIZE,
                        }
                    f.write(chunk)
                    sha256.update(chunk)
                    if progress_callback:
                        progress_callback(written, total)

        actual_hash = sha256.hexdigest()

        if expected_sha256:
            if actual_hash != expected_sha256:
                return {
                    "ok": False,
                    "reason": "hash_mismatch",
                    "expected_sha256": expected_sha256,
                    "actual_hash": actual_hash,
                }
        else:
            # Sin hash de referencia en el Release no hay forma de verificar que
            # el .exe es el que el autor publico. Se rechaza (fail-closed) en vez
            # de instalar "con precaucion": un Release sin hash no debe llegar al
            # Escritorio del usuario.
            return {"ok": False, "reason": "no_reference_hash"}

        # --- Firma minisign -------------------------------------------------
        # El SHA-256 vive en las notas del Release, o sea en el mismo GitHub que
        # sirve el .exe: quien controle la cuenta cambia los dos a la vez y el
        # hash no delata nada. La firma se hace con una llave privada que NUNCA
        # esta en GitHub, asi que comprometer la cuenta ya no alcanza.
        #
        # Solo aplica si hay llave publica compilada en el .exe (ver
        # MINISIGN_PUBLIC_KEY). Cuando aplica es fail-closed, igual que el hash.
        if MINISIGN_PUBLIC_KEY:
            if not sig_url:
                return {"ok": False, "reason": "no_signature"}
            sig_text = _fetch_text(sig_url)
            if not sig_text:
                return {"ok": False, "reason": "signature_download_failed"}
            from tools.minisign_verify import verify_file
            firma = verify_file(tmp_path, sig_text, MINISIGN_PUBLIC_KEY)
            if not firma["ok"]:
                return {
                    "ok": False,
                    "reason": "bad_signature",
                    "sig_error": firma.get("error", ""),
                    "sig_detail": firma.get("detail", ""),
                }

            # La firma es AUTENTICA pero podria ser la de OTRO release: sin
            # atarla a la versión esperada, quien tome la cuenta de GitHub
            # puede republicar el .exe viejo bajo un tag nuevo y su .minisig
            # legitimo pasa igual (downgrade/congelamiento). El trusted
            # comment SI esta firmado, asi que comparar contra el es seguro.
            trusted_comment = firma.get("trusted_comment", "")
            if not expected_version or not _signed_version_matches(trusted_comment, expected_version):
                return {
                    "ok": False,
                    "reason": "version_mismatch",
                    "signed_version": trusted_comment,
                    "expected_version": expected_version,
                }

        # Solo ahora, con la descarga ya verificada, es seguro tocar el Escritorio.
        # os.replace es un rename ATOMICO en el mismo volumen (el tmp vive en el
        # Escritorio): el .exe destino aparece completo de golpe, nunca a medias.
        # Solo si el move fue exitoso se borran versiones anteriores; si falla,
        # las versiones viejas siguen ahi.
        os.replace(tmp_path, dest)

        current_exe = os.path.normcase(os.path.abspath(sys.executable)) if getattr(sys, "frozen", False) else ""
        dest_abs = os.path.normcase(os.path.abspath(dest))
        removed_old = []
        old_errors = []
        for old in glob.glob(os.path.join(desktop, "SalvaGodinez*.exe")):
            # normcase: en Windows el filesystem es case-insensitive; sin esto,
            # un casing distinto podria intentar borrar el .exe en ejecucion.
            old_abs = os.path.normcase(os.path.abspath(old))
            if old_abs != current_exe and old_abs != dest_abs:
                try:
                    os.remove(old)
                    removed_old.append(old)
                except OSError as e:
                    old_errors.append((old, str(e)))

        return {
            "ok": True,
            "reason": "installed",
            "dest": dest,
            "actual_hash": actual_hash,
            "removed_old": removed_old,
            "old_errors": old_errors,
        }

    except Exception as e:
        return {"ok": False, "reason": "exception", "error": str(e)}
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


# --- Interfaz de consola ---


def check_for_updates(current_version: str) -> None:
    """Verifica si hay una version nueva en GitHub Releases.

    Envoltura a prueba de todo: esta funcion se llama al ARRANCAR la app
    (main.py), antes del try principal, asi que una excepcion aqui tumba la
    app entera antes de que el usuario vea el menu. Buscar actualizaciones es
    una comodidad, nunca una razon para que la herramienta no abra.
    """
    try:
        _check_for_updates(current_version)
    except Exception as e:
        console.print(f"[dim]No se pudo verificar actualizaciones: {escape(str(e))}[/dim]")


def _check_for_updates(current_version: str) -> None:
    """Implementacion de la verificacion. Ver check_for_updates()."""
    release = fetch_latest_release()
    if not release["ok"]:
        # Esto solo cubre la verificacion de si hay una version nueva
        # (llamada a la API de GitHub): sin internet, timeout, API error, etc.
        # No cubre la descarga en si, que reporta sus propios errores abajo.
        console.print(f"[dim]No se pudo verificar actualizaciones: {escape(str(release['error']))}[/dim]")
        return

    data = release["data"]
    status = check_update_available(current_version, data)
    if not status["disponible"]:
        return

    remote_tag = status["remote_tag"]

    console.print(
        Panel(
            f"[bold]Nueva versión disponible:[/bold] {escape(remote_tag)}\n"
            f"[dim]Tu versión actual: v{current_version}[/dim]",
            title="[bold yellow]Actualización disponible[/bold yellow]",
            border_style="yellow",
        )
    )

    if not Confirm.ask("[yellow]¿Deseas descargar la nueva versión?[/yellow]", default=False):
        return

    exe_asset = get_exe_asset(data)
    if not exe_asset:
        console.print("[red]No se encontró archivo .exe en el Release.[/red]")
        return

    # Extraer hash SHA-256 del body del Release (si el autor lo incluyo)
    release_body = data.get("body", "")
    expected_hash = _extract_sha256(release_body, exe_asset["name"])

    sig_asset = get_sig_asset(data, exe_asset["name"])
    sig_url = sig_asset["browser_download_url"] if sig_asset else None

    filename = f"SalvaGodinez_{_sanitizar_tag(remote_tag)}.exe"

    with Progress(
        "[progress.description]{task.description}",
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
    ) as progress:
        task = progress.add_task("Descargando...", total=None)

        def _on_progress(written: int, total: int) -> None:
            if progress.tasks[0].total is None and total:
                progress.update(task, total=total)
            progress.update(task, completed=written)

        result = download_update(
            exe_asset["browser_download_url"],
            filename,
            expected_hash,
            progress_callback=_on_progress,
            sig_url=sig_url,
            expected_version=remote_tag,
        )

    if result["ok"]:
        if MINISIGN_PUBLIC_KEY:
            console.print("[green]Firma digital y SHA-256 verificados correctamente.[/green]")
        else:
            console.print("[green]SHA-256 verificado correctamente.[/green]")
        console.print(f"[bold green]Guardado en:[/bold green] {escape(result['dest'])}")
        for old, err in result.get("old_errors", []):
            console.print(f"[yellow]No se pudo eliminar versión anterior {escape(old)}: {escape(str(err))}[/yellow]")
        return

    reason = result.get("reason")
    if reason == "too_large_header":
        console.print(
            f"[bold red]La descarga excede el tamaño máximo permitido "
            f"({result['max_size'] // (1024 * 1024)} MB segun Content-Length). "
            "Se aborta por seguridad. El Escritorio no fue modificado.[/bold red]"
        )
    elif reason == "too_large_stream":
        console.print(
            f"[bold red]La descarga superó el tamaño máximo permitido "
            f"({result['max_size'] // (1024 * 1024)} MB). "
            "Se aborta por seguridad. El Escritorio no fue modificado.[/bold red]"
        )
    elif reason == "hash_mismatch":
        console.print(
            f"[bold red]¡Verificación SHA-256 fallida![/bold red]\n"
            f"[red]Esperado: {result['expected_sha256']}[/red]\n"
            f"[red]Obtenido: {result['actual_hash']}[/red]\n"
            f"[red]La descarga se descartó por seguridad. El Escritorio no fue modificado.[/red]"
        )
    elif reason == "no_reference_hash":
        console.print(
            "[bold red]El Release no incluye un hash SHA-256 de referencia para "
            "verificar la descarga.[/bold red]\n"
            "[red]Por seguridad no se instala una actualización que no se puede "
            "verificar; el Escritorio no fue modificado.[/red]\n"
            "[dim]Descarga la versión nueva manualmente desde el Release oficial en "
            "GitHub si lo necesitas.[/dim]"
        )
    elif reason in ("no_signature", "signature_download_failed"):
        console.print(
            "[bold red]Esta actualización no trae la firma digital del autor.[/bold red]\n"
            "[red]Por seguridad no se instala; el Escritorio no fue modificado.[/red]\n"
            "[dim]Descarga la versión nueva manualmente desde el Release oficial en "
            "GitHub si lo necesitas.[/dim]"
        )
    elif reason == "bad_signature":
        console.print(
            "[bold red]La firma digital de la actualización NO es válida.[/bold red]\n"
            "[red]El archivo pudo haber sido alterado. No se instaló nada y el "
            "Escritorio no fue modificado.[/red]\n"
            f"[dim]Detalle: {escape(str(result.get('sig_error', '')))} "
            f"{escape(str(result.get('sig_detail', '')))}[/dim]"
        )
    elif reason == "version_mismatch":
        console.print(
            "[bold red]La firma digital es del autor, pero corresponde a otra "
            "versión.[/bold red]\n"
            "[red]Por seguridad no se instala (podría ser un intento de forzar una "
            "versión vieja). El Escritorio no fue modificado.[/red]\n"
            f"[dim]Versión firmada: {escape(str(result.get('signed_version', '')))} | "
            f"versión esperada: {escape(str(result.get('expected_version', '')))}[/dim]"
        )
    elif reason == "exception":
        console.print(f"[bold red]Error al descargar la actualización: {escape(str(result['error']))}[/bold red]")
