"""M1 — ventanas de entrada y objetivos de las redes (AN-3; spec de Andrés §3.3, R2–R5, B1, B2 y B5). Solo numpy y pandas.

Formulación (r = ruta, t = origen, L = ventana, h = 1..30, T = t + h, dow = día de la semana con lunes = 0):

    Escala (R2)       e = max(1, media de los OBSERVADOS de y_{t−L+1}, …, y_t)                              [pasajeros/día]
    Entrada (R3)      x_d = [ y_d / e, sin(2π·dow_d/7), cos(2π·dow_d/7), especial_d ],   d = t−L+1, …, t
                      especial_d = festivo ∨ puente ∨ semana_santa ∨ fin_de_anio
    Calendario (R5)   c_T = [ día de la semana one-hot (7), festivo, puente, semana_santa, jueves_viernes_santo,
                      fin_de_anio, vacaciones del municipio de origen si ya eran conocibles en t (si no, 0) ]
    Objetivos (R4)    y_T;  NaN (enmascarado) si T > fin o si el día no tiene registro
    Orígenes (B5)     entrenamiento: t = inicio + L − 1, …, fin − 1  (la ventana incluye el día del origen)
    Dispersión (B1)   k₀ = m² / (Var(y_t − y_{t−7})/2 − m)

Puntos donde podría haber fuga y qué prueba los descarta (`test_ventanas_m1.py` y `test_fuga_m1.py`):
- Un objetivo posterior a `fin` en el entrenamiento → la serie se corta en `fin` y además `objetivos` enmascara; prueba de caja
  blanca con y = número del día.
- Una entrada posterior a su origen, aunque esté dentro de train → prueba que altera todo lo posterior a un origen de train.
- Rellenar un hueco con un valor futuro → `rellenar_con_pasado` solo mira hacia atrás; prueba con un valor futuro distinto.
- Datos anteriores a `inicio` (regla 3 del núcleo §5.3) → la serie se corta en `inicio`; la misma prueba de caja blanca.
- Vacaciones que aún no estaban fijadas (regla 0.9) → se anulan comparando `_conocible_desde` con CADA origen. En TRAIN lo
  descarta `test_regla_0_9_en_train_cada_origen_anula_lo_que_aun_no_conocia` (auditor; `test_fuga_m1.py`, datos reales). Que
  el calendario es el de la referencia lo comprueba `test_mismo_calendario_que_la_regresion_de_referencia` (cuatro orígenes).
- Escala con datos futuros → sale solo de la ventana; el respaldo (B2) lo calcula `media_por_ruta` con datos <= fin.

Las funciones son puras: no leen archivos, no guardan estado y no alteran sus entradas.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from src.m1_demanda.referencia import (COLUMNA_MASCARA, COLUMNAS_CALENDARIO, COLUMNAS_SERIE, DIAS_SEMANA, PREFIJO_VACACIONES,
                                       SUFIJO_CONOCIBLE)

HORIZONTE = 30  # contrato del núcleo §5.3
N_VARIABLES_PASADO = 4  # y/escala, seno, coseno, especial
N_VARIABLES_CALENDARIO = DIAS_SEMANA + len(COLUMNAS_CALENDARIO) + 1  # 7 + 5 + vacaciones = 13
COLUMNAS_ESPECIAL = ("festivo", "puente", "semana_santa", "fin_de_anio")  # R3
ESCALA_MINIMA = 1.0  # pasajeros/día: evita dividir por 0 en una ventana de ceros
DESFASE_LUNES = 3  # 1970-01-01, el día 0 de datetime64, fue jueves (lunes = 0)
MINIMO_PARES = 2  # para una varianza con ddof = 1


# ================================================================================================= fechas y serie

def _dia(x: str | date | np.datetime64) -> np.datetime64:
    """Texto ISO, `date`, `Timestamp` o `datetime64` → `datetime64[D]` (sin hora)."""
    return np.datetime64(pd.Timestamp(x).date(), "D")


def _dias(n: int | np.ndarray) -> np.ndarray:
    """Número entero de días (escalar o arreglo) → `timedelta64[D]`, para sumarlo a una fecha."""
    return np.asarray(n, dtype="timedelta64[D]")


def _rango(primero: np.datetime64, ultimo: np.datetime64) -> np.ndarray:
    """Todos los días de `primero` a `ultimo`, ambos incluidos."""
    return np.arange(primero, ultimo + _dias(1))


def _columna_dia(columna: pd.Series) -> np.ndarray:
    """Columna de fechas en cualquier formato → arreglo `datetime64[D]`."""
    return pd.to_datetime(columna).to_numpy().astype("datetime64[D]")


def _exigir_columnas(df: pd.DataFrame, columnas: Sequence[str], que: str) -> None:
    """KeyError con las columnas que le faltan a `df`; `que` dice de qué tabla se trata."""
    faltan = [c for c in columnas if c not in df.columns]
    if faltan:
        raise KeyError(f"Faltan columnas en {que}: {faltan}")


def leer_serie(serie: pd.DataFrame) -> pd.DataFrame:
    """Copia con solo `ruta_id, fecha, pasajeros` (lista blanca, núcleo §5.3 regla 1); pasajeros float con NaN = sin registro.

    El arnés ya entrega los huecos como NaN. Si llega la serie cruda (con `sin_registro`, donde un hueco vale 0), se enmascara
    igual que en la referencia: la columna solo sirve para eso y nunca es una entrada. KeyError si falta una columna.
    """
    _exigir_columnas(serie, COLUMNAS_SERIE, "la serie")
    y = serie["pasajeros"].to_numpy(dtype=float, na_value=np.nan)
    if COLUMNA_MASCARA in serie.columns:
        y = np.where(serie[COLUMNA_MASCARA].to_numpy(dtype=bool), np.nan, y)
    return pd.DataFrame({"ruta_id": serie["ruta_id"].to_numpy(), "fecha": _columna_dia(serie["fecha"]), "pasajeros": y})


@dataclass(frozen=True)
class SerieDiaria:
    """Serie como matriz: `y[i, j]` = pasajeros de `rutas[i]` el día `inicio + j` (NaN = sin registro). `y`: (rutas, días)."""

    rutas: tuple[str, ...]
    inicio: np.datetime64
    y: np.ndarray


def _exigir_dias_completos(s: pd.DataFrame, dias: np.ndarray) -> None:
    """ValueError si una ruta repite un día o le falta la FECHA de alguno (un NaN sí es válido: es un día sin registro)."""
    if s.duplicated(["ruta_id", "fecha"]).any():
        raise ValueError("La serie tiene filas duplicadas (ruta_id, fecha)")
    for ruta, grupo in s.groupby("ruta_id", sort=True):
        if len(grupo) != len(dias):
            ausentes = np.setdiff1d(dias, _columna_dia(grupo["fecha"]))
            raise ValueError(f"La serie de {ruta} tiene {len(ausentes)} hueco(s) de fecha entre {dias[0]} y {dias[-1]}; el "
                             f"primero es {ausentes[0]}. Completa los días (sin registro = NaN) o cambia las fechas")


def serie_diaria(serie: pd.DataFrame, inicio: date, fin: date) -> SerieDiaria:
    """Matriz de la serie entre `inicio` y `fin`, ambos incluidos; lo demás se descarta ANTES de mirarlo (regla 3 y corte).

    Rutas en orden alfabético. ValueError si no quedan filas, si falta una fecha, si hay duplicados o si hay pasajeros
    negativos o infinitos en el intervalo.
    """
    desde, hasta = _dia(inicio), _dia(fin)
    s = leer_serie(serie)
    s = s[(s["fecha"] >= desde) & (s["fecha"] <= hasta)].sort_values(["ruta_id", "fecha"])
    if s.empty:
        raise ValueError(f"La serie no tiene datos entre {desde} y {hasta}")
    dias = _rango(desde, hasta)
    _exigir_dias_completos(s, dias)
    y = s["pasajeros"].to_numpy()
    if (y < 0).any() or np.isinf(y).any():
        raise ValueError("La serie tiene pasajeros negativos o infinitos: corrige la serie")
    rutas = tuple(str(r) for r in s["ruta_id"].unique())
    return SerieDiaria(rutas, desde, y.reshape(len(rutas), len(dias)))


def media_por_ruta(serie: pd.DataFrame, inicio: date, fin: date) -> dict[str, float]:
    """{ruta: media de los observados entre `inicio` y `fin`} (pasajeros/día): el respaldo de B2. ValueError si no hay."""
    diaria = serie_diaria(serie, inicio, fin)
    sin_datos = [r for r, y in zip(diaria.rutas, diaria.y) if np.isnan(y).all()]
    if sin_datos:
        raise ValueError(f"Sin ningún día observado entre {inicio} y {fin} en {sin_datos}")
    return {r: float(np.nanmean(y)) for r, y in zip(diaria.rutas, diaria.y)}


# ================================================================================================= escala y relleno (R2, R3)

def municipio_de_ruta(ruta: str) -> str:
    """Código DIVIPOLA del municipio de ORIGEN de `"<origen>-<destino>"` (núcleo §5.1). ValueError si no tiene esa forma."""
    partes = ruta.split("-")
    if len(partes) != 2 or not all(partes):
        raise ValueError(f"La ruta {ruta!r} no tiene la forma '<origen>-<destino>': corrige ruta_id (núcleo §5.1)")
    return partes[0]


def _escalas(y_ventanas: np.ndarray) -> np.ndarray:
    """e = max(1, media de observados) de cada ventana: (..., L) → (...). NaN si la ventana no tiene observados."""
    observado = ~np.isnan(y_ventanas)
    n = observado.sum(axis=-1)
    suma = np.where(observado, y_ventanas, 0.0).sum(axis=-1)
    return np.where(n > 0, np.maximum(ESCALA_MINIMA, suma / np.maximum(n, 1)), np.nan)


def escala_ventana(y_ventana: np.ndarray) -> float:
    """e = max(1, media de los observados de la ventana) (pasajeros/día); y_ventana: (L,).

    No ajusta ningún parámetro: solo usa la ventana, que termina en el origen. ValueError si todo es NaN (B2: el respaldo lo
    decide quien llama). Idea de escalar por ventana: DeepAR, Salinas et al. (2020) TODO(cita).
    """
    escala = float(_escalas(np.asarray(y_ventana, dtype=float)))
    if np.isnan(escala):
        raise ValueError("La ventana no tiene ningún día observado: pasa una escala de respaldo (media de train <= fin)")
    return escala


def rellenar_con_pasado(y_ventana: np.ndarray, escala: float | np.ndarray) -> np.ndarray:
    """Cada NaN toma el último observado ANTERIOR de su ventana; si no hay ninguno, la escala (R3).

    y_ventana: (..., L); escala: un número o (...). Nunca usa un valor posterior al hueco. Devuelve una copia.
    """
    y = np.asarray(y_ventana, dtype=float)
    observado = ~np.isnan(y)
    # posición del último observado hasta cada día; −1 = todavía ninguno
    ultimo = np.maximum.accumulate(np.where(observado, np.arange(y.shape[-1]), -1), axis=-1)
    copiado = np.take_along_axis(y, np.maximum(ultimo, 0), axis=-1)
    return np.where(ultimo >= 0, copiado, np.asarray(escala, dtype=float)[..., None])


# ================================================================================================= calendario (R3, R5)

@dataclass(frozen=True)
class TablaCalendario:
    """Calendario como arreglos ordenados por día. `comunes`: (días, 5), en el orden de `COLUMNAS_CALENDARIO`; `especial`:
    (días,); `vacaciones[municipio]`: (días,), con los nulos en 0; `conocible[municipio]`: (días,), con NaT = sin dato."""

    dias: np.ndarray
    comunes: np.ndarray
    especial: np.ndarray
    vacaciones: dict[str, np.ndarray]
    conocible: dict[str, np.ndarray]


def _columna_binaria(cal: pd.DataFrame, columna: str) -> np.ndarray:
    """Columna booleana → 0/1 en float; un nulo queda como NaN."""
    return cal[columna].to_numpy(dtype=float, na_value=np.nan)


def _vacaciones(cal: pd.DataFrame) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Por municipio: vacaciones (nulo = 0, sin receso, como en la referencia) y, si existe, su fecha `_conocible_desde`."""
    vacaciones, conocible = {}, {}
    for c in cal.columns:
        if not c.startswith(PREFIJO_VACACIONES):
            continue
        municipio = c.removeprefix(PREFIJO_VACACIONES).removesuffix(SUFIJO_CONOCIBLE)
        if c.endswith(SUFIJO_CONOCIBLE):
            conocible[municipio] = _columna_dia(cal[c])
        else:
            vacaciones[municipio] = np.nan_to_num(_columna_binaria(cal, c), nan=0.0)
    return vacaciones, conocible


