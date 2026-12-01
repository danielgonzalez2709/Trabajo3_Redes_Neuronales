"""M1 — exportación del pronóstico real a la app (AN-8, bloque A; núcleo §5.3 y §5.4; spec de Andrés §3.6, X1–X10).

Escribe ``app/public/model/m1/pronosticos.json`` (esquema ejecutable: ``app/lib/contratos.ts``, ``validarPronosticos``).
``run.py export`` lo escribe a través de ``exportar.main`` (de Camila), justo antes de ``operacion.json``.

Qué contiene y de dónde sale cada cosa (nada se reentrena y no se carga torch):

* ``modelo``: ``mejor_red.json["modelo"]`` más « (semilla 0)». La red es la elegida con VALIDACIÓN antes de ver la prueba (T5).
* ``fecha_origen`` y ``horizonte``: el último origen de prueba de la partición oficial (``evaluacion.construir_particion``
  sobre ``configs/m1/experimento.yaml``) y su horizonte. Hoy 2023-12-01 y 30 días, el origen de CA-6 (Camila).
* ``rutas``: las de ``data/processed/m1/rutas.yaml``, ordenadas por ``ruta_id``; ``origen``/``destino`` = código DIVIPOLA y
  nombre del municipio TAL CUAL; ``ruta_regreso_id`` también de ahí.
* ``historia``: los 90 días calendario que terminan en ``fecha_origen`` (``DIAS_HISTORIA``) de ``demanda_diaria.parquet``, sin los
  días ``sin_registro`` (no son demanda); pasajeros enteros. Si ``fecha_origen`` no tiene registro, error.
* ``pronostico``: las filas con ``origen == fecha_origen`` de ``results/data/m1/pred_test_<modelo>.parquet`` (la semilla 0, T4 de
  AN-5; su huella debe ser la de ``semillas/<modelo>_seed0.json``). ``cuantiles`` y ``q`` en el orden de la config; floats tal
  cual del parquet, sin redondear, para que el archivo sea idéntico en cualquier máquina. Valores negativos, NaN, ``q`` decreciente,
  ``h`` repetido o ausente o ``fecha`` ≠ origen + h dan ``ValueError``: no se corrige nada en silencio.
* ``aviso``: texto armado SOLO con números leídos de ``semillas/<modelo>_seed0.json``, ``summary.json`` y la partición, con coma
  decimal y tres decimales (``DECIMALES_AVISO``). Las frases que dependen de un signo (si la semilla se equivoca más que la
  regresión, si P90 y P95 cubren más o menos que su nombre, si la red subestima una ruta) se derivan de las cifras.

Las constantes de módulo (F3) son lo único que no sale de la config: la ruta de ``experimento.yaml``, ``DIAS_HISTORIA`` y la
ruta del aviso. De la config de operación (``configs/m1/operacion.yaml``, la que recibe ``construir``) salen ``datos.diaria`` y
``datos.rutas``.

Importación: este módulo importa ``exportar`` (de Camila) para usar ``VERSION_ESQUEMA``; ``exportar.exportar_pronosticos``
importa este módulo DENTRO de la función, así no hay importación circular y ``exportar`` se puede cargar solo.

Sin red, sin torch, determinista. El archivo se escribe con ``write_bytes`` (UTF-8 y ``\\n``): mismos bytes en Windows y Linux.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.comun.config import load_config
from src.comun.results import load_json
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import exportar as camila
from src.m1_demanda.referencia import nombre_cuantil

RAIZ = Path(__file__).resolve().parents[2]
CONFIG_EXPERIMENTO = RAIZ / "configs" / "m1" / "experimento.yaml"
DIAS_HISTORIA = 90                 # ventana de la historia (contrato: «últimos ~90 días»)
RUN_ID = 0                         # la semilla exportada: la de pred_test_<modelo>.parquet (T4 de AN-5)
ARCHIVO = "pronosticos.json"
RUTA_AVISO = "11001-15759"         # Bogotá–Sogamoso: la ruta que el aviso cita (la de peor cobertura de P90, AN-5)
CUANTILES_AVISO = (0.9, 0.95)      # P90 y P95
DECIMALES_AVISO = 3
INDENTACION = 1                    # igual que operacion.json (Camila)
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre")


# ------------------------------------------------------------------------------------------------- lectura de entradas

def _a_fecha(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie).dt.date


def _leer_rutas(archivo: Path) -> dict[str, dict]:
    rutas = yaml.safe_load(archivo.read_text(encoding="utf-8"))["rutas"]
    por_id = {r["ruta_id"]: r for r in rutas}
    for r in rutas:
        if r["ruta_regreso_id"] not in por_id:
            raise ValueError(f"{r['ruta_id']}: su ruta de regreso {r['ruta_regreso_id']} no está en {archivo.name}")
    return por_id


def _leer_diaria(archivo: Path) -> pd.DataFrame:
    diaria = pd.read_parquet(archivo)
    return diaria.assign(fecha=_a_fecha(diaria["fecha"]))


def _cuantiles(exp: dict) -> list[float]:
    cuantiles = [float(q) for q in exp["cuantiles"]]
    if not cuantiles or any(not 0 < q < 1 for q in cuantiles) or any(b <= a for a, b in zip(cuantiles, cuantiles[1:])):
        raise ValueError(f"los cuantiles de la config deben ser estrictamente crecientes en (0, 1): {cuantiles}")
    return cuantiles


def _leer_pred(archivo: Path, cuantiles: list[float]) -> pd.DataFrame:
    pred = pd.read_parquet(archivo)
    esperadas = [nombre_cuantil(q) for q in cuantiles]
    presentes = [c for c in pred.columns if c.startswith("q")]
    if sorted(presentes) != sorted(esperadas):
        raise ValueError(f"{archivo.name}: columnas de cuantil {presentes} distintas de las de la config {esperadas}")
    return pred.assign(origen=_a_fecha(pred["origen"]), fecha=_a_fecha(pred["fecha"]))


def _sha256(archivo: Path) -> str:
    return hashlib.sha256(archivo.read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------- una ruta

def _historia(diaria: pd.DataFrame, ruta: str, origen: date) -> list[dict]:
    inicio = origen - timedelta(days=DIAS_HISTORIA - 1)
    g = diaria[(diaria["ruta_id"] == ruta) & (diaria["fecha"] >= inicio) & (diaria["fecha"] <= origen)]
    dia = g[g["fecha"] == origen]
    if dia.empty or bool(dia["sin_registro"].iloc[0]):
        raise ValueError(f"{ruta}: el día de origen {origen} está sin_registro (o no existe): no hay historia hasta el origen")
    g = g[~g["sin_registro"].astype(bool)].sort_values("fecha")
    pasajeros = g["pasajeros"].to_numpy()
    if (pasajeros < 0).any():
        raise ValueError(f"{ruta}: pasajeros negativos en la historia")
    return [{"fecha": f.isoformat(), "pasajeros": int(p)} for f, p in zip(g["fecha"], pasajeros, strict=True)]


def _pronostico(pred: pd.DataFrame, ruta: str, origen: date, horizonte: int, cuantiles: list[float]) -> list[dict]:
    g = pred[(pred["origen"] == origen) & (pred["ruta_id"] == ruta)].sort_values("h")
    if len(g) != horizonte:
        raise ValueError(f"{ruta}: se esperaban {horizonte} filas del origen {origen} y hay {len(g)}")
    if g["h"].tolist() != list(range(1, horizonte + 1)):
        raise ValueError(f"{ruta}: h repetido o ausente (debe ser 1..{horizonte} una sola vez)")
    columnas = [nombre_cuantil(q) for q in cuantiles]
    valores = g[["punto", *columnas]].to_numpy(dtype=float)
    if not np.isfinite(valores).all():
        raise ValueError(f"{ruta}: hay NaN o infinitos en el pronóstico")
    if (valores < 0).any():
        raise ValueError(f"{ruta}: hay valores negativos en el pronóstico")
    if (np.diff(valores[:, 1:], axis=1) < 0).any():
        raise ValueError(f"{ruta}: los cuantiles son decrecientes en algún día")
    dias = []
    for fecha, h, fila in zip(g["fecha"], g["h"], valores, strict=True):
        if fecha != origen + timedelta(days=int(h)):
            raise ValueError(f"{ruta}: la fecha {fecha} de h = {h} no es el origen {origen} más {h} días")
        dias.append({"fecha": fecha.isoformat(), "h": int(h), "punto": float(fila[0]), "q": [float(v) for v in fila[1:]]})
    return dias


# ------------------------------------------------------------------------------------------------- aviso

@dataclass(frozen=True)
class Cifras:
    """Los números (y solo ellos) con los que se redacta el aviso; todos leídos de archivos."""

    modelo: str
    run_id: int
    fin_entrenamiento: date
    primer_dia: date
    ultimo_dia: date
    fin_datos: date
    horizonte: int
    mase_semilla: float
    mase_media: float
    n_semillas: int
    mase_referencia: float
    cobertura: dict[float, float]       # cuantil -> cobertura de TODAS las rutas de la semilla
    ruta_id: str
    ruta_origen: str
    ruta_destino: str
    ruta_sesgo: float                   # media de (punto − y) de la ruta en la prueba; < 0: subestima
    ruta_cobertura_p90: float


def _n(x: float) -> str:
    return f"{x:.{DECIMALES_AVISO}f}".replace(".", ",")


def _fecha_larga(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _rango(primero: date, ultimo: date) -> str:
    if (primero.year, primero.month) == (ultimo.year, ultimo.month):
        return f"{primero.day} al {_fecha_larga(ultimo)}"
    if primero.year == ultimo.year:
        return f"{primero.day} de {MESES[primero.month - 1]} al {_fecha_larga(ultimo)}"
    return f"{_fecha_larga(primero)} al {_fecha_larga(ultimo)}"


def _frase_cobertura(cobertura: dict[float, float]) -> str:
    mas = [c > q for q, c in cobertura.items()]
    if all(mas):
        return "cubren más de lo que dice su nombre y planear con ellos tiende a sobrar flota"
    if not any(mas):
        return "cubren menos de lo que dice su nombre y planear con ellos puede dejar la flota corta"
    return "una cubre más y otra menos de lo que dice su nombre"


def redactar_aviso(c: Cifras) -> str:
    """Aviso en español sencillo, ~4 líneas. Lo que depende de un signo se deriva de `c`; ValueError si los días pronosticados
    aún no tienen datos (la frase «ya ocurrieron» sería falsa)."""
    if c.ultimo_dia > c.fin_datos:
        raise ValueError(f"los datos llegan hasta {c.fin_datos} y el pronóstico llega hasta {c.ultimo_dia}: no «ya ocurrieron»")
    p90, p95 = (c.cobertura[q] for q in CUANTILES_AVISO)
    if c.mase_semilla > c.mase_referencia:
        regresion = "Esta semilla se equivoca más que la regresión."
    else:
        regresion = "Esta semilla no se equivoca más que la regresión."
    subestima = c.ruta_sesgo < 0
    falta = " y puede faltar flota" if subestima and c.ruta_cobertura_p90 < CUANTILES_AVISO[0] else ""
    ruta = (f"En {c.ruta_origen} → {c.ruta_destino} ({c.ruta_id}) la red {'subestima' if subestima else 'no subestima'}: "
            f"su P90 cubre {_n(c.ruta_cobertura_p90)}{falta}.")
    return (f"Red {c.modelo}, semilla {c.run_id}, entrenada hasta el {_fecha_larga(c.fin_entrenamiento)}. "
            f"Los {c.horizonte} días ({_rango(c.primer_dia, c.ultimo_dia)}) ya ocurrieron (datos hasta el "
            f"{_fecha_larga(c.fin_datos)}). MASE de prueba (menor es mejor): esta semilla {_n(c.mase_semilla)}, media de "
            f"{c.n_semillas} semillas {_n(c.mase_media)}, regresión {_n(c.mase_referencia)}. {regresion} "
            f"Cobertura (esta semilla): P90 {_n(p90)} y P95 {_n(p95)}; {_frase_cobertura(c.cobertura)}. {ruta}")


def _cifras(carpeta: Path, modelo: str, particion, pred: pd.DataFrame, origen: date, fin_datos: date,
            rutas: dict[str, dict]) -> Cifras:
    semilla = load_json(carpeta / "semillas" / f"{modelo}_seed{RUN_ID}.json")
    resumen = load_json(carpeta / "summary.json")
    if semilla["modelo"] != modelo or semilla["run_id"] != RUN_ID:
        raise ValueError(f"semillas/{modelo}_seed{RUN_ID}.json es de {semilla['modelo']} con run_id {semilla['run_id']}: "
                         f"se esperaba {modelo} con la semilla {RUN_ID}")
    archivo = carpeta / f"pred_test_{modelo}.parquet"
    if semilla["archivos"]["pred_test"] != _sha256(archivo):
        raise ValueError(f"{archivo.name} no es el pred_test de la semilla {RUN_ID}: su huella no coincide con la de "
                         f"semillas/{modelo}_seed{RUN_ID}.json")
    ref = resumen["comparacion"]["referencia"]
    metrica = resumen["comparacion"]["metrica"]
    todas = semilla["metricas"]["TODAS"]
    cobertura = {q: float(todas[f"cobertura_{nombre_cuantil(q)}"]) for q in CUANTILES_AVISO}
    ruta = pred[(pred["ruta_id"] == RUTA_AVISO) & pred["y"].notna()]
    return Cifras(
        modelo=modelo, run_id=int(semilla["run_id"]), fin_entrenamiento=particion.fin_entrenamiento,
        primer_dia=origen + timedelta(days=1), ultimo_dia=origen + timedelta(days=particion.horizonte), fin_datos=fin_datos,
        horizonte=particion.horizonte, mase_semilla=float(todas[metrica]),
        mase_media=float(resumen["modelos"][modelo]["TODAS"][metrica]["media"]),
        n_semillas=int(resumen["modelos"][modelo]["n_validas"]),
        mase_referencia=float(resumen["modelos"][ref]["TODAS"][metrica]["media"]), cobertura=cobertura, ruta_id=RUTA_AVISO,
        ruta_origen=rutas[RUTA_AVISO]["origen_municipio"], ruta_destino=rutas[RUTA_AVISO]["destino_municipio"],
        ruta_sesgo=float((ruta["punto"] - ruta["y"]).mean()),
        ruta_cobertura_p90=float(semilla["metricas"]["por_ruta"][RUTA_AVISO][f"cobertura_{nombre_cuantil(CUANTILES_AVISO[0])}"]))


# ------------------------------------------------------------------------------------------------- exportación

def construir(cfg: dict) -> dict:
    """El contenido de `pronosticos.json` (sin escribirlo). `cfg` es la de `configs/m1/operacion.yaml`."""
    exp = load_config(CONFIG_EXPERIMENTO)
    particion = ev.construir_particion(exp)
    carpeta = RAIZ / exp["experimento"]["carpeta"]
    modelo = load_json(carpeta / "mejor_red.json")["modelo"]
    origen, horizonte, cuantiles = particion.origenes_prueba[-1], particion.horizonte, _cuantiles(exp)
    rutas = _leer_rutas(RAIZ / cfg["datos"]["rutas"])
    diaria = _leer_diaria(RAIZ / cfg["datos"]["diaria"])
    pred = _leer_pred(carpeta / f"pred_test_{modelo}.parquet", cuantiles)
    if not (pred["origen"] == origen).any():
        raise ValueError(f"pred_test_{modelo}.parquet no tiene filas del origen {origen}")
    for nombre, ids in (("de la serie diaria", set(diaria["ruta_id"])),
                        ("del pred_test", set(pred[pred["origen"] == origen]["ruta_id"]))):
        if ids != set(rutas):
            raise ValueError(f"las rutas {nombre} {sorted(ids)} no son las de rutas.yaml {sorted(rutas)}")
    lista = [{
        "ruta_id": r,
        "origen": {"codigo": rutas[r]["origen_divipola"], "nombre": rutas[r]["origen_municipio"]},
        "destino": {"codigo": rutas[r]["destino_divipola"], "nombre": rutas[r]["destino_municipio"]},
        "ruta_regreso_id": rutas[r]["ruta_regreso_id"],
        "historia": _historia(diaria, r, origen),
        "pronostico": _pronostico(pred, r, origen, horizonte, cuantiles),
    } for r in sorted(rutas)]
    cifras = _cifras(carpeta, modelo, particion, pred, origen, diaria["fecha"].max(), rutas)   # al final: valida la huella
    return {
        "version": camila.VERSION_ESQUEMA,
        "juguete": False,
        "aviso": redactar_aviso(cifras),
        "modelo": f"{modelo} (semilla {RUN_ID})",
        "fecha_origen": origen.isoformat(),
        "horizonte": horizonte,
        "cuantiles": cuantiles,
        "rutas": lista,
    }


def exportar(cfg: dict, carpeta: Path) -> Path:
    """Escribe `carpeta/pronosticos.json` (UTF-8, `\\n`, sin escapes ni redondeo). Un error no deja archivo a medias."""
    carpeta = Path(carpeta)
    texto = json.dumps(construir(cfg), ensure_ascii=False, indent=INDENTACION, allow_nan=False) + "\n"
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / ARCHIVO
    destino.write_bytes(texto.encode("utf-8"))
    return destino
