"""Auditor AN-5: mesa de juguete (sintéticos, configs diminutas, carpeta temporal) con las ayudas de tests/test_experimento_m1.py."""
import os, sys, tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
os.chdir(RAIZ)
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]
sys.dont_write_bytecode = True
import pandas as pd  # noqa: E402
import test_experimento_m1 as t  # noqa: E402
from datetime import date  # noqa: E402
from src.comun.config import apply_overrides, load_config  # noqa: E402, F401
from src.comun.results import load_json, save_json  # noqa: E402, F401
from src.m1_demanda import evaluacion as ev, experimento as ex, hpo as hp, redes as rd  # noqa: E402, F401

P = t.PARTICION


def serie_y_calendario():
    s = pd.read_parquet(RAIZ / "data" / "sintetico" / "m1" / "demanda_diaria.parquet")
    s = s[(s["fecha"] >= date(2021, 1, 1)) & (s["fecha"] <= date(2023, 12, 31))].reset_index(drop=True)
    return s, t.calendario_juguete()


def montar():
    """Carpeta con serie, calendario, base.yaml, red_*.yaml, hpo_ensayos.json y referencias de juguete (como el fixture `mesa`)."""
    raiz = Path(tempfile.mkdtemp(prefix="an5aud_"))
    s, c = serie_y_calendario()
    s.to_parquet(raiz / "serie.parquet", index=False)
    c.to_parquet(raiz / "calendario.parquet", index=False)
    base = t.escribir_yaml(raiz / "base.yaml", {"hereda": str(t.BASE_REAL), "entrenamiento": t.ENTRENAMIENTO})
    familias = {}
    for f, m in (("mlp", 1.10), ("secuencial", 1.05)):
        ruta = t.escribir_yaml(raiz / f"red_{f}.yaml", {"hereda": str(base), **t.anidar(t.params_de(f))})
        familias[f] = t.familia_de_juguete(load_config(ruta), t.params_de(f), s, c, m)
    pres = {f: {"n_configuraciones": 25, "n_entrenamientos": 40, "tiempo_total_s": 10.0} for f in familias}
    save_json(raiz / "hpo" / "hpo_ensayos.json", {"evidencia": t.evidencia_hpo(raiz), "presupuesto": pres, "familias": familias,
                                                  "nota": ""})
    t.referencias(raiz, s, c)
    ex.CONFIG_BASE = raiz / "base.yaml"
    return raiz, s, c
