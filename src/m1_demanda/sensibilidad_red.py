"""M1 — sensibilidad de la mejor red al calendario (AN-6, bloque B, F12a; spec de Andrés §3.7 y G2).

Pregunta: ¿qué aprendió la red del calendario? Se pronostican los 30 días siguientes al último origen de prueba con la red de la
semilla 0 y se repite el pronóstico apagando, de a una, cada entrada binaria de calendario que el decodificador recibe (R5 de
``ventanas.py``): las de ``COLUMNAS_CALENDARIO`` y las vacaciones del municipio de origen. Todo lo demás queda igual.

* Apagar = poner en False la columna en las filas con ``fecha > origen`` del calendario (G2: el pasado no cambia, así que
  ``pasado``, la escala y la ruta son idénticos al base; se comprueba). Las vacaciones se apagan en cada
  ``vacaciones_escolares_<municipio>`` de origen de las rutas; nunca una ``*_conocible_desde``.
* El día de la semana no se apaga: no es una señal que pueda «no existir» (siempre hay un día de la semana).
* ``dias_activos[ruta]`` = días del horizonte en que la entrada base vale 1, leída del tensor que entra a la red (con la regla 0.9
  ya aplicada). Un escenario con 0 días activos se conserva y da diferencia 0 exacta.
* ``dias_fuera_de_train[ruta]`` (AN-6g) = días cambiados por el escenario cuya combinación de las seis binarias (sin el día de la
  semana), ya con la entrada apagada, no aparece ningún día de ``inicio_entrenamiento … fin_entrenamiento`` para ese municipio: ahí
  la red extrapola (apagar UNA entrada crea combinaciones que no existen en train, p. ej. fin de año sin vacaciones).
* La serie es la del arnés (``ruta_id, fecha, pasajeros``, NaN en ``sin_registro``) truncada en ``fecha <= origen``.

Guardas (``ValueError`` y no se escribe nada): las huellas del ``.pt``, de ``pred_test`` (de ``semillas/<modelo>_seed0.json``)
y de la demanda y el calendario (de su ``evidencia``); y el escenario base debe reproducir las filas de ``pred_test`` de
ese origen (punto y los 4 cuantiles) con tolerancia relativa ``TOLERANCIA_RELATIVA``. La diferencia relativa es
``|a − b| / max(|b|, 1)`` (el 1 es un pasajero: evita dividir por un cuantil en 0).

No entrena, no recalcula métricas y no dibuja. Sale ``results/data/m1/sensibilidad_red.json`` (atómico, sin fechas de corrida
ni tiempos; determinista en la misma máquina y versión de torch: la versión queda en ``evidencia.version_torch``). Muestra lo
que la red aprendió del calendario; no es un efecto causal.

Uso: ``python -m src.m1_demanda.sensibilidad_red [--config configs/m1/experimento.yaml] [--salida ruta.json]``.
Usa ``RedM1._predecir`` solo para leer el tensor de entrada (``ejemplo``): el pronóstico sale de ``pronosticar``.
"""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.comun.config import load_config
from src.comun.results import load_json, save_json
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import experimento as ex
from src.m1_demanda import ventanas as ve
from src.m1_demanda.referencia import COLUMNAS_CALENDARIO, DIAS_SEMANA, PREFIJO_VACACIONES, nombre_cuantil

RAIZ = Path(__file__).resolve().parents[2]
CONFIG_EXPERIMENTO = RAIZ / "configs" / "m1" / "experimento.yaml"
SALIDA = Path("results") / "data" / "m1" / "sensibilidad_red.json"
RUN_ID = 0                          # la semilla de pred_test_<modelo>.parquet (T4 de AN-5)
CUANTIL = 0.9
TOLERANCIA_RELATIVA = 1e-5
PISO_DIFERENCIA = 1.0               # pasajeros: denominador mínimo de la diferencia relativa
INDICE_COMUNES = DIAS_SEMANA        # en el tensor de calendario: 7 one-hot, luego COLUMNAS_CALENDARIO, luego vacaciones
INDICE_VACACIONES = INDICE_COMUNES + len(COLUMNAS_CALENDARIO)
ID_VACACIONES = "vacaciones"
ALCANCE = "solo los días posteriores al origen (el pasado no cambia)"
NOTA = "muestra lo que la red aprendió del calendario; no es un efecto causal"
ETIQUETAS = {"festivo": "sin festivos", "puente": "sin puentes festivos", "semana_santa": "sin Semana Santa",
             "jueves_viernes_santo": "sin Jueves y Viernes Santo", "fin_de_anio": "sin temporada de fin de año",
             ID_VACACIONES: "sin vacaciones escolares"}


