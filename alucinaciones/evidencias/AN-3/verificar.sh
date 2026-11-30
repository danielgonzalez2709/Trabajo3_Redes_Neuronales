#!/bin/sh
# Reproduce la afirmación falsa «bit a bit en CPU» con el código CONGELADO del commit 74571fc, en una copia temporal.
# Uso (desde la raíz, ~1 min):  sh alucinaciones/evidencias/AN-3/verificar.sh     Debe terminar en «-> DEFECTO».
RAIZ=$(git rev-parse --show-toplevel)
COPIA=$(mktemp -d)
trap 'git -C "$RAIZ" worktree remove --force "$COPIA/repo"; rmdir "$COPIA"' EXIT
git -C "$RAIZ" worktree add -q --detach "$COPIA/repo" 74571fc || exit 2
cp "$RAIZ/alucinaciones/evidencias/AN-3/verificar_hilos.py" "$COPIA/repo/"
cd "$COPIA/repo" && "$RAIZ/.venv/bin/python" -W ignore verificar_hilos.py
