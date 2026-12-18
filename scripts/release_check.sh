#!/bin/bash
# Chequeo ANTES de crear/pushear el tag de una release.   Uso: scripts/release_check.sh vX.Y.Z
# Falla (exit 1) ante cualquier cosa que historicamente salio mal. No publica nada.
# Variables: PYTHON=ruta al python con las deps (por defecto python3).
set -u
TAG="${1:-}"; PY="${PYTHON:-python3}"
[[ "$TAG" =~ ^v([0-9]+\.[0-9]+\.[0-9]+)$ ]] || { echo "Uso: $0 vX.Y.Z"; exit 2; }
VER="${BASH_REMATCH[1]}"
cd "$(git rev-parse --show-toplevel)" || exit 2
fallos=0; ok(){ echo "  [OK ] $1"; }; mal(){ echo "  [FAIL] $1"; fallos=$((fallos+1)); }; aviso(){ echo "  [AVISO] $1"; }

echo "== 1. Version en los 3 sitios == $VER"
v_main=$(sed -nE 's/^__version__ = "([^"]+)".*/\1/p' main.py)
v_readme=$(sed -nE 's/.*by El_Becerril\*\* \| v([0-9.]+).*/\1/p' README.md | head -1)
v_chlog=$(sed -nE 's/^## \[([0-9]+\.[0-9]+\.[0-9]+)\].*/\1/p' CHANGELOG.md | head -1)
[ "$v_main" = "$VER" ] && ok "main.py __version__ = $v_main" || mal "main.py dice '$v_main'"
[ "$v_readme" = "$VER" ] && ok "README dice v$v_readme" || mal "README dice 'v$v_readme'"
[ "$v_chlog" = "$VER" ] && ok "CHANGELOG abre con [$v_chlog]" || mal "CHANGELOG abre con '[$v_chlog]'"
head -12 CHANGELOG.md | grep -q "sin publicar" && mal "CHANGELOG todavia dice 'sin publicar': pon la fecha ($(date +%F))" || ok "CHANGELOG con fecha"

echo "== 2. Estado de git"
[ -z "$(git status --porcelain)" ] && ok "arbol limpio" || mal "hay cambios sin commitear"
if git rev-parse -q --verify "refs/tags/$TAG" >/dev/null; then
  if [ "${RELEASE_CHECK_PREPUSH:-}" = "1" ]; then
    # Desde el hook pre-push el tag local YA existe (es lo que se va a empujar):
    # lo que importa es que apunte al HEAD que se esta chequeando.
    [ "$(git rev-list -n1 "refs/tags/$TAG")" = "$(git rev-parse HEAD)" ] && ok "tag $TAG local apunta a HEAD" || mal "el tag $TAG local NO apunta a HEAD (se chequearia un arbol distinto al que sale)"
  else
    mal "el tag $TAG ya existe local"
  fi
else ok "tag $TAG libre (local)"; fi
git fetch -q origin 2>/dev/null
[ -z "$(git ls-remote --tags origin "refs/tags/$TAG" 2>/dev/null)" ] && ok "tag $TAG libre (remoto)" || mal "el tag $TAG YA existe en el remoto (nunca se sobrescribe un release)"
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/master 2>/dev/null)" ] && ok "HEAD == origin/master" || aviso "HEAD no es origin/master: el tag deberia ir sobre master ya fusionado"
[ "$(git config core.hooksPath)" = "scripts/git-hooks" ] && ok "hooks activos" || mal "hooks inactivos: git config core.hooksPath scripts/git-hooks"

ULT=$(git describe --tags --abbrev=0 --match 'v*' 2>/dev/null || true)
echo "== 3. Commits desde ${ULT:-el inicio}"
RANGO="${ULT:+$ULT..}HEAD"
# Excepcion unica: el merge del PR #13 se hizo con el boton de GitHub y firmo con
# el nombre del perfil. Fusionar desde la terminal para que no vuelva a pasar.
malos=$(git log --format='%H %an <%ae>' "$RANGO" | grep -v ' ElBecerril <colobrilabs@proton.me>$' \
  | grep -vx '606c8f1c59c66efbe4c91d7628e27fc6dce5ed6f EL Becerril <colobrilabs@proton.me>' \
  | grep -vx 'c836c91ce4f13a0025ca90422125cbada55a0487 EL Becerril <colobrilabs@proton.me>' || true)
[ -z "$malos" ] && ok "todos los autores son ElBecerril" || { mal "commits con otro autor:"; echo "$malos" | head -5 | sed 's/^/        /'; }
git log --format=%B "$RANGO" | grep -qiE '^Claude-Session:|claude\.ai/code/session' && mal "algun commit trae Claude-Session" || ok "sin enlaces de sesion"
if git diff "$RANGO" -U0 -- . ':!scripts' | scripts/git-hooks/pii_scan.sh; then ok "sin PII en el diff"; else mal "PII/secretos en el diff (ver arriba)"; fi

echo "== 4. Tests (en $(uname -s))"
casos=(tests/test_*.py)
for t in "${casos[@]}"; do
  case "$t" in *test_file_unlocker*|*test_net_drive*|*test_ps_escape*|*test_wifi_passwords*)
    case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) ;; *) aviso "$(basename $t): solo corre en Windows (CORRERLO ALLA)"; continue;; esac;; esac
  salida=$(timeout 300 "$PY" "$t" 2>&1); rc=$?
  if echo "$salida" | grep -qE '^\[FAIL\]|^RESULTADO: [0-9]+ FALLO' || [ $rc -ne 0 ]; then
    mal "$(basename $t)"; echo "$salida" | grep -E '^\[FAIL\]|Error' | head -3 | sed 's/^/        /'
  else ok "$(basename $t)"; fi
done

echo
if [ $fallos -eq 0 ]; then echo "TODO LISTO para taggear $TAG (recuerda: probar en Windows, y tras el build correr scripts/release_verify.sh $TAG)"; exit 0
else echo "$fallos problema(s): NO taggear todavia."; exit 1; fi
