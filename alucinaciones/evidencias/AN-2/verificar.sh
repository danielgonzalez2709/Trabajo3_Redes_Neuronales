#!/bin/sh
# Reproduce el gradiente erróneo de la binomial negativa en k = 1e4 con el código CONGELADO del commit 128f1e6, en una copia temporal.
# Uso (desde la raíz, unos segundos):  sh alucinaciones/evidencias/AN-2/verificar.sh     Debe terminar en «-> DEFECTO».
RAIZ=$(git rev-parse --show-toplevel)
COPIA=$(mktemp -d)
trap 'git -C "$RAIZ" worktree remove --force "$COPIA/repo"; rmdir "$COPIA"' EXIT
git -C "$RAIZ" worktree add -q --detach "$COPIA/repo" 128f1e6 || exit 2
mkdir -p "$COPIA/repo/alucinaciones/evidencias/AN-2"
cp "$RAIZ/alucinaciones/evidencias/AN-2/verificar_umbral.py" "$COPIA/repo/alucinaciones/evidencias/AN-2/"
cd "$COPIA/repo" && "$RAIZ/.venv/bin/python" alucinaciones/evidencias/AN-2/verificar_umbral.py
