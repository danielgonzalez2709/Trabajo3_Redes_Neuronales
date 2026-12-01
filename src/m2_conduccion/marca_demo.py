"""Marca fija con la que la demo de M2 anuncia la ruta de su `resumen_demo.json` (JO-10).

Vive aparte de `demo.py` porque este importa torch y el notebook solo lee resultados: la demo imprime la línea con
`linea_resumen` y `notebook.py` la busca por el prefijo `MARCA_RESUMEN`.
"""

from __future__ import annotations

from pathlib import Path

MARCA_RESUMEN = "RESUMEN_DEMO="


def linea_resumen(ruta: str | Path) -> str:
    """Línea que imprime la demo: la marca seguida de la ruta (con `/`)."""
    return f"{MARCA_RESUMEN}{Path(ruta).as_posix()}"
