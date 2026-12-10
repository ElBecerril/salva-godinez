#!/bin/bash
# Verificacion DESPUES del build del CI.   Uso: scripts/release_verify.sh vX.Y.Z
# Baja el .exe y su .minisig del release publicado y comprueba:
#   - existe el asset y la firma (sin .minisig el auto-update de esa version queda roto);
#   - el SHA-256 esta en las notas y coincide con el .exe;
#   - la firma minisign valida con la publica del proyecto;
#   - el 'trusted comment' es EXACTAMENTE "SalvaGodinez vX.Y.Z" (typo = fail-closed para usuarios).
# Requiere: gh (o curl), minisign, sha256sum. No modifica nada del release.
set -u
TAG="${1:-}"; [[ "$TAG" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Uso: $0 vX.Y.Z"; exit 2; }
REPO="ElBecerril/salva-godinez"
PUB="RWQwK6GtS+MRF6SeD1s+jwKuGr9dv6nXhN3uhmzyM21fxZPtCFmjD7K4"   # llave publica (README)
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
fallos=0; ok(){ echo "  [OK ] $1"; }; mal(){ echo "  [FAIL] $1"; fallos=$((fallos+1)); }
bajar(){ curl -fsSL -o "$D/$1" "https://github.com/$REPO/releases/download/$TAG/$1"; }

bajar SalvaGodinez.exe && ok "asset SalvaGodinez.exe" || mal "no hay SalvaGodinez.exe en $TAG"
bajar SalvaGodinez.exe.minisig && ok "firma .minisig subida" || mal "FALTA el .minisig: los usuarios NO se podran actualizar a $TAG"
NOTAS=$(curl -fsSL "https://api.github.com/repos/$REPO/releases/tags/$TAG" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("body",""))' 2>/dev/null)
if [ -f "$D/SalvaGodinez.exe" ]; then
  H=$(sha256sum "$D/SalvaGodinez.exe" | cut -d' ' -f1)
  echo "$NOTAS" | grep -qi "$H" && ok "SHA-256 en las notas coincide ($H)" || mal "el SHA-256 del .exe ($H) NO aparece en las notas del release"
fi
if [ -f "$D/SalvaGodinez.exe.minisig" ] && command -v minisign >/dev/null; then
  minisign -V -P "$PUB" -m "$D/SalvaGodinez.exe" -x "$D/SalvaGodinez.exe.minisig" >/dev/null 2>&1 && ok "firma minisign valida" || mal "la firma NO valida"
  TC=$(grep -m1 '^trusted comment:' "$D/SalvaGodinez.exe.minisig" | sed 's/^trusted comment: //')
  [ "$TC" = "SalvaGodinez $TAG" ] && ok "trusted comment exacto: '$TC'" || mal "trusted comment '$TC' != 'SalvaGodinez $TAG'"
else
  mal "no pude verificar la firma (falta minisign o el .minisig)"
fi
echo; [ $fallos -eq 0 ] && { echo "Release $TAG verificado."; exit 0; } || { echo "$fallos problema(s) en $TAG: corregir antes de anunciar."; exit 1; }
