"""Scripts de PowerShell para Office y lectura de sus errores.

Casos sacados de Office 2019 en Windows 11 en espanol:

    python3 tests/test_office_scripts.py
"""

import os
import sys

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _RAIZ)

from tools import office_to_pdf as O  # noqa: E402

fallos = 0


def check(nombre, cond, extra=""):
    global fallos
    fallos += not cond
    marca = "OK " if cond else "FAIL"
    detalle = f" -> {extra}" if not cond and extra else ""
    print(f"[{marca}] {nombre}{detalle}")


word = O._build_ps_script("word", "a.docx", "a.pdf")
check("Word: Quit sin argumentos (Quit(0) truena en PowerShell 5.1)",
      "$app.Quit()" in word and "$app.Quit(0)" not in word)
ppt = O._build_ps_script("powerpoint", "a.pptx", "a.pdf")
check("PowerPoint: abre con clave falsa para no colgarse",
      f'Open("a.pptx::{O._BOGUS_PASSWORD}::"' in ppt)
mensaje = "Presentations.Open : Escri&bir de nuevo la contrase\u00f1a necesaria para abrir los archivos:"
check("error de contrasena en espanol", O._classify_error(mensaje, "powerpoint") == "password")
check("error de contrasena en ingles",
      O._classify_error("The password is incorrect.", "word") == "password")

sys.exit(1 if fallos else 0)
