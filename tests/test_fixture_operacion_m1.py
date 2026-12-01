"""DA-6: el fixture con el que la app prueba la paridad de `dimensionar` real (app/tests/dimensionar_real.test.ts) es lo que
exportaría hoy el exportador de M1 (CA-8). Si cambian `operacion.py`, la configuración o la calibración, esta prueba falla y
el fixture se regenera con:

    python -m src.m1_demanda.exportar --forzar --app app/tests/fixtures/real/m1
"""

from __future__ import annotations

import json
from pathlib import Path

from src.comun.config import load_config
from src.m1_demanda import exportar

RAIZ = Path(__file__).resolve().parents[1]
FIXTURE = RAIZ / "app" / "tests" / "fixtures" / "real" / "m1" / "operacion.json"


def test_el_fixture_real_de_operacion_es_el_que_exporta_m1_hoy():
    actual = json.loads(FIXTURE.read_text(encoding="utf-8"))
    esperado = json.loads(json.dumps(exportar.construir(load_config(exportar.CONFIG)), ensure_ascii=False))
    assert actual == esperado, "regenera el fixture: python -m src.m1_demanda.exportar --forzar --app app/tests/fixtures/real/m1"


def test_el_fixture_real_declara_la_funcion_real_y_el_regreso():
    actual = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert actual["juguete"] is False and actual["funcion"] == "dimensionar"
    assert all("regreso.demanda" in c["entrada"]["parametros"] for c in actual["casos_paridad"])
