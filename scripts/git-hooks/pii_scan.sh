#!/bin/bash
# Escanea lineas AGREGADAS de un diff (por stdin) buscando PII y secretos.
# Repo PUBLICO: aqui solo van patrones GENERICOS. Los datos personales concretos
# (correos, cuentas, rutas) viven en .git/pii-patterns.txt (local, no se sube).
# Uso:  git diff --cached -U0 -- . ':!scripts' | scripts/git-hooks/pii_scan.sh
# Sale 1 si encuentra algo (e imprime las lineas), 0 si esta limpio.
set -u

PATRONES=(
  'C:\\{1,2}Users\\{1,2}[A-Za-z0-9._-]+'
  '/home/[a-z][a-z0-9_-]*/'
  '[A-Za-z0-9._%+-]+@(gmail|hotmail|outlook|yahoo|live|icloud)\.[A-Za-z.]+'
  'gh[pousr]_[A-Za-z0-9]{30,}'
  'github_pat_[A-Za-z0-9_]{20,}'
  'AKIA[0-9A-Z]{16}'
  'AIza[0-9A-Za-z_-]{35}'
  '-----BEGIN [A-Z ]*PRIVATE KEY-----'
  '[0-9]{8,10}:AA[A-Za-z0-9_-]{30,}'
)
# Coincidencias que NO son PII (placeholders y rutas de ejemplo).
PERMITIDO='Users\\{1,2}(Public|Default|All Users|usuario|User|nombre|tu_usuario|<)|/home/(user|usuario|ejemplo|runner)/|%USERPROFILE%|%[A-Z]+%|@example\.|noreply@'

GITDIR=$(git rev-parse --git-dir 2>/dev/null || echo .git)
if [ -f "$GITDIR/pii-patterns.txt" ]; then
  while IFS= read -r p; do
    [ -n "$p" ] && [[ "$p" != \#* ]] && PATRONES+=("$p")
  done < "$GITDIR/pii-patterns.txt"
fi

agregadas=$(grep -E '^\+' | grep -vE '^\+\+\+ ' || true)
[ -z "$agregadas" ] && exit 0

encontrado=0
for pat in "${PATRONES[@]}"; do
  hits=$(printf '%s\n' "$agregadas" | grep -iE -- "$pat" | grep -ivE -- "$PERMITIDO" || true)
  if [ -n "$hits" ]; then
    echo "BLOQUEADO: posible PII/secreto (patron: ${pat:0:40}...)" >&2
    printf '%s\n' "$hits" | head -5 | cut -c1-140 | sed 's/^/    /' >&2
    encontrado=1
  fi
done
exit $encontrado
