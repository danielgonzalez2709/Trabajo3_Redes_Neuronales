"""M1 — arnés de evaluación: partición, origen rodante y métricas (AN-1; núcleo §5.3; spec de Andrés §3.1).

Formulación (r = ruta, o = origen, h = 1..H, T = o + h; todo en pasajeros/día salvo MASE y cobertura, sin unidades):

    Partición    búsqueda: T <= fin_busqueda  <  validación: T <= fin_entrenamiento  <  prueba: T > fin_entrenamiento
    Máscara      y = NaN si `sin_registro` (no es demanda); los días `anomalo` sí se evalúan
    MAE          media |y − ŷ|
    RMSE         raíz(media (y − ŷ)²)
    escala_r     media |y_t − y_{t−7}| sobre los pares de TRAIN con ambos valores observados (nunca con prueba)
    MASE_r       MAE_r / escala_r;  MASE_TODAS = promedio simple de las MASE_r
    pinball_q    media max(q·e, (q − 1)·e), con e = y − q̂
    cobertura_q  fracción de días con y <= q̂ (unilateral; la ideal es q)

Puntos donde podría haber fuga y qué prueba los descarta (`tests/test_fuga_m1.py`):
- El modelo guarda toda la serie en `ajustar()` y `pronosticar(o)` podría mirar T > o → perturbación de los datos > o.
- Los parámetros podrían estimarse con datos > fin de train. Un parámetro fijo que los use lo detecta la perturbación con
  origen = fin de train; uno reestimado en cada origen con todo lo <= origen (rompe D2) ESCAPA a esa perturbación y lo detecta
  otra: alterar los días entre el fin de train y el origen que ya no entran en la ventana (`entre_train_y_la_ventana`).
- Evaluar un modelo entrenado hasta otra fecha (p. ej. el final en la validación) → el arnés impone el `fin` DECLARADO por el
  modelo (regla 6, A6): debe ser el de la fase de los orígenes, antes y después de `ajustar()`. No impone que sea verdad: un
  modelo que declare un `fin` y use otros datos pasa; eso lo buscan las perturbaciones anteriores.
- Columnas descriptivas como entrada (`anomalo`, `despachos`) → lista blanca `COLUMNAS_SERIE` y espía.
- Escala de MASE con datos evaluados → en `metricas`, `fin_escala` solo puede ser uno de los dos cortes de la partición, los
  orígenes deben ser exactamente los de su fase (A2) y es un error que algún objetivo sea <= `fin_escala`.

Las funciones son puras: solo `metricas_desde_archivo` y `main` leen archivos, y solo `main` escribe. Determinista. Sin red.
Referencias de MASE y de la pérdida pinball: TODO(cita) (pendientes de verificar en la bibliografía del blog).
"""

from __future__ import annotations

import argparse
import hashlib
import math
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd
import yaml
from numpy.typing import ArrayLike

from src.comun.config import apply_overrides, load_config
from src.comun.results import save_json
from src.m1_demanda.referencia import (COLUMNA_MASCARA, COLUMNAS_SERIE, DIAS_SEMANA, nombre_cuantil, rejilla_origenes,
                                       sha256_particion)

# Definiciones fijas de las métricas, no parámetros de ajuste: cambiarlas sería medir otra cosa, por eso no están en la config.
PERIODO_ESTACIONAL = DIAS_SEMANA  # m = 7 de la MASE: ingenuo estacional semanal (D4; núcleo §5.3)
DIAS_VENTANA_12M = 365  # ventana de `mase_12m`: los últimos 365 días de train (D4, A4)
CUANTILES = (0.5, 0.75, 0.9, 0.95)  # contrato del núcleo §5.3
TRAMOS = ((1, 7), (8, 14), (15, 30))  # tramos de horizonte del núcleo §5.3
COLUMNAS_FIJAS = ["origen", "ruta_id", "fecha", "h", "y", "punto"]  # contrato de salida, antes de los cuantiles
CLAVE_PRED = ["origen", "ruta_id", "h"]
CLAVE_SERIE = ["ruta_id", "fecha"]
TODAS = "TODAS"
TOTAL = "total"
PREFIJO_CUANTIL = "q"
PREFIJO_ARCHIVO = "pred_test_"
TOLERANCIA_Y = 1e-6  # pasajeros; y es entera, solo absorbe el paso a float
METRICAS_MASE = ("mase", "mase_12m")


# ================================================================================================= protocolo

class Pronosticador(Protocol):
    """Lo que debe ofrecer un modelo de M1 para que el arnés lo evalúe (núcleo §5.3)."""

    nombre: str
    fin: date  # último día objetivo usado para estimar parámetros y preprocesamiento (se admite pd.Timestamp sin hora)

    def ajustar(self, serie: pd.DataFrame, calendario: pd.DataFrame) -> None:
        """Estima los parámetros; `serie` trae solo `COLUMNAS_SERIE`, con NaN donde no hay registro."""

    def pronosticar(self, origen: date, horizonte: int, cuantiles: list[float]) -> pd.DataFrame:
        """Pronóstico con datos <= origen; columnas `ruta_id, fecha, h (1..horizonte), punto, q<cuantil>`."""


# ================================================================================================= fechas

def _fecha(x: str | date) -> date:
    """Texto ISO, `date` o `Timestamp` → `datetime.date`."""
    return pd.Timestamp(x).date()


def _columna_fecha(columna: pd.Series) -> pd.Series:
    """Columna de fechas en cualquier formato → columna de `datetime.date` (el tipo de los parquet del proyecto)."""
    return pd.to_datetime(columna).dt.date.astype(object)


def _exigir_columnas(df: pd.DataFrame, columnas: Sequence[str], que: str) -> None:
    """KeyError con las columnas que le faltan a `df`; `que` dice de qué tabla se trata."""
    faltan = [c for c in columnas if c not in df.columns]
    if faltan:
        raise KeyError(f"Faltan columnas en {que}: {faltan}")