def cargar_config(ruta: str | Path) -> dict:
    """Config del experimento (envoltura para poder sustituirla en las pruebas)."""
    return load_config(ruta)


def _ruta(raiz: Path, ruta: str | Path) -> Path:
    ruta = Path(ruta)
    return ruta if ruta.is_absolute() else raiz / ruta


def _sha256(archivo: Path) -> str:
    return hashlib.sha256(archivo.read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------- lectura y guardas

@dataclass(frozen=True)
class Entradas:
    """Lo leído y verificado: todo lo que hace falta para pronosticar, sin nada posterior al origen en la serie."""

    modelo: str
    semilla: dict
    contenido: dict                  # el `.pt` cargado
    serie: pd.DataFrame              # ruta_id, fecha (date), pasajeros (NaN = sin registro), fecha <= origen
    calendario: pd.DataFrame         # completo
    pred: pd.DataFrame               # pred_test del modelo, solo el origen
    origen: date
    horizonte: int
    cuantiles: list[float]
    huellas: dict[str, str]


def _exigir_huella(nombre: str, real: str, esperada: str | None, donde: str) -> None:
    if real != esperada:
        raise ValueError(f"la huella de {nombre} no es la de {donde}: {real} frente a {esperada}")


# huella calculada → (sección de `semillas/<modelo>_seed0.json`, clave) donde está la esperada
HUELLAS_ESPERADAS = {"modelo": ("archivos", "modelo"), "pred_test": ("archivos", "pred_test"),
                     "demanda": ("evidencia", "demanda_diaria_sha256"), "calendario": ("evidencia", "calendario_sha256")}


def _verificar_huellas(semilla: dict, archivos: dict[str, Path]) -> dict[str, str]:
    """Calcula la huella de cada archivo y la compara con la de la semilla 0; ValueError si alguna difiere."""
    huellas = {c: _sha256(a) for c, a in archivos.items()}
    for archivo, (seccion, clave) in HUELLAS_ESPERADAS.items():
        _exigir_huella(clave, huellas[archivo], semilla[seccion].get(clave), f"semillas/*_seed{RUN_ID}.json ({seccion}.{clave})")
    return huellas


def _leer_semilla(carpeta: Path, modelo: str) -> dict:
    semilla = load_json(carpeta / "semillas" / f"{modelo}_seed{RUN_ID}.json")
    if semilla["modelo"] != modelo or semilla["run_id"] != RUN_ID:
        raise ValueError(f"semillas/{modelo}_seed{RUN_ID}.json es de {semilla['modelo']} con run_id {semilla['run_id']}: "
                         f"se esperaba {modelo} con run_id {RUN_ID}")
    return semilla


def _serie_hasta_origen(diaria: pd.DataFrame, origen: date) -> pd.DataFrame:
    """Serie del arnés (NaN en `sin_registro`) con nada posterior al origen."""
    observada = ev.mascara_observada(diaria).rename(columns={"y": "pasajeros"})
    return observada[observada["fecha"] <= origen].reset_index(drop=True)


def leer_entradas(cfg: dict, raiz: Path = RAIZ) -> Entradas:
    """Lee y verifica todo. ValueError si una huella no coincide o `pred_test` no tiene el origen."""
    particion = ev.construir_particion(cfg)
    carpeta = _ruta(raiz, cfg["experimento"]["carpeta"])
    modelo = load_json(carpeta / "mejor_red.json")["modelo"]
    semilla = _leer_semilla(carpeta, modelo)
    archivos = {"modelo": _ruta(raiz, cfg["experimento"]["modelos"]) / f"{modelo}_seed{RUN_ID}.pt",
                "pred_test": carpeta / f"pred_test_{modelo}.parquet", "demanda": _ruta(raiz, cfg["datos"]["diaria"]),
                "calendario": _ruta(raiz, cfg["datos"]["calendario"])}
    huellas = _verificar_huellas(semilla, archivos)
    origen = particion.origenes_prueba[-1]
    pred = pd.read_parquet(archivos["pred_test"])
    pred = pred[pd.to_datetime(pred["origen"]).dt.date == origen].reset_index(drop=True)
    if pred.empty:
        raise ValueError(f"{archivos['pred_test'].name} no tiene filas del origen {origen}")
    contenido = torch.load(archivos["modelo"], map_location="cpu", weights_only=True)
    return Entradas(modelo, semilla, contenido, _serie_hasta_origen(pd.read_parquet(archivos["demanda"]), origen),
                    pd.read_parquet(archivos["calendario"]), pred, origen, particion.horizonte,
                    [float(q) for q in cfg["cuantiles"]], huellas)


# ------------------------------------------------------------------------------------------------- escenarios

def apagar(calendario: pd.DataFrame, columnas: list[str], origen: date) -> pd.DataFrame:
    """Copia del calendario con `columnas` en False SOLO en las filas con fecha > origen (G2). No altera el original."""
    futuro = (pd.to_datetime(calendario["fecha"]) > pd.Timestamp(origen)).to_numpy()
    nuevo = calendario.copy()
    for columna in columnas:
        nuevo.loc[futuro, columna] = False
    return nuevo


def escenarios(calendario: pd.DataFrame, rutas: list[str]) -> list[dict]:
    """Un escenario por entrada binaria de calendario del decodificador: id, etiqueta, columnas a apagar e `indice` en el tensor.

    Las columnas son las de `COLUMNAS_CALENDARIO` y las `vacaciones_escolares_<municipio>` de origen de `rutas`; el día de la
    semana no se apaga. KeyError si el calendario no trae alguna.
    """
    municipios = sorted({ve.municipio_de_ruta(r) for r in rutas})
    vacaciones = [f"{PREFIJO_VACACIONES}{m}" for m in municipios]
    faltan = [c for c in (*COLUMNAS_CALENDARIO, *vacaciones) if c not in calendario.columns]
    if faltan:
        raise KeyError(f"El calendario no trae {faltan}")
    lista = [{"id": f"sin_{c}", "etiqueta": ETIQUETAS[c], "columnas": [c], "indice": INDICE_COMUNES + i}
             for i, c in enumerate(COLUMNAS_CALENDARIO)]
    return [*lista, {"id": f"sin_{ID_VACACIONES}", "etiqueta": ETIQUETAS[ID_VACACIONES], "columnas": vacaciones,
                     "indice": INDICE_VACACIONES}]


def modelo_con(entradas: Entradas, calendario: pd.DataFrame) -> ex.RedGuardada:
    """La red guardada de la semilla 0 pronosticando con `calendario` (la serie es la truncada en el origen)."""
    return ex.RedGuardada(entradas.contenido, entradas.serie, calendario)


def ejemplo(modelo: ex.RedGuardada, origen: date) -> dict[str, np.ndarray]:
    """Tensores de entrada de todas las rutas en `origen` (pasado, calendario, ruta, escala, origen).

    El calendario tiene forma (rutas, 30, 13)."""
    return ve.ejemplo_de_origen(modelo._historia, modelo._tabla, modelo.cfg["modelo"]["ventana"],
                                modelo.cfg["datos"]["inicio_entrenamiento"], origen, modelo._respaldo)


def exigir_solo_columna(base: dict, esc: dict, indice: int, id_escenario: str) -> None:
    """ValueError si el escenario difiere del base en algo distinto de su columna `indice` (apagada) del calendario."""
    for clave in ("pasado", "escala", "ruta"):
        if not np.array_equal(base[clave], esc[clave]):
            raise ValueError(f"{id_escenario}: cambió `{clave}` (el pasado no debe cambiar)")
    cal_base, cal_esc = base["calendario"], esc["calendario"]
    otras = np.delete(np.arange(cal_base.shape[-1]), indice)
    if not np.array_equal(cal_base[..., otras], cal_esc[..., otras]):
        raise ValueError(f"{id_escenario}: cambió una columna de calendario distinta de la {indice}")
    if (cal_esc[..., indice] != 0).any() or (cal_esc[..., indice] > cal_base[..., indice]).any():
        raise ValueError(f"{id_escenario}: la columna {indice} no quedó apagada")


# ------------------------------------------------------------------------------------------------- pronósticos

def _por_ruta(pred: pd.DataFrame, columnas: list[str]) -> dict[str, dict[str, list[float]]]:
    ordenado = pred.sort_values(["ruta_id", "h"])
    return {r: {c: [float(v) for v in g[c]] for c in columnas} for r, g in ordenado.groupby("ruta_id", sort=True)}


def reproduccion(base: pd.DataFrame, pred: pd.DataFrame, cuantiles: list[float]) -> float:
    """Diferencia relativa máxima entre el base y `pred_test` (punto y cuantiles). ValueError si pasa de la tolerancia."""
    columnas = ["punto", *(nombre_cuantil(q) for q in cuantiles)]
    llaves = ["ruta_id", "h"]
    a = base.sort_values(llaves).reset_index(drop=True)
    b = pred.sort_values(llaves).reset_index(drop=True)
    if len(a) != len(b) or not a[llaves].equals(b[llaves]):
        raise ValueError("el pronóstico base y pred_test no tienen las mismas filas (ruta_id, h)")
    va, vb = a[columnas].to_numpy(dtype=float), b[columnas].to_numpy(dtype=float)
    relativa = float((np.abs(va - vb) / np.maximum(np.abs(vb), PISO_DIFERENCIA)).max())
    if not relativa <= TOLERANCIA_RELATIVA:
        raise ValueError(f"el escenario base no reproduce pred_test: diferencia relativa máxima {relativa:.3e} "
                         f"(tolerancia {TOLERANCIA_RELATIVA:g}); no se escribe nada")
    return relativa


def exigir_orden_de_rutas(modelo: ex.RedGuardada, origen: date, rutas: list[str]) -> None:
    """ValueError si el orden de rutas de los tensores de `ejemplo` (el de `serie_diaria`) no es el de `rutas`."""
    en_tensor = ve.serie_diaria(modelo._historia, modelo.cfg["datos"]["inicio_entrenamiento"], origen).rutas
    if list(en_tensor) != list(rutas):
        raise ValueError(f"el orden de rutas del tensor {list(en_tensor)} no es el de las rutas pedidas {list(rutas)}")


def _dias_activos(base: dict, indice: int, rutas: list[str]) -> dict[str, int]:
    return {r: int(round(float(base["calendario"][i, :, indice].sum()))) for i, r in enumerate(rutas)}


def combinaciones_de_train(calendario: pd.DataFrame, municipio: str, inicio: date, fin: date) -> set[tuple[bool, ...]]:
    """Combinaciones de las seis binarias (COLUMNAS_CALENDARIO + vacaciones del municipio) que aparecen en `inicio … fin`.

    Los nulos de vacaciones valen 0, como en `ventanas.py`. El día de la semana no entra.
    """
    desde, hasta = pd.Timestamp(inicio), pd.Timestamp(fin)
    cal = calendario[(pd.to_datetime(calendario["fecha"]) >= desde) & (pd.to_datetime(calendario["fecha"]) <= hasta)]
    vacaciones = cal[f"{PREFIJO_VACACIONES}{municipio}"].fillna(False).astype(bool).to_numpy()
    comunes = cal[list(COLUMNAS_CALENDARIO)].astype(bool).to_numpy()
    return {tuple(bool(v) for v in fila) for fila in np.column_stack([comunes, vacaciones])}


def dias_fuera_de_train(base: dict, indice: int, rutas: list[str], vistas: dict[str, set]) -> dict[str, int]:
    """Días del horizonte CAMBIADOS por el escenario (la entrada valía 1 en la base) cuya combinación de las seis binarias,
    con esa entrada en 0, no aparece en train para el municipio de la ruta (`vistas[municipio]`)."""
    columna = indice - INDICE_COMUNES
    resultado = {}
    for i, ruta in enumerate(rutas):
        combos = base["calendario"][i, :, INDICE_COMUNES:INDICE_VACACIONES + 1] > 0.5
        nuevos = combos[combos[:, columna]].copy()
        nuevos[:, columna] = False
        vistas_ruta = vistas[ve.municipio_de_ruta(ruta)]
        resultado[ruta] = sum(tuple(bool(v) for v in fila) not in vistas_ruta for fila in nuevos)
    return resultado


def construir(cfg: dict, raiz: Path = RAIZ) -> dict:
    """El contenido de `sensibilidad_red.json` (sin escribirlo). `cfg` es la de `configs/m1/experimento.yaml`."""
    e = leer_entradas(cfg, raiz)
    columna_q = nombre_cuantil(CUANTIL)
    modelo = modelo_con(e, e.calendario)
    base_df = modelo.pronosticar(e.origen, e.horizonte, e.cuantiles)
    max_dif = reproduccion(base_df, e.pred, e.cuantiles)
    rutas = sorted(modelo._respaldo)
    exigir_orden_de_rutas(modelo, e.origen, rutas)
    tensores = ejemplo(modelo, e.origen)
    pronosticos = {r: {"base": v} for r, v in _por_ruta(base_df, ["punto", columna_q]).items()}
    lista = escenarios(e.calendario, rutas)
    particion = ev.construir_particion(cfg)
    vistas = {m: combinaciones_de_train(e.calendario, m, particion.inicio_entrenamiento, particion.fin_entrenamiento)
              for m in sorted({ve.municipio_de_ruta(r) for r in rutas})}
    for esc in lista:
        otro = modelo_con(e, apagar(e.calendario, esc["columnas"], e.origen))
        exigir_solo_columna(tensores, ejemplo(otro, e.origen), esc["indice"], esc["id"])
        for r, v in _por_ruta(otro.pronosticar(e.origen, e.horizonte, e.cuantiles), ["punto", columna_q]).items():
            pronosticos[r][esc["id"]] = v
    diferencia = {r: {x["id"]: float(np.sum(np.array(p[x["id"]]["punto"]) - np.array(p["base"]["punto"]))) for x in lista}
                  for r, p in pronosticos.items()}
    fechas = sorted(base_df["fecha"].unique())
    return {
        "modelo": e.modelo, "run_id": RUN_ID, "semilla": int(e.semilla["semilla"]), "origen": e.origen.isoformat(),
        "horizonte": e.horizonte, "cuantil": columna_q, "alcance": ALCANCE, "fechas": [f.isoformat() for f in fechas],
        "escenarios": [{"id": x["id"], "etiqueta": x["etiqueta"], "columnas": x["columnas"],
                        "dias_activos": _dias_activos(tensores, x["indice"], rutas),
                        "dias_fuera_de_train": dias_fuera_de_train(tensores, x["indice"], rutas, vistas)} for x in lista],
        "pronosticos": pronosticos, "diferencia_total_punto": diferencia,
        "reproduccion_base": {"tolerancia_relativa": TOLERANCIA_RELATIVA, "max_diferencia_relativa": max_dif},
        "evidencia": {"modelo_sha256": e.huellas["modelo"], "pred_test_sha256": e.huellas["pred_test"],
                      "calendario_sha256": e.huellas["calendario"], "demanda_diaria_sha256": e.huellas["demanda"],
                      "version_torch": str(torch.__version__)},
        "nota": NOTA,
    }


def escribir(cfg: dict, salida: Path, raiz: Path = RAIZ) -> Path:
    """Escribe el JSON de forma atómica; si una guarda falla, no queda nada."""
    return save_json(salida, construir(cfg, raiz))


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: `python -m src.m1_demanda.sensibilidad_red`."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(CONFIG_EXPERIMENTO))
    ap.add_argument("--salida", default=None)
    args = ap.parse_args(argv)
    torch.set_num_threads(1)
    destino = Path(args.salida) if args.salida else RAIZ / SALIDA
    print(escribir(cargar_config(args.config), destino, RAIZ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