def tabla_calendario(calendario: pd.DataFrame | TablaCalendario) -> TablaCalendario:
    """DataFrame del calendario (núcleo §5.2) → `TablaCalendario`; si ya lo es, la devuelve igual.

    KeyError si falta una columna; ValueError si hay una fecha repetida o un nulo fuera de las vacaciones.
    """
    if isinstance(calendario, TablaCalendario):
        return calendario
    _exigir_columnas(calendario, ["fecha", *COLUMNAS_CALENDARIO], "el calendario")
    dias = _columna_dia(calendario["fecha"])
    orden = np.argsort(dias, kind="stable")
    dias, cal = dias[orden], calendario.iloc[orden]
    if (dias[1:] == dias[:-1]).any():
        raise ValueError("El calendario tiene alguna fecha repetida")
    comunes = np.stack([_columna_binaria(cal, c) for c in COLUMNAS_CALENDARIO], axis=1)
    if np.isnan(comunes).any():
        raise ValueError(f"El calendario tiene nulos en alguna de {COLUMNAS_CALENDARIO}")
    especial = comunes[:, [COLUMNAS_CALENDARIO.index(c) for c in COLUMNAS_ESPECIAL]].max(axis=1)  # ∨ de 0/1 = máximo
    vacaciones, conocible = _vacaciones(cal)
    return TablaCalendario(dias, comunes, especial, vacaciones, conocible)


