"""ps_escape: caracteres que PowerShell trata como comillas no deben salirse de la cadena."""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from utils import ps_escape

fallos = 0
casos = ["a'; Write-Output INYECTADO; '.pdf", "$(Write-Output INYECTADO).xlsx",
         "a”; Write-Output INYECTADO; “.pdf", "a„; Write-Output INYECTADO; “.pdf",
         "a’; Write-Output INYECTADO; ‘.pdf", 'a`"; Write-Output INYECTADO; "']
for nombre in casos:
    for envoltura in ('Write-Output "{}"', "Write-Output '{}'"):
        if envoltura.startswith("Write-Output '") and "'" in nombre.replace("’", "").replace("‘", ""):
            continue  # la comilla simple ASCII en cadena simple no usa ps_escape en el codigo real
        cmd = envoltura.format(ps_escape(nombre))
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, timeout=30)
        lineas = [l.strip() for l in r.stdout.decode("utf-8", "replace").splitlines()]
        ok = "INYECTADO" not in lineas
        print(("[OK ] " if ok else "[FAIL] ") + ascii(nombre) + " en " + envoltura[:14])
        fallos += not ok
print("RESULTADO:", "TODO VERDE" if not fallos else f"{fallos} FALLO(S)")
sys.exit(1 if fallos else 0)
