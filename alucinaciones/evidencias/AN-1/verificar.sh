#!/bin/sh
# Reproduce la evidencia del candidato AN-1 con el código CONGELADO del commit e448da8 (pruebas, evaluacion.py y datos), en una copia
# temporal que se borra al final. Así no depende de los cambios posteriores del arnés.
# Uso (desde la raíz del repositorio, ~2–5 min):  sh alucinaciones/evidencias/AN-1/verificar.sh
set -e
RAIZ=$(git rev-parse --show-toplevel)
COPIA=$(mktemp -d)
trap 'git -C "$RAIZ" worktree remove --force "$COPIA/repo"; rmdir "$COPIA"' EXIT
git -C "$RAIZ" worktree add -q --detach "$COPIA/repo" e448da8
cd "$COPIA/repo"
PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 "$RAIZ/.venv/bin/python" "$RAIZ/alucinaciones/evidencias/AN-1/ataque_2_tramposos.py"