def _posiciones(tabla: TablaCalendario, dias: np.ndarray) -> np.ndarray:
    """Fila de `tabla` de cada día. ValueError si el calendario no cubre alguno."""
    posicion = np.minimum(np.searchsorted(tabla.dias, dias), len(tabla.dias) - 1)
    ausentes = dias[tabla.dias[posicion] != dias]
    if ausentes.size:
        raise ValueError(f"El calendario no cubre {len(np.unique(ausentes))} día(s); el primero es {ausentes.min()}. "
                         "Amplía calendario.parquet")
    return posicion


def _dia_semana(dias: np.ndarray) -> np.ndarray:
    """Día de la semana de `datetime64[D]`, lunes = 0, …, domingo = 6."""
    return (dias.astype(int) + DESFASE_LUNES) % DIAS_SEMANA


def _pasado(y: np.ndarray, dias: np.ndarray, tabla: TablaCalendario, escala: np.ndarray) -> np.ndarray:
    """x_d = [y_d/e, sin(2π·dow/7), cos(2π·dow/7), especial]: y y días (..., L), escala (...) → (..., L, 4)."""
    angulo = 2 * np.pi * _dia_semana(dias) / DIAS_SEMANA
    nivel = rellenar_con_pasado(y, escala) / np.asarray(escala)[..., None]
    return np.stack([nivel, np.sin(angulo), np.cos(angulo), tabla.especial[_posiciones(tabla, dias)]], axis=-1)