# ================================================================================================= partición (D1)

@dataclass(frozen=True)
class Particion:
    """Partición temporal de M1 (D1). Un OBJETIVO de entrenamiento nunca cae en validación ni en prueba; las ENTRADAS de un
    origen pueden usar cualquier dato <= origen."""

    inicio_entrenamiento: date
    fin_busqueda: date
    fin_entrenamiento: date
    origenes_validacion: tuple[date, ...]
    origenes_prueba: tuple[date, ...]
    horizonte: int

    def huella(self) -> str:
        """SHA-256 de la partición de prueba, la misma función de las referencias (comparación justa, núcleo §6)."""
        return sha256_particion(self.inicio_entrenamiento, self.fin_entrenamiento, self.origenes_prueba)


def _origenes_validacion(ultimo: date, paso: int, fin_busqueda: date) -> tuple[date, ...]:
    """Orígenes cada `paso` días anclados en `ultimo`; el primero es el más antiguo con origen >= fin_busqueda.

    n = ⌊(ultimo − fin_busqueda) / paso⌋ + 1 (se deriva; no se escribe a mano).
    """
    if ultimo < fin_busqueda:
        raise ValueError(f"El último origen de validación ({ultimo}) es anterior a fin_busqueda ({fin_busqueda})")
    n = (ultimo - fin_busqueda).days // paso + 1
    return tuple(rejilla_origenes(ultimo, n, paso, fin_busqueda))


def construir_particion(cfg: dict) -> Particion:
    """Arma la `Particion` desde la config y valida que búsqueda < validación < prueba (ValueError si no)."""
    datos, par = cfg["datos"], cfg["particion"]
    inicio, fin_busqueda, fin = (_fecha(datos[c]) for c in ("inicio_entrenamiento", "fin_busqueda", "fin_entrenamiento"))
    val, pru, horizonte = par["validacion"], par["prueba"], int(par["horizonte"])
    if not inicio < fin_busqueda < fin:
        raise ValueError(f"Debe cumplirse inicio_entrenamiento < fin_busqueda < fin_entrenamiento: "
                         f"{inicio}, {fin_busqueda}, {fin}")
    if min(horizonte, int(val["paso_dias"]), int(pru["paso_dias"]), int(pru["n_origenes"])) < 1:
        raise ValueError("horizonte, paso_dias y n_origenes deben ser >= 1")
    ultimo_val = _fecha(val["ultimo_origen"])
    if ultimo_val + pd.Timedelta(days=horizonte) > fin:
        raise ValueError(f"El último objetivo de validación ({ultimo_val} + {horizonte} días) pasa de fin_entrenamiento ({fin})")
    return Particion(
        inicio_entrenamiento=inicio, fin_busqueda=fin_busqueda, fin_entrenamiento=fin,
        origenes_validacion=_origenes_validacion(ultimo_val, int(val["paso_dias"]), fin_busqueda),
        # rejilla_origenes falla si el primer origen de prueba queda antes de fin_entrenamiento
        origenes_prueba=tuple(rejilla_origenes(pru["ultimo_origen"], pru["n_origenes"], pru["paso_dias"], fin)),
        horizonte=horizonte,
    )


# ================================================================================================= máscara (D3)

def mascara_observada(serie: pd.DataFrame) -> pd.DataFrame:
    """Observado de cada día: y = pasajeros; y = NaN si `sin_registro` (vale 0 en la serie, pero no es demanda).

    Devuelve `ruta_id, fecha (date), y (float)`, con las filas de `serie` en su orden. Los días `anomalo` y los ceros reales
    se conservan. La máscara de un día solo depende de ese día. Errores: columna ausente (KeyError), (ruta, fecha) repetida o
    pasajeros nulos en un día con registro (ValueError).
    """
    _exigir_columnas(serie, [*COLUMNAS_SERIE, COLUMNA_MASCARA], "la serie")
    sin_registro = serie[COLUMNA_MASCARA].to_numpy(dtype=bool)
    y = serie["pasajeros"].to_numpy(dtype=float)
    if np.isnan(y[~sin_registro]).any():
        raise ValueError("Hay pasajeros nulos en días que no están marcados sin_registro: corrige la serie")
    observada = pd.DataFrame({"ruta_id": serie["ruta_id"].to_numpy(), "fecha": _columna_fecha(serie["fecha"]).to_numpy(),
                              "y": np.where(sin_registro, np.nan, y)})
    if observada.duplicated(CLAVE_SERIE).any():
        raise ValueError("La serie tiene filas duplicadas (ruta_id, fecha)")
    return observada


def _y_diaria_sin_huecos(observada_ruta: pd.DataFrame, ruta: str, desde: date, hasta: date) -> np.ndarray:
    """`y` diaria de una ruta de `desde` a `hasta` inclusive, sin saltos: así y[t − 7] es de verdad 7 días antes.

    Los NaN de `sin_registro` se conservan; una FECHA ausente es un error (no se confunde con un día sin registro).
    """
    eje = pd.date_range(desde, hasta, freq="D").date
    y = observada_ruta.set_index("fecha")["y"]
    ausentes = [f for f in eje if f not in y.index]
    if ausentes:
        raise ValueError(f"La serie de {ruta} tiene {len(ausentes)} hueco(s) de fecha entre {desde} y {hasta}; "
                         f"el primero es {ausentes[0]}")
    return y.reindex(eje).to_numpy(dtype=float)


# ================================================================================================= métricas elementales

