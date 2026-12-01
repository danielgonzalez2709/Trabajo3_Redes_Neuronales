"""M1 — exportación de la operación a la app (CA-8; núcleo §4.1 y §5.4). ``run.py export`` llama a ``main(None)``.

Escribe ``app/public/model/m1/operacion.json`` (esquema ejecutable: ``app/lib/contratos.ts``, ``validarOperacion``):

* ``parametros``: los mismos valores que usa ``dimensionar`` (YAML ``configs/m1/operacion.yaml`` + lo calibrado con TRAIN al
  ejecutar: ``fraccion_demanda_en_origen``, ``multiplicador_ocupacion`` por ruta y composición por clase), cada uno con
  ``{valor, unidad, fuente | supuesto, nota?}`` (``operacion.parametros_contrato``).
* ``controles``: los de la demo en vivo (obligatorios ``globales.ocupacion_objetivo`` y ``globales.cuantil``).
* ``casos_paridad``: entrada → salida calculadas con la ``dimensionar()`` de Python.

Regreso en la paridad [supuesto de CA-8, a decidir con Daniel]
--------------------------------------------------------------
``dimensionar`` necesita los dos sentidos del corredor (flota y conductores son del corredor, ec. (4) y (5a)), pero el
contrato ``CasoOperacion`` solo trae ``ruta_id``, ``fecha``, ``demanda`` y ``parametros`` planos ``{ref: valor}``. Sin cambiar
el contrato, cada caso trae en ``parametros`` los de la ruta elegida con las referencias del contrato (``globales.x``,
``por_ruta.x``, ``por_clase.C.x``, ``composicion_clases.C``) y los del sentido de REGRESO con el prefijo ``regreso.``:
``regreso.demanda``, ``regreso.por_ruta.fraccion_demanda_en_origen``, ``regreso.por_ruta.multiplicador_ocupacion`` y
``regreso.composicion_clases.C``. El ciclo y el recorrido son iguales en los dos sentidos (``dimensionar`` lo exige).
``salida.despachos`` es el de la ruta elegida; ``vehiculos`` y ``conductores`` son los del corredor (iguales en sus dos
filas); ``pasos`` expone ``despachos_regreso``, ``vueltas``, ``capacidad_efectiva``, ``fraccion_origen`` y
``conductores_servicio``. El contrato no define el prefijo ``regreso.``: la app debe leerlo por convención.

``m1/pronosticos.json`` (AN-8, Andrés): ``exportar_pronosticos`` llama a ``exportar_pronosticos.exportar``; ``main`` la llama
PRIMERO y después ``exportar`` (que no la llama), así la guarda de juguete de ``main`` solo actúa si ``pronosticos.json`` de la
carpeta sigue siendo de juguete tras esa llamada.

Alcance de las pruebas y casos de borde: ``tests/test_export_m1.py::test_main_none_corre_sin_red`` solo comprueba que la
exportación no abre sockets (no prueba la app). Los casos de borde usan demandas FRACCIONARIAS (D = despachos·cap_ef·ρ_r / f,
con una perturbación relativa dentro y fuera de ε = ``operacion.EPS``): el borde del techo con ε solo se alcanza con la
demanda exacta, que en general no es entera. La demanda real es entera, pero ``dimensionar`` se evalúa también ahí.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

import pandas as pd

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import operacion as op

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "configs" / "m1" / "operacion.yaml"
APP_DIR = RAIZ / "app" / "public" / "model" / "m1"
VERSION_ESQUEMA = 2               # `version` de los archivos de la app (el mismo del juguete)
FUNCION = "dimensionar"
PREFIJO_REGRESO = "regreso."
FECHA_PARIDAD = "2022-12-23"      # día del mes de ejemplo (train) de donde salen las demandas base de los casos
FACTOR_BORDE = op.EPS / 10        # perturbación relativa dentro de ε (no cruza el entero)
FACTOR_SOBRE_BORDE = op.EPS * 1000  # perturbación relativa fuera de ε (sí cruza el entero)
DESPACHOS_BORDE = 5               # despachos exactos buscados en los casos de borde de (2)
DESPACHOS_BORDE_VEHICULOS = 9     # con v = 18/22: 9 / v = 11,000… (borde de (4))
OCUPACION_TOPE = 0.8              # ρ del caso donde ρ·m_r supera 1 en Pasto–Ipiales (núcleo §5.4)
AUSENTISMO_ALTO, DESCANSO_ALTO = 0.2, 2
JORNADA_BAJA = 4.5

# Rango y paso de los controles de la demo (mínimo y máximo caben en las 6 rutas; se verifican en las pruebas).
CONTROLES = [
    {"ref": "globales.ocupacion_objetivo", "tipo": "numero", "etiqueta": "Ocupación objetivo", "minimo": 0.3,
     "maximo": 1.0, "paso": 0.01,
     "ayuda": "Fracción de las sillas de cada despacho que se busca llenar. Más alta: menos despachos, vehículos y "
              "conductores, pero menos holgura si la demanda sube."},
    {"ref": "globales.cuantil", "tipo": "opciones", "etiqueta": "Cuantil del pronóstico", "opciones": None,
     "ayuda": "Qué tan prudente es la demanda con que se planea: con 0,5 se usa la mediana; con 0,95 se cubre casi "
              "todo el rango probable, a costa de más flota."},
    {"ref": "globales.ausentismo", "tipo": "numero", "etiqueta": "Ausentismo de conductores", "minimo": 0.0,
     "maximo": 0.3, "paso": 0.01,
     "ayuda": "Fracción de los conductores que no se presenta un día cualquiera. Más alto: hay que tener más "
              "conductores en nómina para cubrir el mismo servicio."},
    {"ref": "globales.dias_descanso_semana", "tipo": "numero", "etiqueta": "Días de descanso por semana", "minimo": 1,
     "maximo": 2, "paso": 1,
     "ayuda": "Días a la semana que descansa cada conductor (Ley 2466 de 2025, art. 11: la jornada se distribuye en "
              "cinco a seis días, «garantizando siempre el día de descanso»). Más días: hacen falta más conductores "
              "en nómina."},
    {"ref": "globales.jornada_efectiva_h", "tipo": "numero", "etiqueta": "Horas de conducción por conductor y día",
     "minimo": 4, "maximo": 7, "paso": 0.5,
     "ayuda": "Horas al volante que se le asignan a cada conductor por día, dentro de su jornada máxima. Menos horas: "
              "más conductores (y más tripulantes a bordo en las rutas largas)."},
    {"ref": "globales.horas_operacion_h", "tipo": "numero", "etiqueta": "Horas de operación al día", "minimo": 8,
     "maximo": 24, "paso": 1,
     "ayuda": "Horas al día en que un vehículo puede estar saliendo. Menos horas: caben menos vueltas por vehículo y "
              "se necesitan más vehículos."},
]


def parametros_calibrados(cfg: dict) -> tuple[dict, dict]:
    """(params, calibracion): parámetros en el formato de `dimensionar` (YAML + calibración con train), igual que
    `run.py m1-operacion`, y la calibración por separado (la usa `operacion.parametros_contrato`)."""
    datos = cfg["datos"]
    detalle = pd.read_parquet(RAIZ / datos["detalle"])
    diaria = pd.read_parquet(RAIZ / datos["diaria"])
    regresos = op.leer_regresos(RAIZ / datos["rutas"])
    calibracion = op.calibrar(cfg, detalle, diaria, regresos)
    params = op.parametros_desde_config(cfg, calibracion, regresos)
    return params, calibracion


def _controles(cuantiles) -> list[dict]:
    out = copy.deepcopy(CONTROLES)
    for c in out:
        if c["tipo"] == "opciones":
            c["opciones"] = list(cuantiles)
    return out


# ------------------------------------------------------------------------------------------------- paridad

def _planos(params: dict, ruta: str, regreso: str, demanda_regreso: float) -> dict[str, float]:
    """`parametros` planos del caso: la ruta elegida con las referencias del contrato y el regreso con `regreso.`."""
    p = {f"globales.{k}": v for k, v in params["globales"].items()}
    p.update({f"por_ruta.{k}": v for k, v in params["por_ruta"][ruta].items()})
    p.update({f"por_clase.{c}.{k}": v for c, d in params["por_clase"].items() for k, v in d.items()})
    p.update({f"composicion_clases.{c}": v for c, v in params["composicion_clases"][ruta].items()})
    p[f"{PREFIJO_REGRESO}demanda"] = demanda_regreso
    for k in ("fraccion_demanda_en_origen", "multiplicador_ocupacion"):
        p[f"{PREFIJO_REGRESO}por_ruta.{k}"] = params["por_ruta"][regreso][k]
    p.update({f"{PREFIJO_REGRESO}composicion_clases.{c}": v for c, v in params["composicion_clases"][regreso].items()})
    return p


def _caso(params: dict, ruta: str, demanda: float, demanda_regreso: float, globales: dict | None = None) -> dict:
    """Un caso: `dimensionar` real con la ruta y su regreso (dos filas, mismo día) y los `globales` cambiados."""
    p = copy.deepcopy(params)
    p["globales"].update(globales or {})
    regreso = p["ruta_regreso"][ruta]
    demanda_df = pd.DataFrame({"ruta_id": [ruta, regreso], "fecha": pd.to_datetime([FECHA_PARIDAD] * 2),
                               "demanda": [float(demanda), float(demanda_regreso)]})
    fila = op.dimensionar(demanda_df, p).iloc[0]
    return {
        "entrada": {"ruta_id": ruta, "fecha": FECHA_PARIDAD, "demanda": float(demanda),
                    "parametros": _planos(p, ruta, regreso, float(demanda_regreso))},
        "salida": {
            "despachos": int(fila["despachos"]), "vehiculos": int(fila["vehiculos"]),
            "conductores": int(fila["conductores"]),
            "pasos": {"despachos_regreso": int(fila["despachos_regreso"]), "vueltas": float(fila["vueltas"]),
                      "capacidad_efectiva": float(fila["capacidad_efectiva"]),
                      "fraccion_origen": float(fila["fraccion_origen"]),
                      "conductores_servicio": int(fila["conductores_servicio"])},
        },
    }


def _demanda_exacta(params: dict, ruta: str, despachos: int, globales: dict | None = None) -> float:
    """D tal que f·D / (cap_ef · ρ_r) = `despachos` exacto (borde del techo con ε)."""
    g = {**params["globales"], **(globales or {})}
    pr = params["por_ruta"][ruta]
    cap = op.capacidad_efectiva(params["composicion_clases"][ruta],
                                {c: d["capacidad_pasajeros"] for c, d in params["por_clase"].items()})
    rho = op.ocupacion_ruta(g["ocupacion_objetivo"], pr["multiplicador_ocupacion"])
    return despachos * cap * rho / pr["fraccion_demanda_en_origen"]


def casos_paridad(params: dict, demanda_base: dict[str, float]) -> list[dict]:
    """Casos con `dimensionar()`; `demanda_base` = pasajeros de cada ruta el `FECHA_PARIDAD` (train)."""
    reg = params["ruta_regreso"]
    casos = [_caso(params, r, demanda_base[r], demanda_base[reg[r]]) for r in reg]          # las 6 rutas
    cali, sogamoso, ipiales = "11001-76001", "11001-15759", "52001-52356"
    casos += [
        _caso(params, cali, 0, 0),                                                           # demanda 0
        _caso(params, sogamoso, demanda_base[sogamoso], 0),                                  # sentido de regreso vacío
        _caso(params, sogamoso, 0, demanda_base[reg[sogamoso]]),                             # sentido de ida vacío
        _caso(params, ipiales, demanda_base[ipiales], demanda_base[reg[ipiales]],
              {"ocupacion_objetivo": OCUPACION_TOPE}),                                       # ρ·m_r con tope 1
        _caso(params, reg[ipiales], demanda_base[reg[ipiales]], demanda_base[ipiales],
              {"ocupacion_objetivo": OCUPACION_TOPE}),
        _caso(params, cali, demanda_base[cali], demanda_base[reg[cali]],
              {"ausentismo": AUSENTISMO_ALTO, "dias_descanso_semana": DESCANSO_ALTO}),      # ausentismo y descanso
        _caso(params, cali, demanda_base[cali], demanda_base[reg[cali]],
              {"jornada_efectiva_h": JORNADA_BAJA}),                                         # más tripulantes (k = 3)
    ]
    d = _demanda_exacta(params, sogamoso, DESPACHOS_BORDE)                                   # borde del redondeo, (2)
    casos += [_caso(params, sogamoso, d, 0), _caso(params, sogamoso, d * (1 + FACTOR_BORDE), 0),
              _caso(params, sogamoso, d * (1 + FACTOR_SOBRE_BORDE), 0)]
    d = _demanda_exacta(params, cali, DESPACHOS_BORDE_VEHICULOS)                             # borde de (4)
    casos += [_caso(params, cali, d, 0), _caso(params, cali, d * (1 + FACTOR_BORDE), 0)]
    return casos


def demanda_base(cfg: dict, regresos: dict[str, str]) -> dict[str, float]:
    datos = cfg["datos"]
    diaria = pd.read_parquet(RAIZ / datos["diaria"])
    ejemplo = op.demanda_ejemplo(diaria, cfg["ejemplo"]["mes"], regresos, datos["inicio_entrenamiento"],
                                 datos["fin_entrenamiento"])
    dia = ejemplo[ejemplo["fecha"] == pd.Timestamp(FECHA_PARIDAD)]
    if len(dia) != len(regresos):
        raise ValueError(f"{FECHA_PARIDAD} no tiene demanda observada en las {len(regresos)} rutas del mes de ejemplo")
    return {r: float(d) for r, d in zip(dia["ruta_id"], dia["demanda"], strict=True)}


# ------------------------------------------------------------------------------------------------- exportación

def construir(cfg: dict) -> dict:
    """El contenido de `operacion.json` (sin escribirlo)."""
    params, calibracion = parametros_calibrados(cfg)
    contrato = op.parametros_contrato(cfg, calibracion)
    return {
        "version": VERSION_ESQUEMA,
        "juguete": False,
        "aviso": ("Parámetros de configs/m1/operacion.yaml y lo calibrado con train (composición por clase, fracción de "
                  "pasajeros en origen y multiplicador de ocupación). Los casos de paridad son de la dimensionar() de "
                  "Python; el regreso del corredor va en `parametros` con el prefijo `regreso.`."),
        "funcion": FUNCION,
        "parametros": contrato,
        "controles": _controles(op.CUANTILES_ARNES),
        "casos_paridad": casos_paridad(params, demanda_base(cfg, params["ruta_regreso"])),
    }


def exportar_pronosticos(cfg: dict, carpeta: Path) -> None:
    """Escribe `carpeta/pronosticos.json` (núcleo §5.4) con el módulo de Andrés (AN-8). La importación es local: ese módulo
    importa este (usa `VERSION_ESQUEMA`) y así no hay importación circular."""
    from src.m1_demanda import exportar_pronosticos as andres

    andres.exportar(cfg, carpeta)


def exportar(cfg: dict, carpeta: Path) -> Path:
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / "operacion.json"
    destino.write_text(json.dumps(construir(cfg), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return destino


def _pronosticos_de_juguete(carpeta: Path) -> bool:
    """True si `carpeta/pronosticos.json` existe y está marcado `juguete: true`."""
    archivo = Path(carpeta) / "pronosticos.json"
    return archivo.exists() and json.loads(archivo.read_text(encoding="utf-8")).get("juguete") is True


def main(argv: list[str] | None = None) -> int:
    """``run.py export`` llama ``main(None)``: valores por defecto, sin leer ``sys.argv``. Si falla la operación después de escribir
    ``pronosticos.json``, se corrige y se vuelve a correr (los dos archivos se reescriben)."""
    p = argparse.ArgumentParser(description="Exporta la operación de M1 a la app (CA-8).")
    p.add_argument("--config", type=Path, default=CONFIG)
    p.add_argument("--app", type=Path, default=None, help="carpeta de salida (por defecto app/public/model/m1)")
    p.add_argument("--set", dest="overrides", action="append", default=[], help="clave=valor (como run.py)")
    p.add_argument("--forzar", action="store_true",
                   help="escribe operacion.json real aunque pronosticos.json de la carpeta sea de juguete")
    a = p.parse_args([] if argv is None else argv)
    carpeta = a.app if a.app is not None else APP_DIR
    cfg = apply_overrides(load_config(a.config), a.overrides)
    exportar_pronosticos(cfg, carpeta)       # AN-8: primero pronosticos.json (real), después operacion.json
    if not a.forzar and _pronosticos_de_juguete(carpeta):
        # Decisión de Camila (29-nov): la app no mezcla juguete y real dentro de M1 (tests/test_juguetes_app.py); si
        # pronosticos.json de la carpeta sigue siendo de juguete (p. ej. exportar_pronosticos no lo reemplazó) se mantiene el
        # operacion.json de juguete.
        print(f"export M1 (CA-8): {(carpeta / 'pronosticos.json').as_posix()} es de juguete; operacion.json no se "
              "sobrescribe (usa --forzar para escribirlo igual)")
        return 0
    destino = exportar(cfg, carpeta)
    print(f"export M1 (CA-8): {destino.as_posix()}  {destino.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv[1:]))