def variables_pasado(y_ventana: np.ndarray, fechas_ventana: Sequence[date], calendario: pd.DataFrame | TablaCalendario,
                     escala: float | None = None) -> np.ndarray:
    """Entrada del codificador (R3): y_ventana (L,) → (L, 4), con x_d = [y_d/e, sin, cos, especial_d].

    `escala` None → `escala_ventana` (ValueError si no hay observados); un número → se usa tal cual (respaldo B2). Los NaN se
    rellenan con `rellenar_con_pasado`.
    """
    y = np.asarray(y_ventana, dtype=float)
    e = escala_ventana(y) if escala is None else float(escala)
    return _pasado(y, np.array([_dia(f) for f in fechas_ventana]), tabla_calendario(calendario), np.array(e))


def _calendario_objetivo(dias: np.ndarray, origenes: np.ndarray, municipio: str, tabla: TablaCalendario) -> np.ndarray:
    """R5 para una ruta: días objetivo (N, H) y orígenes (N,) → (N, H, 13).

    Regla 0.9: la vacación vale 0 si su `_conocible_desde` es POSTERIOR al origen; un `_conocible_desde` nulo o ausente no
    anula (misma regla que `RegresionCalendario`). KeyError si el calendario no trae las vacaciones del municipio.
    """
    if municipio not in tabla.vacaciones:
        raise KeyError(f"Falta la columna {PREFIJO_VACACIONES}{municipio} en el calendario: agrégala para esa ruta")
    posicion = _posiciones(tabla, dias)
    vacacion = tabla.vacaciones[municipio][posicion]
    if municipio in tabla.conocible:
        aun_no_conocible = tabla.conocible[municipio][posicion] > origenes[:, None]  # NaT → False
        vacacion = np.where(aun_no_conocible, 0.0, vacacion)
    una_de_siete = np.eye(DIAS_SEMANA)[_dia_semana(dias)]
    return np.concatenate([una_de_siete, tabla.comunes[posicion], vacacion[..., None]], axis=-1)


