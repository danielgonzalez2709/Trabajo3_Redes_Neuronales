"""Verifica que pasar detalle de una sección del blog a su anexo no pierda nada (DA-9, recomendación del profesor).

Compara la versión de `main` de la sección con la nueva sección + su anexo:
  * cada bloque `::: figura|tabla <id>` aparece exactamente una vez y su contenido no cambia;
  * cada bloque se cita (`[[fig:id]]` / `[[tab:id]]`) en algún lugar del blog;
  * las citas `[@clave]`, los comentarios `<!-- -->` y las fórmulas `$$…$$` se conservan;
  * los encabezados `##`/`###`/`####` del cuerpo siguen en el mismo orden (el anexo puede repetirlos con `####`);
  * ninguna cifra nueva: todo número con decimales del texto nuevo ya estaba en el original.
Uso: python scripts/verificar_anexos.py blog/secciones/07-m3-recomendacion.md blog/secciones/anexos/G-m3.md
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding="utf-8")
BLOQUE = re.compile(r"^::: (figura|tabla) ([a-z0-9-]+)[ \t]*\n(.*?)\n:::[ \t]*$", re.M | re.S)
CITA = re.compile(r"\[@[^\]\n]+\]|(?<![\w\[@/.])@[a-z]+\d{4}[a-z]?")
COMENTARIO = re.compile(r"<!--.*?-->", re.S)
FORMULA = re.compile(r"\$\$.*?\$\$", re.S)
ENCABEZADO = re.compile(r"^(#{2,4}) (.+?)\s*$", re.M)
NUMERO = re.compile(r"\d+[,.]\d+")


def original(ruta: str) -> str:
    return subprocess.run(["git", "show", f"origin/main:{ruta}"], capture_output=True, text=True, encoding="utf-8",
                          cwd=RAIZ, check=True).stdout


def main(seccion: str, anexo: str) -> int:
    antes = original(seccion)
    cuerpo = (RAIZ / seccion).read_text(encoding="utf-8")
    extra = (RAIZ / anexo).read_text(encoding="utf-8")
    despues = cuerpo + "\n" + extra
    errores: list[str] = []

    vivo_antes, vivo_despues = COMENTARIO.sub("", antes), COMENTARIO.sub("", despues)  # bloques comentados no cuentan
    b_antes = {m.group(1, 2): m.group(0) for m in BLOQUE.finditer(vivo_antes)}       # clave (tipo, id): una figura y
    ids_despues = Counter(m.group(1, 2) for m in BLOQUE.finditer(vivo_despues))    # una tabla pueden compartir id
    b_despues = {m.group(1, 2): m.group(0) for m in BLOQUE.finditer(vivo_despues)}
    for i in b_antes:
        if ids_despues[i] != 1:
            errores.append(f"bloque {i}: aparece {ids_despues[i]} veces (debe ser 1)")
        elif b_despues[i].strip() != b_antes[i].strip():
            errores.append(f"bloque {i}: su contenido cambió")
    for i in ids_despues:
        if i not in b_antes:
            errores.append(f"bloque {i}: es nuevo")

    blog = "\n".join(p.read_text(encoding="utf-8") for p in (RAIZ / "blog" / "secciones").rglob("*.md"))
    for tipo, i, _ in BLOQUE.findall(vivo_despues):
        if f"[[{'fig' if tipo == 'figura' else 'tab'}:{i}]]" not in COMENTARIO.sub("", blog):
            errores.append(f"bloque {i}: ya no se cita en el texto")

    for nombre, patron in (("cita", CITA), ("comentario", COMENTARIO), ("fórmula", FORMULA)):
        faltan = Counter(patron.findall(COMENTARIO.sub("", antes) if nombre == "cita" else antes))
        faltan.subtract(Counter(patron.findall(COMENTARIO.sub("", despues) if nombre == "cita" else despues)))
        for x, n in faltan.items():
            if n > 0:
                errores.append(f"{nombre} perdida ({n}): {x[:90]!r}")

    enc_antes = [(n, t) for n, t in ENCABEZADO.findall(antes)]
    enc_cuerpo = [(n, t) for n, t in ENCABEZADO.findall(cuerpo)]
    if [e for e in enc_cuerpo if e in enc_antes] != [e for e in enc_antes if e in enc_cuerpo] or \
            any(e not in enc_cuerpo for e in enc_antes):
        faltan = [t for e in enc_antes if e not in enc_cuerpo for t in [e[1]]]
        errores.append(f"encabezados del cuerpo cambiaron (faltan o cambian de orden): {faltan[:5]}")

    texto_antes = COMENTARIO.sub("", antes)
    nuevos = sorted({x for x in NUMERO.findall(COMENTARIO.sub("", despues)) if x not in texto_antes})
    if nuevos:
        errores.append(f"cifras que no estaban en el original: {nuevos[:15]}")

    print(f"{seccion}: {len(antes.splitlines())} → cuerpo {len(cuerpo.splitlines())} + anexo {len(extra.splitlines())} líneas; "
          f"{len(b_antes)} bloques")
    for e in errores:
        print("ERROR:", e)
    print("OK" if not errores else f"{len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
