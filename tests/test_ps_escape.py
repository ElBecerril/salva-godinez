"""ps_escape: lo que PowerShell trata como comillas no debe salirse de la cadena.

SOLO WINDOWS (necesita powershell). Ejecuta de verdad cada nombre dentro de
Write-Output "..." (la unica forma en que el codigo usa ps_escape: cadenas de
comillas dobles) y exige que la salida sea EXACTAMENTE el nombre original, una
sola linea. Asi un parse error o un comando inyectado tambien cuentan como fallo
(antes el test pasaba en silencio si el script no llegaba a parsear).

ps_escape NO es valido dentro de comillas simples de PowerShell (ahi el backtick
es literal): por eso no se prueba esa envoltura y no debe usarse asi.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from utils import ps_escape

casos = [
    "a'; Write-Output INYECTADO; '.pdf",
    "$(Write-Output INYECTADO).xlsx",
    "a”; Write-Output INYECTADO; “.pdf",
    "a„; Write-Output INYECTADO; “.pdf",
    "a‟; Write-Output INYECTADO; “.pdf",
    "a’; Write-Output INYECTADO; ‘.pdf",
    "a‚; Write-Output INYECTADO; ‛.pdf",
    'a`"; Write-Output INYECTADO; "',
    "a”; Write-Output INYECTADO #",
    "a”; Write-Output INYECTADO; “",
    "normal con espacios y tildes áéí.pdf",
]
fallos = 0
for nombre in casos:
    cmd = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
           'Write-Output "{}"'.format(ps_escape(nombre)))
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, timeout=30)
    lineas = [l.rstrip("\r") for l in r.stdout.decode("utf-8", "replace").split("\n") if l.strip()]
    ok = lineas == [nombre]
    print(("[OK ] " if ok else "[FAIL] ") + ascii(nombre))
    if not ok:
        print("        salida:", ascii(lineas), "stderr:", ascii(r.stderr.decode("utf-8", "replace")[:120]))
    fallos += not ok
print("RESULTADO:", "TODO VERDE" if not fallos else f"{fallos} FALLO(S)")
sys.exit(1 if fallos else 0)