def variables_calendario_objetivo(fechas_objetivo: Sequence[date], origen: date, municipio_origen: str,
                                  calendario: pd.DataFrame | TablaCalendario) -> np.ndarray:
    """Calendario conocible de cada día objetivo (R5): H fechas → (H, 13). Detalle y errores: `_calendario_objetivo`."""
    dias = np.array([_dia(f) for f in fechas_objetivo])[None, :]
    return _calendario_objetivo(dias, np.array([_dia(origen)]), municipio_origen, tabla_calendario(calendario))[0]


# ================================================================================================= objetivos y ejemplos (R4)

def objetivos(y: np.ndarray, fechas_objetivo: Sequence[date] | np.ndarray, fin: date) -> np.ndarray:
    """y_T con NaN donde T > fin (los NaN de `sin_registro` se conservan). y y fechas con la misma forma; copia."""
    dias = np.asarray(fechas_objetivo, dtype="datetime64[D]")
    return np.where(dias <= _dia(fin), np.asarray(y, dtype=float), np.nan)


def _ventanas(diaria: SerieDiaria, origenes: np.ndarray, ventana: int) -> tuple[np.ndarray, np.ndarray]:
    """Los L días que terminan en cada origen (incluido): y (rutas, orígenes, L) y sus días (orígenes, L)."""
    dias = origenes[:, None] + _dias(np.arange(1 - ventana, 1))
    return diaria.y[:, (dias - diaria.inicio).astype(int)], dias


def _objetivos(diaria: SerieDiaria, origenes: np.ndarray, fin: date) -> tuple[np.ndarray, np.ndarray]:
    """Los 30 días siguientes a cada origen: y (rutas, orígenes, 30), NaN si > fin o fuera de la serie, y sus días."""
    dias = origenes[:, None] + _dias(np.arange(1, HORIZONTE + 1))
    con_margen = np.pad(diaria.y, ((0, 0), (0, HORIZONTE)), constant_values=np.nan)
    return objetivos(con_margen[:, (dias - diaria.inicio).astype(int)], dias, fin), dias


def _entradas(diaria: SerieDiaria, tabla: TablaCalendario, origenes: np.ndarray, ventana: int,
              respaldo: np.ndarray) -> dict[str, np.ndarray]:
    """Entradas de todas las parejas (ruta, origen) con forma (rutas, orígenes, …); `respaldo` (rutas,), NaN = sin respaldo."""
    y, dias = _ventanas(diaria, origenes, ventana)
    escala = _escalas(y)
    escala = np.where(np.isnan(escala), np.maximum(ESCALA_MINIMA, respaldo)[:, None], escala)
    objetivo = origenes[:, None] + _dias(np.arange(1, HORIZONTE + 1))
    forma = (len(diaria.rutas), len(origenes))
    return {
        "pasado": _pasado(y, np.broadcast_to(dias, y.shape), tabla, escala),
        "calendario": np.stack([_calendario_objetivo(objetivo, origenes, municipio_de_ruta(r), tabla) for r in diaria.rutas]),
        "ruta": np.broadcast_to(np.arange(forma[0])[:, None], forma),
        "escala": escala,
        "origen": np.broadcast_to(origenes, forma),
    }


