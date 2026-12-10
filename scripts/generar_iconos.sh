#!/bin/sh
# Genera los PNG de gui/assets/ a partir de gui/assets/svg/.
# Se corre a mano en desarrollo (Linux) cuando cambia un icono; los PNG se
# commitean porque el runner de Windows no tiene rsvg-convert.
# Requiere: rsvg-convert (paquete librsvg).
#
# Cada icono de linea sale en dos colores y dos tamanos (1x y @2x para
# pantallas de Windows al 125-150%, ver gui/iconos.py): Tk no recolorea ni escala imagenes.
set -eu
cd "$(dirname "$0")/../gui/assets"

SIDEBAR="#9fd3de"   # theme.FG_SIDEBAR_TITULO
SIDEBAR_TXT="#c9dde1"  # theme.FG_SIDEBAR
ACENTO="#0b6577"  # theme.ACCENT

render() {  # render <svg> <color> <px> <salida>
    sed "s/COLOR/$2/g" "svg/$1.svg" | rsvg-convert -w "$3" -h "$3" -o "$4"
}

for nombre in archivos impresoras red limpieza calculadoras pdf imagenes; do
    render "$nombre" "$SIDEBAR" 16 "sb_$nombre.png"
    render "$nombre" "$SIDEBAR" 32 "sb_$nombre@2x.png"
    render "$nombre" "$ACENTO" 24 "cat_$nombre.png"
    render "$nombre" "$ACENTO" 48 "cat_$nombre@2x.png"
done
render inicio "$SIDEBAR_TXT" 16 sb_inicio.png
render inicio "$SIDEBAR_TXT" 32 sb_inicio@2x.png

rsvg-convert -w 40 -h 40 svg/logo.svg -o logo.png
rsvg-convert -w 80 -h 80 svg/logo.svg -o logo@2x.png
rsvg-convert -w 88 -h 88 svg/taza_grande.svg -o taza_grande.png
rsvg-convert -w 176 -h 176 svg/taza_grande.svg -o taza_grande@2x.png

echo "Iconos generados en $(pwd)"