def _pares_observados(y: ArrayLike, pronostico: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    """Pares (y, pronóstico) de los días observados (y no NaN). ValueError si las longitudes difieren, si no queda ningún
    día observado o si el pronóstico no es finito en un día observado (un NaN escondería el error de ese día)."""
    y, pronostico = np.asarray(y, dtype=float), np.asarray(pronostico, dtype=float)
    if y.ndim != 1 or y.shape != pronostico.shape:
        raise ValueError(f"y y pronóstico deben ser vectores de la misma longitud: {y.shape} y {pronostico.shape}")
    observado = ~np.isnan(y)
    if not observado.any():
        raise ValueError("No hay ningún día observado: la métrica no está definida")
    if not np.isfinite(pronostico[observado]).all():
        raise ValueError("El pronóstico no es finito (NaN o infinito) en algún día observado")
    return y[observado], pronostico[observado]


def mae(y: ArrayLike, yhat: ArrayLike) -> float:
    """MAE = media |y − ŷ|, error absoluto medio (pasajeros).

    y = observado y ŷ = pronóstico puntual del mismo día y ruta. NaN: un día con y NaN (sin registro) se ignora, también en el
    denominador. ValueError si las longitudes difieren, si no hay ningún día observado o si ŷ no es finito en un día
    observado. Definición: D5 de andres.md.
    """
    y, yhat = _pares_observados(y, yhat)
    return float(np.mean(np.abs(y - yhat)))


def rmse(y: ArrayLike, yhat: ArrayLike) -> float:
    """RMSE = raíz(media (y − ŷ)²), raíz del error cuadrático medio (pasajeros); castiga más los errores grandes que el MAE.

    y = observado y ŷ = pronóstico puntual del mismo día y ruta. NaN: un día con y NaN (sin registro) se ignora, también en el
    denominador. ValueError si las longitudes difieren, si no hay ningún día observado o si ŷ no es finito en un día
    observado. Definición: D5 de andres.md.
    """
    y, yhat = _pares_observados(y, yhat)
    return float(np.sqrt(np.mean((y - yhat) ** 2)))


def escala_mase(y_train: ArrayLike, m: int = PERIODO_ESTACIONAL) -> float:
    """escala = media |y_t − y_{t−m}| sobre los pares de `y_train` con ambos valores observados (pasajeros).

    Es el MAE, dentro de train, del ingenuo estacional de `m` días. `y_train` es una serie diaria CONTIGUA de una ruta; un
    par con algún NaN se descarta. ValueError si m < 1, si no hay pares o si la escala es 0. Referencia: TODO(cita).
    """
    if m < 1:
        raise ValueError(f"m debe ser >= 1 y es {m}")
    y_train = np.asarray(y_train, dtype=float)
    diferencias = np.abs(y_train[m:] - y_train[:-m])
    diferencias = diferencias[~np.isnan(diferencias)]
    if diferencias.size == 0:
        raise ValueError(f"No hay pares observados (t, t − {m}) en train: la escala de la MASE no está definida")
    escala = float(np.mean(diferencias))
    if escala == 0:
        raise ValueError(f"La escala de la MASE es 0 (train se repite exactamente cada {m} días): la MASE no está definida")
    return escala


def mase(y: ArrayLike, yhat: ArrayLike, escala: float) -> float:
    """MASE = MAE / escala, con escala = media |y_t − y_{t−7}| de TRAIN (`escala_mase`, pasajeros). Sin unidades.

    y = observado y ŷ = pronóstico puntual. MASE < 1: el MAE evaluado es menor que el del ingenuo de 7 días dentro de
    train. NaN: un día con y NaN se ignora. ValueError si la escala no es finita y positiva, si las longitudes difieren, si no
    hay ningún día observado o si ŷ no es finito en un día observado. Definición: D4 de andres.md; referencia: TODO(cita).
    """
    if not (math.isfinite(escala) and escala > 0):
        raise ValueError(f"La escala debe ser finita y positiva y es {escala}")
    return mae(y, yhat) / escala


def pinball(y: ArrayLike, qhat: ArrayLike, q: float) -> float:
    """pinball_q = media max(q·e, (q − 1)·e), con e = y − q̂ (pasajeros).

    Quedarse corto (e > 0) pesa q y pasarse (e < 0) pesa 1 − q: con q = 0,9 quedarse corto cuesta 9 veces más. Ignora los
    días con y NaN; ValueError si q no está en (0, 1). ORDEN: aquí (y, qhat); en `perdidas.pinball` es (qhat, y).
    Intercambiarlos no da error: equivale a usar 1 − q. Ante la duda, pasa los argumentos por nombre. Referencia: TODO(cita).
    """
    if not 0 < q < 1:
        raise ValueError(f"q debe estar en (0, 1) y es {q}")
    y, qhat = _pares_observados(y, qhat)
    e = y - qhat
    return float(np.mean(np.maximum(q * e, (q - 1) * e)))


def cobertura(y: ArrayLike, qhat: ArrayLike) -> float:
    """cobertura = media de 1[y <= q̂]: fracción de días observados con y <= q̂ (unilateral; entre 0 y 1, sin unidades).

    y = observado y q̂ = pronóstico del cuantil q; la cobertura ideal es q. El empate y = q̂ cuenta como cubierto. NaN: un día
    con y NaN se ignora, también en el denominador. ValueError si las longitudes difieren, si no hay ningún día observado o si
    q̂ no es finito en un día observado. Definición: D6 de andres.md.
    """
    y, qhat = _pares_observados(y, qhat)
    return float(np.mean(y <= qhat))


# ================================================================================================= contrato del pronóstico

def _columnas_cuantil(pred: pd.DataFrame) -> dict[float, str]:
    """{q: nombre de columna} de las columnas `q<número>`, de menor a mayor q."""
    columnas = {}
    for c in pred.columns:
        if str(c).startswith(PREFIJO_CUANTIL):
            try:
                columnas[float(c[len(PREFIJO_CUANTIL):])] = c
            except ValueError:
                continue  # otra columna que empieza por «q»
    return dict(sorted(columnas.items()))


def cuantiles_cruzados(pred: pd.DataFrame) -> int:
    """Número de FILAS con q_i > q_j para algún i < j (pares cualesquiera, no solo contiguos). Un empate no es cruce."""
    valores = pred[list(_columnas_cuantil(pred).values())].to_numpy(dtype=float)
    if valores.size == 0:
        return 0
    maximo_previo = np.fmax.accumulate(valores, axis=1)  # ignora NaN
    return int((valores < maximo_previo).any(axis=1).sum())


def _exigir_fechas_del_horizonte(pred: pd.DataFrame, horizonte: int) -> None:
    """ValueError si h no es un entero en 1..H o si fecha ≠ origen + h en alguna fila."""
    if not pred["h"].isin(range(1, horizonte + 1)).all():
        raise ValueError(f"h debe ser un entero en 1..{horizonte} (horizonte)")
    esperada = (pd.to_datetime(pred["origen"]) + pd.to_timedelta(pred["h"], unit="D")).dt.date
    if not (pred["fecha"] == esperada).all():
        raise ValueError("Hay filas con fecha distinta de origen + h")


def _exigir_filas_completas(pred: pd.DataFrame, rutas: set[str], horizonte: int) -> None:
    """Por cada origen, todas las `rutas` y h = 1..H exactamente una vez (supone ya validado h). Una fila ausente no puede
    mejorar la nota de un modelo: es un ValueError."""
    desconocidas = set(pred["ruta_id"]) - rutas
    if desconocidas:
        raise ValueError(f"El pronóstico trae ruta(s) que no están en la serie: {sorted(desconocidas)}")
    if pred.duplicated(CLAVE_PRED).any():
        raise ValueError("Hay filas duplicadas (origen, ruta_id, h)")
    esperadas = pred["origen"].nunique() * len(rutas) * horizonte
    if len(pred) != esperadas:
        raise ValueError(f"Faltan filas: hay {len(pred)} y se esperan {esperadas} (orígenes × rutas × horizonte)")


def _exigir_pronosticos_validos(pred: pd.DataFrame) -> None:
    """ValueError si el punto o algún cuantil no es finito o si hay cuantiles cruzados."""
    valores = pred[["punto", *_columnas_cuantil(pred).values()]].to_numpy(dtype=float)
    if not np.isfinite(valores).all():
        raise ValueError("El pronóstico tiene valores no finitos (NaN o infinito)")
    n_cruzados = cuantiles_cruzados(pred)
    if n_cruzados:
        raise ValueError(f"{n_cruzados} fila(s) con cuantiles cruzados (q_i > q_j con i < j)")


def _exigir_contrato(pred: pd.DataFrame, rutas: set[str], horizonte: int) -> None:
    """Contrato de `pred` (núcleo §5.3): fechas del horizonte, filas completas y pronósticos válidos."""
    _exigir_fechas_del_horizonte(pred, horizonte)
    _exigir_filas_completas(pred, rutas, horizonte)
    _exigir_pronosticos_validos(pred)


# ================================================================================================= origen rodante (D2)

def _entrada_de_ajustar(observada: pd.DataFrame) -> pd.DataFrame:
    """Lo único de la serie que ve un modelo (A1; núcleo §5.3, regla 1): `ruta_id, fecha, pasajeros`, con NaN en los días
    sin registro. Es una copia: el modelo no puede alterar los datos del llamador."""
    return observada.rename(columns={"y": "pasajeros"})[list(COLUMNAS_SERIE)].copy(deep=True)


def _unir_observado(pred: pd.DataFrame, observada: pd.DataFrame) -> pd.DataFrame:
    """Agrega a `pred` la `y` enmascarada de su (ruta, fecha). ValueError si un objetivo no está en la serie."""
    unido = pred.merge(observada, on=CLAVE_SERIE, how="left", validate="many_to_one", indicator=True)
    ausentes = unido[unido["_merge"] == "left_only"]
    if len(ausentes):
        raise ValueError(f"{len(ausentes)} objetivo(s) no están en la serie; el primero: "
                         f"{ausentes['ruta_id'].iloc[0]}, {ausentes['fecha'].iloc[0]}")
    return unido.drop(columns="_merge")


def _fase(origenes: Sequence[date], particion: Particion) -> tuple[str, str]:
    """Fase de los orígenes y atributo de `particion` con su fin de train (núcleo §5.3, regla 6):

        origen < fin_entrenamiento  → ("validación", "fin_busqueda")
        origen >= fin_entrenamiento → ("prueba", "fin_entrenamiento")

    ValueError si se mezclan fases. No exige la lista exacta de orígenes (eso lo hace `metricas`).
    """
    corte = particion.fin_entrenamiento
    n_validacion = sum(o < corte for o in origenes)
    if 0 < n_validacion < len(origenes):
        raise ValueError(f"Los orígenes mezclan fases: {n_validacion} de validación (< {corte}) y "
                         f"{len(origenes) - n_validacion} de prueba (>= {corte}). Evalúa cada fase por separado, con el "
                         "modelo entrenado para ella")
    return ("validación", "fin_busqueda") if n_validacion else ("prueba", "fin_entrenamiento")


def _exigir_origenes_desde_fin(origenes: Sequence[date], atributo: str, exigido: date) -> None:
    """ValueError si algún origen es anterior al fin de train: algunos de sus objetivos serían de entrenamiento."""
    primero = min(origenes)
    if primero < exigido:
        raise ValueError(f"El origen {primero} es anterior a fin = {exigido} (particion.{atributo}): parte de sus objetivos se "
                         f"usó para entrenar. Usa orígenes >= {exigido}")


def _exigir_fin_declarado(modelo: Pronosticador, fase: str, atributo: str, exigido: date, momento: str) -> None:
    """modelo.fin = fin de train de la fase, comparado por día (A6). ValueError si falta, si no es `date`/`Timestamp` (un
    entero o un texto no se adivinan) o si no coincide. Impone lo DECLARADO; no comprueba que sea verdad."""
    fin = getattr(modelo, "fin", None)
    if pd.isna(fin):
        raise ValueError(f"{modelo.nombre}: falta `fin`, el último día objetivo usado para estimar sus parámetros. "
                         f"Declara modelo.fin = {exigido} (date o Timestamp) y entrena hasta ahí")
    if not isinstance(fin, date):  # pd.Timestamp es subclase de date
        raise ValueError(f"{modelo.nombre}: `fin` debe ser date o Timestamp y es {fin!r}. Declara modelo.fin = {exigido}")
    if _fecha(fin) != exigido:
        raise ValueError(f"{modelo.nombre}: {momento} de ajustar() declara fin = {_fecha(fin)}, pero los orígenes son de {fase} "
                         f"y exigen fin = {exigido} (particion.{atributo}). Entrena con objetivos <= {exigido} o evalúa los "
                         "orígenes de la fase de este modelo")


def _ajustar_con_fin_verificado(modelo: Pronosticador, observada: pd.DataFrame, calendario: pd.DataFrame,
                                origenes: Sequence[date], particion: Particion) -> None:
    """Llama `ajustar()` UNA vez y exige `modelo.fin` antes y después: un modelo no puede cambiarlo al ajustarse."""
    fase, atributo = _fase(origenes, particion)
    exigido = getattr(particion, atributo)
    _exigir_origenes_desde_fin(origenes, atributo, exigido)
    _exigir_fin_declarado(modelo, fase, atributo, exigido, "antes")
    modelo.ajustar(_entrada_de_ajustar(observada), calendario.copy(deep=True))
    _exigir_fin_declarado(modelo, fase, atributo, exigido, "después")


def _pronosticar_origen(modelo: Pronosticador, origen: date, horizonte: int, cuantiles: Sequence[float]) -> pd.DataFrame:
    """Pronóstico de un origen con solo las columnas del contrato (todavía sin `y`)."""
    columnas = [nombre_cuantil(q) for q in cuantiles]
    pred = modelo.pronosticar(origen, horizonte, list(cuantiles))
    _exigir_columnas(pred, ["ruta_id", "fecha", "h", "punto", *columnas], "la salida de pronosticar()")
    pred = pred[["ruta_id", "fecha", "h", "punto", *columnas]].copy()
    return pred.assign(origen=[origen] * len(pred), fecha=_columna_fecha(pred["fecha"]))


def evaluar_origen_rodante(modelo: Pronosticador, serie: pd.DataFrame, calendario: pd.DataFrame,
                           origenes: Sequence[date], horizonte: int = 30, cuantiles: Sequence[float] = CUANTILES,
                           *, particion: Particion) -> pd.DataFrame:
    """Evaluación con origen rodante SIN reentrenar (D2): `ajustar()` una vez y `pronosticar()` en cada origen.

    `ajustar()` recibe copias de `ruta_id, fecha, pasajeros` (NaN donde `sin_registro`) y del calendario, con la serie
    completa: es el modelo quien corta por su `fin` y por el origen (contrato de `Pronosticador`). El arnés impone que el `fin`
    DECLARADO sea el de la fase de los orígenes según `particion` (regla 6), antes y después de `ajustar()`; que sea verdad lo
    busca `tests/test_fuga_m1.py` por perturbación. Devuelve `origen, ruta_id, fecha, h, y, punto, q…`, ordenado por
    (origen, ruta_id, h), con y = NaN donde `sin_registro`. ValueError/KeyError si la salida rompe el contrato.
    ValueError si falta `fin` o no coincide, si un origen es anterior a `fin` o si se mezclan validación y prueba.
    """
    origenes = [_fecha(o) for o in origenes]
    if not origenes or len(set(origenes)) != len(origenes):
        raise ValueError("Se necesita al menos uno y sin repetir: revisa los orígenes")
    observada = mascara_observada(serie)
    _ajustar_con_fin_verificado(modelo, observada, calendario, origenes, particion)
    pred = pd.concat([_pronosticar_origen(modelo, o, horizonte, cuantiles) for o in origenes], ignore_index=True)
    _exigir_contrato(pred, set(observada["ruta_id"]), horizonte)
    pred = _unir_observado(pred, observada).sort_values(CLAVE_PRED, ignore_index=True)
    return pred[[*COLUMNAS_FIJAS, *(nombre_cuantil(q) for q in cuantiles)]]


# ================================================================================================= escalas por ruta (D4)

def escalas_por_ruta(serie: pd.DataFrame, particion: Particion,
                     fin_escala: date | None = None) -> dict[str, dict[str, float]]:
    """Escalas de la MASE por ruta, SOLO con train: {ruta: {"mase": …, "mase_12m": …}} (pasajeros).

    - `mase`: pares desde `inicio_entrenamiento` hasta `fin_escala`.
    - `mase_12m`: ventana cerrada, los dos valores del par dentro de los últimos 365 días hasta `fin_escala` (A4: hasta
      365 − 7 = 358 pares).
    `fin_escala` (A2): por defecto `fin_entrenamiento` (prueba); `fin_busqueda` para la validación. ValueError si sale de
    (inicio_entrenamiento, fin_entrenamiento], si hay un hueco de fecha o menos de 365 días de train.
    """
    fin = _fecha(fin_escala) if fin_escala is not None else particion.fin_entrenamiento
    inicio = particion.inicio_entrenamiento
    if not inicio < fin <= particion.fin_entrenamiento:
        raise ValueError(f"fin_escala ({fin}) debe estar en ({inicio}, {particion.fin_entrenamiento}]: la escala es de train")
    if (fin - inicio).days + 1 < DIAS_VENTANA_12M:
        raise ValueError(f"mase_12m necesita {DIAS_VENTANA_12M} días de train entre {inicio} y {fin}")
    escalas = {}
    for ruta, grupo in mascara_observada(serie).groupby("ruta_id", sort=True):
        y_train = _y_diaria_sin_huecos(grupo, ruta, inicio, fin)
        escalas[ruta] = {"mase": escala_mase(y_train), "mase_12m": escala_mase(y_train[-DIAS_VENTANA_12M:])}
    return escalas


# ================================================================================================= tabla de métricas (D5)

def _exigir_tramos_cubren_horizonte(tramos: Sequence[Sequence[int]], horizonte: int) -> None:
    """ValueError si los tramos (a, b), con extremos incluidos, no recorren 1..H una sola vez y en orden."""
    dias = [h for a, b in tramos for h in range(a, b + 1)]
    if dias != list(range(1, horizonte + 1)):
        raise ValueError(f"Los tramos {tramos} deben cubrir 1..{horizonte} una sola vez y en orden")


def _agrupaciones(h: pd.Series, tramos: Sequence[Sequence[int]], horizonte: int) -> list[tuple[str, str, np.ndarray]]:
    """(agrupacion, valor_agrupacion, filas) en el orden de la tabla: total, tramos y día a día."""
    grupos = [(TOTAL, TOTAL, np.ones(len(h), dtype=bool))]
    grupos += [("tramo", f"{a}-{b}", h.between(a, b).to_numpy()) for a, b in tramos]
    grupos += [("h", str(d), (h == d).to_numpy()) for d in range(1, horizonte + 1)]
    return grupos


def _metricas_filas(filas: pd.DataFrame) -> dict[str, float]:
    """MAE, RMSE y, por cuantil, pinball y cobertura de un grupo de filas JUNTAS. Todo NaN si no hay días observados."""
    cuantiles = _columnas_cuantil(filas)
    if filas["y"].notna().sum() == 0:
        return {m: math.nan for m in _nombres_metricas(cuantiles) if m not in METRICAS_MASE}
    y = filas["y"].to_numpy(dtype=float)
    valores = {"mae": mae(y, filas["punto"]), "rmse": rmse(y, filas["punto"])}
    valores |= {f"pinball_{c}": pinball(y, filas[c], q) for q, c in cuantiles.items()}
    valores |= {f"cobertura_{c}": cobertura(y, filas[c]) for c in cuantiles.values()}
    return valores


def _nombres_metricas(cuantiles: dict[float, str]) -> list[str]:
    """Orden de las métricas en la tabla."""
    return ["mae", "rmse", *METRICAS_MASE, *(f"pinball_{c}" for c in cuantiles.values()),
            *(f"cobertura_{c}" for c in cuantiles.values())]


def _mase_por_ruta(filas: pd.DataFrame, escala: dict[str, float]) -> dict[str, float]:
    """MASE y MASE_12m de las filas de UNA ruta (NaN si no hay días observados)."""
    if filas["y"].notna().sum() == 0:
        return {m: math.nan for m in METRICAS_MASE}
    return {m: mase(filas["y"], filas["punto"], escala[m]) for m in METRICAS_MASE}


def _metricas_grupo(filas: pd.DataFrame, escalas: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
    """{ruta o "TODAS": {métrica: valor}} de una agrupación. TODAS: filas juntas, salvo MASE = promedio simple de las MASE
    por ruta (D5); si alguna ruta no tiene días observados, la MASE de TODAS es NaN (no se promedian menos rutas)."""
    tabla = {}
    for ruta, escala in escalas.items():
        de_ruta = filas[filas["ruta_id"] == ruta]
        tabla[ruta] = _metricas_filas(de_ruta) | _mase_por_ruta(de_ruta, escala)
    promedio = {m: float(np.mean([tabla[r][m] for r in escalas])) for m in METRICAS_MASE}
    return tabla | {TODAS: _metricas_filas(filas) | promedio}


def _corte_de_escala(particion: Particion, fin_escala: date | None) -> date:
    """Último día de train de la escala de la MASE (A2): `fin_entrenamiento` (defecto; prueba) o `fin_busqueda` (validación).
    Cualquier otra fecha es un ValueError: un corte intermedio mezclaría validación en la escala."""
    if fin_escala is None:
        return particion.fin_entrenamiento
    fin = _fecha(fin_escala)
    if fin not in (particion.fin_entrenamiento, particion.fin_busqueda):
        raise ValueError(f"fin_escala debe ser fin_entrenamiento ({particion.fin_entrenamiento}) o fin_busqueda "
                         f"({particion.fin_busqueda}) y es {fin}")
    return fin


def _exigir_origenes_de_la_fase(pred: pd.DataFrame, particion: Particion, fin: date) -> None:
    """Los orígenes de `pred` son exactamente los de la fase del corte `fin` (D1, A2): validación con `fin_busqueda`, prueba
    con `fin_entrenamiento`. ValueError que dice cuáles sobran y cuáles faltan (comparación justa, núcleo §6)."""
    de_prueba = fin == particion.fin_entrenamiento
    fase, esperados = ("prueba", particion.origenes_prueba) if de_prueba else ("validación", particion.origenes_validacion)
    presentes = set(pred["origen"])
    sobran = [str(o) for o in sorted(presentes - set(esperados))]
    faltan = [str(o) for o in sorted(set(esperados) - presentes)]
    if sobran or faltan:
        raise ValueError(f"Los orígenes del pronóstico no son exactamente los {len(esperados)} orígenes de {fase} de la "
                         f"partición: sobran {sobran} y faltan {faltan}")


def _columnas_del_contrato(pred: pd.DataFrame) -> pd.DataFrame:
    """Copia de `pred` con solo las columnas del contrato y las fechas como `date`. KeyError si falta una columna fija."""
    _exigir_columnas(pred, COLUMNAS_FIJAS, "el pronóstico")
    columnas = [*COLUMNAS_FIJAS, *_columnas_cuantil(pred).values()]
    return pred[columnas].assign(origen=_columna_fecha(pred["origen"]), fecha=_columna_fecha(pred["fecha"]))


def _reemplazar_y_por_la_enmascarada(pred: pd.DataFrame, observada: pd.DataFrame) -> pd.DataFrame:
    """Cambia la `y` de `pred` por la de la serie (NaN donde no hay registro). ValueError si en un día con registro no
    coinciden: se estaría evaluando contra otros datos."""
    unido = _unir_observado(pred.rename(columns={"y": "y_pred"}), observada)
    diferencia = (unido["y_pred"] - unido["y"])[unido["y"].notna()].abs()
    if not (diferencia <= TOLERANCIA_Y).all():  # un NaN en y_pred también es diferencia
        raise ValueError("La y del pronóstico no coincide con la serie en algún día con registro")
    return unido.drop(columns="y_pred")


def _validar_y_enmascarar(pred: pd.DataFrame, observada: pd.DataFrame, particion: Particion, fin: date) -> pd.DataFrame:
    """Filas listas para medir: cumplen el contrato, sus objetivos son > `fin`, sus orígenes son los de la fase y su `y` es la
    enmascarada de la serie."""
    pred = _columnas_del_contrato(pred)
    _exigir_contrato(pred, set(observada["ruta_id"]), particion.horizonte)
    if pred["fecha"].min() <= fin:
        raise ValueError(f"Hay objetivos desde {pred['fecha'].min()}, <= fin_escala ({fin}): la escala de la MASE usaría "
                         "días evaluados. Para la validación pasa fin_escala=particion.fin_busqueda")
    _exigir_origenes_de_la_fase(pred, particion, fin)
    return _reemplazar_y_por_la_enmascarada(pred, observada)


def metricas(pred: pd.DataFrame, serie: pd.DataFrame, particion: Particion, fin_escala: date | None = None, *,
             tramos: Sequence[Sequence[int]] = TRAMOS) -> pd.DataFrame:
    """Tabla de métricas de un modelo (D4–D6): `ruta_id, agrupacion, valor_agrupacion, metrica, valor, n_dias`.

    Por ruta y "TODAS"; agrupación "total", "tramo" ("1-7", …) y "h" ("1", …). `n_dias` = número de PARES (origen, fecha)
    observados del grupo: un mismo día cuenta una vez por cada origen que lo pronostica. Un grupo sin observados da valor NaN y
    n_dias 0. La máscara sale de `serie`, no de `pred`. `fin_escala` (A2) dice la fase y solo admite dos valores:
    `fin_entrenamiento` (defecto) exige exactamente los orígenes de prueba y `fin_busqueda` exactamente los de validación;
    cualquier otra combinación es un ValueError.
    """
    fin = _corte_de_escala(particion, fin_escala)
    _exigir_tramos_cubren_horizonte(tramos, particion.horizonte)
    filas = _validar_y_enmascarar(pred, mascara_observada(serie), particion, fin)
    escalas = escalas_por_ruta(serie, particion, fin)
    nombres = _nombres_metricas(_columnas_cuantil(filas))
    registros = []
    for agrupacion, etiqueta, mascara in _agrupaciones(filas["h"], tramos, particion.horizonte):
        del_grupo = filas[mascara]
        n_dias = del_grupo[del_grupo["y"].notna()].groupby("ruta_id").size()
        for ruta, valores in _metricas_grupo(del_grupo, escalas).items():
            n = int(n_dias.sum() if ruta == TODAS else n_dias.get(ruta, 0))
            registros += [(ruta, agrupacion, etiqueta, m, valores[m], n) for m in nombres]
    tabla = pd.DataFrame(registros, columns=["ruta_id", "agrupacion", "valor_agrupacion", "metrica", "valor", "n_dias"])
    orden_rutas = {r: i for i, r in enumerate([*escalas, TODAS])}
    return tabla.sort_values("ruta_id", key=lambda c: c.map(orden_rutas), kind="stable", ignore_index=True)


def metricas_desde_archivo(ruta_parquet: str | Path, serie: pd.DataFrame, particion: Particion, *,
                           tramos: Sequence[Sequence[int]] = TRAMOS) -> pd.DataFrame:
    """Tabla de `metricas` de un `pred_test_<modelo>.parquet` ya escrito, con la columna `modelo` delante.

    Evalúa la prueba, así que `metricas` exige exactamente los orígenes de prueba de la partición. Solo lee el archivo.
    ValueError si el nombre no es `pred_test_<modelo>.parquet`.
    """
    ruta = Path(ruta_parquet)
    modelo = ruta.stem.removeprefix(PREFIJO_ARCHIVO)
    if modelo == ruta.stem or not modelo:
        raise ValueError(f"El archivo debe llamarse {PREFIJO_ARCHIVO}<modelo>.parquet y es {ruta.name}")
    tabla = metricas(pd.read_parquet(ruta), serie, particion, tramos=tramos)
    tabla.insert(0, "modelo", modelo)
    return tabla


# ================================================================================================= dispersión (D7, A3)

def _dispersion_ruta(y: np.ndarray, ruta: str) -> dict:
    """Razones varianza/media de una ruta (ver `diagnostico_dispersion`); `y` diaria contigua con NaN."""
    observados = y[~np.isnan(y)]
    residuos = y[PERIODO_ESTACIONAL:] - y[:-PERIODO_ESTACIONAL]
    residuos = residuos[~np.isnan(residuos)]
    if observados.size < 2 or residuos.size < 2:
        raise ValueError(f"{ruta}: se necesitan al menos 2 días y 2 pares (t, t − {PERIODO_ESTACIONAL}) observados en train")
    media, varianza, varianza_residuos = observados.mean(), observados.var(ddof=1), residuos.var(ddof=1)
    if media <= 0:
        raise ValueError(f"{ruta}: la media de train es {media}; la razón varianza/media no está definida")
    return {"ruta_id": ruta, "n_dias": int(observados.size), "media": float(media), "varianza": float(varianza),
            "razon_cruda": float(varianza / media), "n_pares": int(residuos.size),
            "varianza_residuos": float(varianza_residuos), "razon_residuos": float(varianza_residuos / (2 * media))}


def diagnostico_dispersion(serie: pd.DataFrame, particion: Particion) -> pd.DataFrame:
    """Dispersión por ruta en train (inicio_entrenamiento..fin_entrenamiento), evidencia para Poisson frente a binomial
    negativa (D7). En una Poisson la varianza es igual a la media, así que la razón ideal es 1.

    (a) razon_cruda    = Var(y_t) / media(y_t). Mezcla el ruido del conteo con la estacionalidad y la tendencia.
    (b) razon_residuos = Var(y_t − y_{t−7}) / (2·media(y_t)), sobre los pares observados (residuos del ingenuo de 7 días).

    Por qué el 2: Var(y_t − y_{t−7}) = Var(y_t) + Var(y_{t−7}) − 2·Cov(y_t, y_{t−7}). Con dos Poisson INDEPENDIENTES de la
    MISMA media μ es μ + μ − 0 = 2μ. Es una APROXIMACIÓN: la autocorrelación positiva que no venga de la media baja la razón;
    los cambios de media entre semanas (festivos, tendencia no lineal, cambio de régimen) la suben (una tendencia LINEAL no:
    solo le suma una constante a y_t − y_{t−7} y su varianza no cambia); y se usa una sola media por ruta aunque la del día
    varíe. Varianzas muestrales con ddof = 1. ValueError si faltan datos o la media es 0.
    """
    filas = [_dispersion_ruta(_y_diaria_sin_huecos(g, r, particion.inicio_entrenamiento, particion.fin_entrenamiento), r)
             for r, g in mascara_observada(serie).groupby("ruta_id", sort=True)]
    return pd.DataFrame(filas)


# ================================================================================================= main

def _sin_nan(obj: object) -> object:
    """NaN → None de forma recursiva (JSON no admite NaN)."""
    if isinstance(obj, dict):
        return {k: _sin_nan(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sin_nan(v) for v in obj]
    return None if isinstance(obj, float) and math.isnan(obj) else obj


def _resumen_modelo(tabla: pd.DataFrame) -> dict:
    """{"TODAS": {métrica: valor}, "por_ruta": {ruta: {métrica: valor}}} de la agrupación "total"."""
    total = tabla[tabla["agrupacion"] == TOTAL]
    por_ruta = {r: dict(zip(g["metrica"], g["valor"])) for r, g in total.groupby("ruta_id", sort=False)}
    return {TODAS: por_ruta.pop(TODAS), "por_ruta": por_ruta}


def _particion_json(particion: Particion) -> dict:
    """Contenido de `particion.json`: fechas ISO de la partición y su huella."""
    return {
        "inicio_entrenamiento": str(particion.inicio_entrenamiento),
        "fin_busqueda": str(particion.fin_busqueda),
        "fin_entrenamiento": str(particion.fin_entrenamiento),
        "horizonte": particion.horizonte,
        "origenes_validacion": [str(o) for o in particion.origenes_validacion],
        "origenes_prueba": [str(o) for o in particion.origenes_prueba],
        "huella": particion.huella(),
    }


def _tablas_por_modelo(cfg: dict, serie: pd.DataFrame, particion: Particion) -> dict[str, pd.DataFrame]:
    """Métricas de cada archivo de `predicciones`; exige los cuantiles de la config y un solo archivo por modelo."""
    esperados = {f"pinball_{nombre_cuantil(float(q))}" for q in cfg["cuantiles"]}
    tablas: dict[str, pd.DataFrame] = {}
    for ruta in cfg["predicciones"]:
        tabla = metricas_desde_archivo(ruta, serie, particion, tramos=cfg["horizontes"]["tramos"])
        modelo = tabla["modelo"].iloc[0]
        if modelo in tablas:
            raise ValueError(f"Modelo repetido en predicciones: {modelo}")
        if {m for m in tabla["metrica"] if m.startswith("pinball_")} != esperados:
            raise ValueError(f"{ruta} no trae exactamente los cuantiles de la config: {cfg['cuantiles']}")
        tablas[modelo] = tabla
    return tablas


def main(cfg: dict) -> int:
    """Lee los `pred_test_*` de la config (nunca los escribe) y escribe las métricas, la partición y la dispersión.

    Los archivos de salida son deterministas: el tiempo solo se imprime.
    """
    inicio = time.perf_counter()
    print(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True, explicit_start=True, explicit_end=True), end="")
    serie = pd.read_parquet(cfg["datos"]["diaria"])
    particion = construir_particion(cfg)
    tablas = _tablas_por_modelo(cfg, serie, particion)
    dispersion = diagnostico_dispersion(serie, particion)
    carpeta = Path(cfg["salida"]["carpeta"])
    carpeta.mkdir(parents=True, exist_ok=True)
    for modelo, tabla in tablas.items():
        tabla.to_parquet(carpeta / f"metricas_{modelo}.parquet", index=False)
    evidencia = {"particion_sha256": particion.huella(),
                 "demanda_diaria_sha256": hashlib.sha256(Path(cfg["datos"]["diaria"]).read_bytes()).hexdigest()}
    resumen = {"modelos": {m: _resumen_modelo(t) for m, t in tablas.items()},
               "escalas_mase": escalas_por_ruta(serie, particion), "evidencia": evidencia}
    save_json(carpeta / "metricas_resumen.json", _sin_nan(resumen))
    save_json(carpeta / "particion.json", _particion_json(particion))
    save_json(carpeta / "dispersion.json", _sin_nan({"rutas": dispersion.to_dict(orient="records"), "evidencia": evidencia}))
    print(pd.DataFrame({m: r[TODAS] for m, r in resumen["modelos"].items()}).to_string())
    print(dispersion.to_string(index=False))
    print(f"Tiempo total: {time.perf_counter() - inicio:.2f} s")
    return 0


def _cli(argv: list[str] | None = None) -> int:
    """Línea de comandos: `--config` y `--set clave.subclave=valor` (repetible)."""
    ap = argparse.ArgumentParser(description="M1: arnés de evaluación (AN-1)")
    ap.add_argument("--config", required=True)
    ap.add_argument("--set", dest="overrides", action="append", default=[], metavar="CLAVE.SUBCLAVE=VALOR")
    a = ap.parse_args(argv)
    return main(apply_overrides(load_config(a.config), a.overrides))


if __name__ == "__main__":
    raise SystemExit(_cli())