def _exigir_ventana(ventana: int) -> None:
    """ValueError si la ventana no es un entero >= 1."""
    if ventana < 1:
        raise ValueError(f"La ventana debe ser >= 1 y es {ventana}")


def ejemplos_entre(serie: pd.DataFrame, calendario: pd.DataFrame | TablaCalendario, ventana: int, inicio: date,
                   primer_origen: date, ultimo_origen: date, fin: date) -> dict[str, np.ndarray]:
    """Un ejemplo por (ruta, origen diario entre `primer_origen` y `ultimo_origen`), con objetivos <= `fin`.

    Devuelve arreglos de N ejemplos, por ruta y luego por origen: `pasado` (N, L, 4), `calendario` (N, 30, 13), `ruta` (N,),
    `escala` (N,), `origen` (N,) y `y` (N, 30), con NaN en los objetivos > fin o sin registro. Nada posterior a `fin` ni
    anterior a `inicio` llega a las entradas. Se DESCARTAN las ventanas sin observados y los ejemplos sin objetivos (B2).
    ValueError si la ventana no cabe o si no queda ningún ejemplo. Otros errores: `serie_diaria` y `tabla_calendario`.
    """
    _exigir_ventana(ventana)
    primero, ultimo = _dia(primer_origen), _dia(ultimo_origen)
    if not _dia(inicio) + _dias(ventana - 1) <= primero <= ultimo < _dia(fin):
        raise ValueError(f"Debe cumplirse inicio + ventana − 1 <= primer origen <= último origen < fin: ventana {ventana}, "
                         f"{inicio}, {primero}, {ultimo}, {fin}. Acorta la ventana o cambia las fechas")
    diaria = serie_diaria(serie, inicio, fin)
    origenes = _rango(primero, ultimo)
    y, _ = _objetivos(diaria, origenes, fin)
    sin_respaldo = np.full(len(diaria.rutas), np.nan)
    ejemplos = _entradas(diaria, tabla_calendario(calendario), origenes, ventana, sin_respaldo) | {"y": y}
    conservar = ~np.isnan(ejemplos["escala"]) & ~np.isnan(y).all(axis=-1)
    if not conservar.any():
        raise ValueError("No queda ningún ejemplo con ventana y objetivos observados")
    return {clave: arreglo[conservar] for clave, arreglo in ejemplos.items()}


def construir_ejemplos(serie: pd.DataFrame, calendario: pd.DataFrame | TablaCalendario, ventana: int, inicio: date,
                       fin: date) -> dict[str, np.ndarray]:
    """Ejemplos de ENTRENAMIENTO (R4, B5): orígenes de `inicio + L − 1` a `fin − 1` y objetivos <= fin (`ejemplos_entre`)."""
    _exigir_ventana(ventana)
    return ejemplos_entre(serie, calendario, ventana, inicio, _dia(inicio) + _dias(ventana - 1), _dia(fin) - _dias(1), fin)


def _exigir_origen_usable(serie: pd.DataFrame, ventana: int, inicio: date, origen: np.datetime64) -> None:
    """ValueError si el origen no tiene una ventana completa desde `inicio` o es posterior al último día de la serie."""
    primero, ultimo = _dia(inicio) + _dias(ventana - 1), _columna_dia(serie["fecha"]).max()
    if origen < primero:
        raise ValueError(f"El origen {origen} no tiene una ventana completa: el primero usable es {primero}")
    if origen > ultimo:
        raise ValueError(f"El origen {origen} es posterior al último día de la serie ({ultimo})")


