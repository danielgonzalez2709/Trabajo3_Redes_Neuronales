"""Apoyo del notebook `05_m3` (núcleo §5.10, JJ-10): compara la demo con la corrida de referencia guardada.

El notebook no tiene lógica propia; la comparación vive aquí y solo LEE dos `summary.json` (el de la demo, que escribe
`run.py m3 --config configs/m3/demo.yaml` en `salida.carpeta`, y el de la corrida final versionada, `results/data/m3/`). No
importa torch ni entrena nada. Si falta un archivo o una métrica, lo dice y devuelve lo que pueda, sin lanzar.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

RESUMEN = "summary.json"
REFERENCIA = Path("results/data/m3") / RESUMEN        # corrida final versionada (30 semillas, configuración final)
METRICAS = ("ndcg@5", "recall@10")
COLUMNAS = ["modelo", "metrica", "demo", "referencia", "demo_media", "demo_desviacion", "referencia_media", "referencia_desviacion"]
SIN_METRICA = "no existe"


def _leer(ruta: Path) -> dict | None:
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.is_file() else None


def _coma(x: float, dec: int = 4) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def _celda(metrica: dict | None) -> tuple[str, float, float]:
    """Texto «media ± desviación» y los dos números (NaN si la métrica no existe)."""
    if not metrica:
        return SIN_METRICA, math.nan, math.nan
    media, desv = float(metrica["media"]), float(metrica["desviacion"])
    return f"{_coma(media)} ± {_coma(desv)}", media, desv


def _presupuesto(resumen: dict, nombre: str) -> str:
    """«la demo usa 3 semillas y 4 ensayos de búsqueda de la MF» (los números salen del propio summary.json)."""
    n_semillas = resumen.get("semillas", {}).get("n", "?")
    ensayos = resumen.get("modelos", {}).get("mf_als", {}).get("n_configuraciones_busqueda", "?")
    return f"{nombre} {n_semillas} semillas y {ensayos} ensayos de búsqueda de la MF"


def comparar_con_referencia(carpeta_demo: str | Path, ruta_referencia: str | Path = REFERENCIA,
                            metricas: tuple[str, ...] = METRICAS) -> pd.DataFrame:
    """Tabla por modelo y métrica: media ± desviación entre semillas de la demo frente a la corrida de referencia.

    ``carpeta_demo`` es la ``salida.carpeta`` de la config resuelta (hoy ``results/data/m3_demo``). Devuelve un DataFrame con
    las columnas de ``COLUMNAS`` (vacío si falta algún ``summary.json``); lo imprime junto con una nota del presupuesto de cada
    corrida. Una métrica que no existe (p. ej. ``recall@10`` si se corrió con ``evaluacion.k=[1, 3]``) se marca «no existe» y se
    avisa, sin fallar.
    """
    ruta_demo = Path(carpeta_demo) / RESUMEN
    demo, ref = _leer(ruta_demo), _leer(Path(ruta_referencia))
    for rotulo, resumen, ruta in (("demo", demo, ruta_demo), ("referencia", ref, Path(ruta_referencia))):
        if resumen is None:
            print(f"No se encontró el resumen de la {rotulo} ({ruta.as_posix()}): "
                  + ("corre antes la celda que ejecuta la demo (¿falló?)." if rotulo == "demo" else "restaura results/data/m3/."))
    if demo is None or ref is None:
        return pd.DataFrame(columns=COLUMNAS)

    filas = []
    for modelo in demo["modelos"]:
        for metrica in metricas:
            t_demo, m_demo, s_demo = _celda(demo["modelos"][modelo]["metricas"].get(metrica))
            t_ref, m_ref, s_ref = _celda(ref["modelos"].get(modelo, {}).get("metricas", {}).get(metrica))
            filas.append({"modelo": modelo, "metrica": metrica, "demo": t_demo, "referencia": t_ref, "demo_media": m_demo,
                          "demo_desviacion": s_demo, "referencia_media": m_ref, "referencia_desviacion": s_ref})
    tabla = pd.DataFrame(filas, columns=COLUMNAS)

    faltan = sorted({(f["metrica"], "demo" if math.isnan(f["demo_media"]) else "referencia") for f in filas
                     if math.isnan(f["demo_media"]) or math.isnan(f["referencia_media"])})
    for metrica, donde in faltan:
        print(f"Aviso: la métrica «{metrica}» no existe en la {donde} (K de la demo: {demo.get('k')}; K de la referencia: {ref.get('k')}).")
    print("Demo frente a la corrida de referencia (media ± desviación entre semillas; prueba):")
    print(tabla[["modelo", "metrica", "demo", "referencia"]].to_string(index=False))
    print(f"Ojo: no son comparables al detalle; {_presupuesto(demo, 'la demo usa')}; {_presupuesto(ref, 'la referencia usa')}. "
          "Con tan pocas semillas la desviación de la demo es poco fiable.")
    return tabla
