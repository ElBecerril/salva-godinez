"""Vigila que los textos visibles al usuario lleven tildes y enes.

Desde la 2.10.0 el proyecto escribe espanol CON acentos (antes era "sin
acentos" por la consola vieja; ya no hace falta). Este test recorre los
literales de texto de los .py y falla si encuentra una palabra de la lista
sin su tilde. Solo mira frases (literales con espacios): los ids sueltos como
"contrasena" o "tamano" son claves de diccionario y NO se acentuan.

La lista es solo de palabras SIN ambiguedad (nunca existen sin tilde): no
incluye mas/mas, el/el, si/si, esta/esta, solo, etc. Si agregas una palabra
valida que choque, ponla en EXCEPCIONES con su motivo.

    python3 tests/test_ortografia.py
"""

import os
import re
import sys
import tokenize

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETAS = ("gui", "tools", "searchers", "reporting")
ARCHIVOS = ("main.py", "utils.py", "config.py", "salvagodinez_gui.py")

SIN_TILDE = (
    "contrasena contrasenas configuracion informacion descripcion seleccion "
    "opcion opciones operacion ubicacion conexion conexiones tamano tamanos "
    "danado danada danados danadas diseno espanol aqui alli tambien despues "
    "todavia ademas ningun algun numero numeros minimo minima maximo maxima "
    "rapido rapida facil dificil metodo metodos pagina paginas imagenes sesion "
    "conversion compresion proteccion ejecucion direccion instalacion "
    "actualizacion verificacion eliminacion recuperacion autorrecuperacion "
    "calculo calculos telefono musica ultimo ultima unico unica exito valido "
    "valida invalido invalida vacio vacia sabado miercoles raiz cesantia "
    "medicos basico automatico electronico grafico tecnico politica energia "
    "categoria categorias version"
).split()

# palabra -> motivo por el que se permite sin tilde
EXCEPCIONES: dict[str, str] = {}

PATRON = re.compile(r"\b(?:%s)\b" % "|".join(sorted(set(SIN_TILDE), key=len, reverse=True)), re.I)


def archivos():
    for nombre in ARCHIVOS:
        yield os.path.join(RAIZ, nombre)
    for carpeta in CARPETAS:
        for base, _dirs, files in os.walk(os.path.join(RAIZ, carpeta)):
            for f in files:
                if f.endswith(".py"):
                    yield os.path.join(base, f)


def es_docstring(texto: str) -> bool:
    return texto.lstrip("rbfRBF").startswith(('"""', "'''"))


problemas = []
for ruta in archivos():
    if not os.path.isfile(ruta):
        continue
    with open(ruta, "rb") as fh:
        for tok in tokenize.tokenize(fh.readline):
            if tok.type != tokenize.STRING or es_docstring(tok.string):
                continue
            cuerpo = tok.string.strip("rbfRBF").strip("\"'")
            if " " not in cuerpo.strip():
                continue  # id suelto / clave: no es una frase
            for m in PATRON.finditer(cuerpo):
                if m.group(0).lower() in EXCEPCIONES:
                    continue
                problemas.append(
                    f"{os.path.relpath(ruta, RAIZ)}:{tok.start[0]}: '{m.group(0)}' en {cuerpo[:60]!r}"
                )

# La landing (HTML): se revisa el texto visible, sin etiquetas ni estilos.
ruta_html = os.path.join(RAIZ, "docs", "index.html")
if os.path.isfile(ruta_html):
    with open(ruta_html, encoding="utf-8") as fh:
        html = fh.read()
    html = re.sub(r"<(style|script)\b.*?</\1>", " ", html, flags=re.S | re.I)
    visible = re.sub(r"<[^>]+>", " ", html)
    for m in PATRON.finditer(visible):
        if m.group(0).lower() not in EXCEPCIONES:
            ctx = visible[max(0, m.start() - 25): m.end() + 25].replace("\n", " ")
            problemas.append(f"docs/index.html: '{m.group(0)}' en {ctx!r}")

for p in problemas:
    print("[FAIL]", p)
if not problemas:
    print("[OK ] textos con tildes y enes")
print()
print("RESULTADO: TODO VERDE" if not problemas else f"RESULTADO: {len(problemas)} FALLO(S)")
sys.exit(1 if problemas else 0)