def ejemplo_de_origen(serie: pd.DataFrame, calendario: pd.DataFrame | TablaCalendario, ventana: int, inicio: date, origen: date,
                      respaldo: Mapping[str, float] | None = None) -> dict[str, np.ndarray]:
    """Entradas de TODAS las rutas para un origen, sin `y`: las mismas claves y formas de `ejemplos_entre` (N = rutas).

    Solo mira datos <= origen. `respaldo` (B2) = {ruta: media de train <= fin}; se usa como escala, con mínimo 1, únicamente si
    la ventana de esa ruta no tiene observados. ValueError en ese caso si no hay respaldo, o si el origen no es usable.
    """
    _exigir_ventana(ventana)
    dia = _dia(origen)
    _exigir_origen_usable(serie, ventana, inicio, dia)
    diaria = serie_diaria(serie, inicio, dia)
    medias = np.array([np.nan if respaldo is None else respaldo[r] for r in diaria.rutas], dtype=float)
    ejemplo = _entradas(diaria, tabla_calendario(calendario), np.array([dia]), ventana, medias)
    if np.isnan(ejemplo["escala"]).any():
        raise ValueError(f"Alguna ruta no tiene ningún día observado en la ventana del origen {dia} y no hay respaldo")
    return {clave: arreglo[:, 0].copy() for clave, arreglo in ejemplo.items()}


# ================================================================================================= dispersión inicial (B1)

def dispersion_inicial(serie_ruta_hasta_fin: np.ndarray, k_maximo: float) -> float:
    """k₀ = m² / (Var(y_t − y_{t−7})/2 − m), recortada en `k_maximo` (pasajeros/día).

    Derivación: la binomial negativa tiene Var(y) = μ + μ²/k. Si y_t e y_{t−7} son INDEPENDIENTES y la media μ es la misma TODOS
    los días, Var(y_t − y_{t−7}) = 2·(μ + μ²/k); despejando, k = μ²/(Var(…)/2 − μ). Se estima μ con m = media de los observados
    (m² sustituye a μ²) y la varianza con ddof = 1 sobre los pares con ambos días observados. Cuando los supuestos fallan:
    - Estacionalidad semanal (misma media en t y t−7 pero distinta entre días): E[μ_t²] = m²·(1 + CV²) y k₀ → k/(1 + CV²), con CV
      el coeficiente de variación de las medias diarias. No basta con que μ_t = μ_{t−7}.
    - Cambios de nivel (simulados: ×1,5 a ×3): bajan k₀. Una tendencia lineal no suma varianza por sí sola (y_t − y_{t−7} se
      centra), pero m² < media de μ_t² y también la baja.
    - Autocorrelación positiva a 7 días: k₀ estima una dispersión CONDICIONAL a lo ocurrido ~7 días antes, mayor que la marginal.
    Simulaciones del verificador: `alucinaciones/evidencias/AN-3/mat_02_k0.txt`. θ es aprendible, pero con lr 1e-3 casi no se
    mueve: |k − k₀| <= 0,6 en 24 épocas de la MLP por defecto sin weight decay sobre θ (B8; `mat_03_escalado_perdida_l2.txt`,
    punto 7, wd=0). El valor inicial importa.

    serie_ruta_hasta_fin: (días,), diaria y contigua de una ruta, SOLO con datos <= fin; NaN = sin registro. Denominador <= 0
    (varianza no mayor que la de Poisson) → `k_maximo`. ValueError si hay menos de 2 pares o si m <= 0.
    """
    y = np.asarray(serie_ruta_hasta_fin, dtype=float)
    diferencias = y[DIAS_SEMANA:] - y[:-DIAS_SEMANA]
    diferencias = diferencias[~np.isnan(diferencias)]
    if diferencias.size < MINIMO_PARES:
        raise ValueError(f"Se necesitan al menos {MINIMO_PARES} pares (t, t − {DIAS_SEMANA}) observados y hay {diferencias.size}")
    media = float(np.nanmean(y))
    if media <= 0:
        raise ValueError(f"La media de train es {media}: la dispersión inicial no está definida")
    denominador = float(diferencias.var(ddof=1)) / 2 - media
    return float(k_maximo) if denominador <= 0 else min(float(k_maximo), media**2 / denominador)


def dispersion_por_ruta(serie: pd.DataFrame, inicio: date, fin: date, k_maximo: float) -> dict[str, float]:
    """{ruta: k₀} con los datos de `inicio` a `fin` (B1). El error de una ruta dice cuál es."""
    diaria = serie_diaria(serie, inicio, fin)
    k0 = {}
    for ruta, y in zip(diaria.rutas, diaria.y):
        try:
            k0[ruta] = dispersion_inicial(y, k_maximo)
        except ValueError as error:
            raise ValueError(f"{ruta}: {error}") from error
    return k0
