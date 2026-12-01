"""Apoyo de los notebooks de M1 (CA-9): `01_m1_datos` (secciones 3-7) y `03_m1_operacion`.

Los notebooks no calculan nada (núcleo §5.10): cada celda llama a una función de este módulo. Las corridas escriben en
una carpeta temporal (nunca en `results/` versionado) y se comparan contra las salidas versionadas.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.comun.notebooks import _valor_set  # mismo formato que `config_notebook` (no duplicarlo)
from src.m1_demanda import eda, negocio, operacion
from src.viz import figs_m1_datos, figs_m1_operacion

# Qué tablas y figuras muestra cada sección de la plantilla común (núcleo §5.12); nombres de los archivos que escribe
# `eda.escribir_resultados` y `figs_m1_datos.generar`.
TABLAS_SECCION = {
    3: ["objetivo_por_ruta.csv", "transito_por_ruta_anio.csv"],
    4: ["perfil_semanal.csv", "perfil_mensual.csv", "tendencia_anual.csv", "descomposicion_resumen.csv",
        "clases_por_ruta_anio.csv", "efectos_calendario.csv"],
}
FIGURAS_SECCION = {
    3: ["m1_series_rutas.png", "m1_transito_origen.png"],
    4: ["m1_perfil_semanal.png", "m1_perfil_mensual.png", "m1_tendencia_anual.png", "m1_transito_mensual.png",
        "m1_clases_rutas.png"],
}
PREFIJO_DESCOMPOSICION = "m1_descomposicion_"
MAGNITUDES_CORREDOR = ("vehiculos", "conductores_servicio", "conductores")
# Al mostrar, las figuras se reducen a este ancho (px) para que el .ipynb pese poco; los PNG de results/ no se tocan.
ANCHO_IMAGEN = 700
COLORES_IMAGEN = 64  # colores de la paleta de las figuras mostradas
FIGURA_OPERACION = figs_m1_operacion.NOMBRE_EJEMPLO


def _temporal(carpeta: str | Path | None, prefijo: str) -> Path:
    c = Path(carpeta) if carpeta else Path(tempfile.mkdtemp(prefix=prefijo))
    c.mkdir(parents=True, exist_ok=True)
    return c


def referencia_eda(cfg: dict) -> Path:
    """Carpeta versionada de las secciones 3-7 (`salida.eda` de la config)."""
    return eda.ruta_en_raiz(cfg["salida"]["eda"])


def correr_eda(cfg: dict, carpeta: str | Path | None = None) -> Path:
    """Corre `m1-eda` con la config dada escribiendo en `carpeta` (temporal si no se da); devuelve la carpeta."""
    salida = _temporal(carpeta, "m1_eda_")
    c = copy.deepcopy(cfg)
    c["salida"]["eda"] = str(salida.resolve())
    eda.main(c)
    return salida


def figuras_eda(carpeta_eda: str | Path, carpeta: str | Path | None = None) -> Path:
    """Genera las figuras de las secciones 3-4 desde `carpeta_eda` en `carpeta` (temporal si no se da)."""
    salida = _temporal(carpeta, "m1_figuras_")
    figs_m1_datos.generar(carpeta_eda, salida)
    return salida


def imprimir_bloques(cfg: dict, bloques: list[str]) -> None:
    """Imprime solo los bloques pedidos de la config resuelta (YAML); avisa si falta alguno."""
    print("Configuración resuelta (solo los bloques que usa este notebook):")
    for b in bloques:
        if b in cfg:
            print(yaml.safe_dump({b: cfg[b]}, sort_keys=False, allow_unicode=True), end="")
        else:
            print(f"({b}: no está en esta config)")


# ------------------------------------------------------------------------------------------------ comparaciones

def _iguales(a: Path, b: Path) -> bool:
    if not b.exists():
        return False
    if a.suffix == ".json":
        return json.loads(a.read_text(encoding="utf-8")) == json.loads(b.read_text(encoding="utf-8"))
    leer = pd.read_parquet if a.suffix == ".parquet" else pd.read_csv
    x, y = leer(a), leer(b)
    return x.shape == y.shape and list(x.columns) == list(y.columns) and bool(
        np.all([np.allclose(x[c], y[c], equal_nan=True) if pd.api.types.is_numeric_dtype(x[c]) else (x[c].astype(str) == y[c].astype(str)).all()
                for c in x.columns]))


def comparar_carpetas(nuevo: str | Path, referencia: str | Path) -> pd.DataFrame:
    """Un renglón por archivo de `nuevo`: `igual` = existe en `referencia` con el mismo contenido (números con tolerancia)."""
    n, r = Path(nuevo), Path(referencia)
    filas = [{"archivo": a.name, "igual": _iguales(a, r / a.name)} for a in sorted(n.iterdir()) if a.is_file()]
    return pd.DataFrame(filas, columns=["archivo", "igual"])


def tabla_hipotesis(carpeta: str | Path) -> pd.DataFrame:
    """`hipotesis.json` como tabla: id, enunciado, resultado y veredicto."""
    datos = json.loads((Path(carpeta) / "hipotesis.json").read_text(encoding="utf-8"))
    return pd.DataFrame(datos)[["id", "enunciado", "resultado", "veredicto"]]


def tabla_implicaciones(carpeta: str | Path) -> pd.DataFrame:
    """`implicaciones.json` como tabla de dos columnas (clave, contenido)."""
    datos = json.loads((Path(carpeta) / "implicaciones.json").read_text(encoding="utf-8"))
    return pd.DataFrame([(k, json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v)
                         for k, v in datos.items()], columns=["clave", "contenido"])


def comparar_hipotesis(nuevo: str | Path, referencia: str | Path) -> pd.DataFrame:
    """Por hipótesis: ¿mismo id y mismo resultado en la corrida nueva y en la versionada? Muestra el veredicto versionado:
    `run.py m1-eda` deja `pendiente` y los veredictos los cierra `python -m src.m1_demanda.veredictos` (CA-10e), así que
    no se compara."""
    a = tabla_hipotesis(nuevo).set_index("id")
    b = tabla_hipotesis(referencia).set_index("id")
    ids = sorted(set(a.index) | set(b.index))
    filas = []
    for i in ids:
        en_ambas = i in a.index and i in b.index
        filas.append({"id": i, "en_ambas": en_ambas,
                      "mismo_resultado": en_ambas and a.loc[i, "resultado"] == b.loc[i, "resultado"],
                      "veredicto_versionado": b.loc[i, "veredicto"] if i in b.index else None})
    return pd.DataFrame(filas)


def _porcentaje(nuevo, ref) -> float:
    if nuevo is None or ref is None or ref == 0:
        return float("nan")
    return (nuevo - ref) / ref * 100.0


def cambio_resumen_operacion(nuevo: str | Path, referencia: str | Path) -> pd.DataFrame:
    """Compara dos `resumen.json` de operación: máximo diario por corredor, N* de semanas completas, multiplicadores
    de ocupación y ρ usada. Columnas: corredor, magnitud, referencia, nuevo, cambio_pct."""
    a = json.loads((Path(nuevo) / "resumen.json").read_text(encoding="utf-8"))
    b = json.loads((Path(referencia) / "resumen.json").read_text(encoding="utf-8"))
    filas = []

    def fila(corredor, magnitud, vn, vr):
        filas.append({"corredor": corredor, "magnitud": magnitud, "referencia": vr, "nuevo": vn,
                      "cambio_pct": _porcentaje(vn, vr)})

    for c, v in a["maximo_diario_por_corredor"].items():
        for m in MAGNITUDES_CORREDOR:
            fila(c, m, v[m], b["maximo_diario_por_corredor"][c][m])
    for c, v in a["nomina_semanal_por_corredor"].items():
        fila(c, "N* semanas completas", v["max_nomina_semanal_semanas_completas"],
             b["nomina_semanal_por_corredor"][c]["max_nomina_semanal_semanas_completas"])
    for r, m in a["calibracion"]["multiplicador_ocupacion"].items():
        fila(r, "multiplicador_ocupacion", m, b["calibracion"]["multiplicador_ocupacion"][r])
    fila("(global)", "ocupacion_usada", a["calibracion"]["ocupacion_usada"], b["calibracion"]["ocupacion_usada"])
    return pd.DataFrame(filas, columns=["corredor", "magnitud", "referencia", "nuevo", "cambio_pct"])


# --------------------------------------------------------------------------------------------------- operación

def referencia_operacion(cfg: dict) -> Path:
    """Carpeta versionada de la operación (`salida.carpeta` de la config)."""
    return eda.ruta_en_raiz(cfg["salida"]["carpeta"])


def correr_operacion(cfg: dict, carpeta: str | Path | None = None) -> Path:
    """Corre `m1-operacion` (su `main`) con la config dada escribiendo en `carpeta` (temporal si no se da)."""
    salida = _temporal(carpeta, "m1_operacion_")
    c = copy.deepcopy(cfg)
    c["salida"]["carpeta"] = str(salida.resolve())
    operacion.main(c)
    return salida


def figura_operacion(carpeta_operacion: str | Path) -> Path:
    """Figura de flota y conductores del ejemplo, escrita junto a la salida; devuelve la ruta del PNG."""
    carpeta = Path(carpeta_operacion)
    figs_m1_operacion.generar(carpeta, carpeta / "sin_negocio", carpeta / "figuras")
    return carpeta / "figuras" / FIGURA_OPERACION


# ------------------------------------------------------------------------------------------------------- negocio

def referencia_negocio(cfg: dict) -> Path:
    """Carpeta versionada del negocio (`salida.carpeta` de `configs/m1/negocio.yaml`)."""
    return eda.ruta_en_raiz(cfg["salida"]["carpeta"])


def correr_negocio(config: str | Path, cambios: dict | None = None, carpeta: str | Path | None = None) -> Path:
    """Corre `negocio.main` con `config` y `cambios` ({"a.b": valor}, como `--set`) escribiendo en `carpeta` (temporal
    si no se da; el `--set salida.carpeta` va al final y gana); devuelve la carpeta."""
    salida = _temporal(carpeta, "m1_negocio_")
    argv = ["--config", str(config)]
    for clave, valor in (cambios or {}).items():
        argv += ["--set", f"{clave}={_valor_set(valor)}"]
    argv += ["--set", f"salida.carpeta={salida.resolve()}"]
    with contextlib.redirect_stdout(io.StringIO()):  # su mensaje trae la ruta temporal, que no se imprime
        negocio.main(argv)
    return salida


def _resumen(carpeta: str | Path) -> dict:
    return json.loads((Path(carpeta) / "resumen.json").read_text(encoding="utf-8"))


def tabla_flota_negocio(carpeta: str | Path) -> pd.DataFrame:
    """Flota y conductores de los 30 días: máximo por corredor (y TOTAL) y N* de semanas completas, por variante
    (`punto` = pronóstico puntual, `q0.9` = cuantil). Columnas: variante, corredor, vehiculos, conductores, nomina_semanal."""
    filas = []
    for variante, t in _resumen(carpeta)["totales"].items():
        for corredor, v in t["por_corredor"].items():
            filas.append({"variante": variante, "corredor": corredor, "vehiculos": v["vehiculos_max"],
                          "conductores": v["conductores_max"], "nomina_semanal": v["nomina_semanal_max_semanas_completas"]})
        filas.append({"variante": variante, "corredor": "TOTAL", "vehiculos": t["vehiculos_total"],
                      "conductores": t["conductores_total"], "nomina_semanal": t["nomina_semanal_total"]})
    return pd.DataFrame(filas, columns=["variante", "corredor", "vehiculos", "conductores", "nomina_semanal"])


def tabla_temporada_negocio(carpeta: str | Path) -> pd.DataFrame:
    """Adicionales de la temporada alta frente a una semana normal, por variante y corredor (y TOTAL)."""
    filas = []
    for variante, por_corredor in _resumen(carpeta)["adicionales"].items():
        for corredor, v in por_corredor.items():
            filas.append({"variante": variante, "corredor": corredor, "vehiculos_adicionales": v["vehiculos"],
                          "conductores_adicionales": v["conductores_nomina_diaria"],
                          "nomina_semanal_adicional": v["nomina_semanal"]})
    return pd.DataFrame(filas, columns=["variante", "corredor", "vehiculos_adicionales", "conductores_adicionales",
                                        "nomina_semanal_adicional"])


def tabla_sensibilidad_negocio(carpeta: str | Path) -> pd.DataFrame:
    """`sensibilidad.csv` sin la fila base y con el cambio porcentual de vehículos y conductores frente a la base."""
    s = pd.read_csv(Path(carpeta) / "sensibilidad.csv")
    base = s[s["parametro"] == "base"].iloc[0]
    s = s[s["parametro"] != "base"].copy()
    s["vehiculos_cambio_pct"] = [_porcentaje(v, base["vehiculos_total"]) for v in s["vehiculos_total"]]
    s["conductores_cambio_pct"] = [_porcentaje(v, base["conductores_total"]) for v in s["conductores_total"]]
    return s.reset_index(drop=True)[["parametro", "variacion", "vehiculos_total", "conductores_total",
                                     "vehiculos_cambio_pct", "conductores_cambio_pct"]]


def cambio_negocio(nuevo: str | Path, referencia: str | Path) -> pd.DataFrame:
    """Totales de vehículos, conductores y N* (suma de corredores) por variante en dos corridas. Columnas: variante,
    magnitud, referencia, nuevo, cambio_pct."""
    a, b = _resumen(nuevo)["totales"], _resumen(referencia)["totales"]
    campos = {"vehiculos": "vehiculos_total", "conductores": "conductores_total", "nomina_semanal": "nomina_semanal_total"}
    filas = [{"variante": v, "magnitud": m, "referencia": b[v][c], "nuevo": a[v][c],
              "cambio_pct": _porcentaje(a[v][c], b[v][c])} for v in a for m, c in campos.items()]
    return pd.DataFrame(filas, columns=["variante", "magnitud", "referencia", "nuevo", "cambio_pct"])


def figuras_negocio(carpeta_negocio: str | Path, carpeta: str | Path | None = None) -> list[Path]:
    """Figuras de flota (30 días) y de sensibilidad desde `carpeta_negocio`, escritas en `carpeta` (temporal si no se da)."""
    salida = _temporal(carpeta, "m1_figuras_negocio_")
    return figs_m1_operacion.generar(Path(carpeta_negocio), Path(carpeta_negocio), salida)


# ---------------------------------------------------------------------------------------------------- mostrar

def mostrar_seccion(seccion: int, carpeta_eda: str | Path, carpeta_figuras: str | Path) -> None:
    """Muestra las tablas (de `carpeta_eda`) y figuras (de `carpeta_figuras`) de la sección 3 o 4; 5-7 tienen sus tablas."""
    from IPython.display import Image, display

    for nombre in TABLAS_SECCION.get(seccion, []):
        ruta = Path(carpeta_eda) / nombre
        if ruta.exists():
            print(nombre)
            display(pd.read_csv(ruta))
    figuras = [Path(carpeta_figuras) / n for n in FIGURAS_SECCION.get(seccion, [])]
    if seccion == 4:
        figuras += sorted(Path(carpeta_figuras).glob(PREFIJO_DESCOMPOSICION + "*.png"))
    for f in figuras:
        if f.exists():
            display(Image(data=_reducida(f), format="png", width=ANCHO_IMAGEN))


def _reducida(ruta: Path) -> bytes:
    """PNG de `ruta` redimensionado a `ANCHO_IMAGEN` de ancho (en memoria)."""
    from PIL import Image as PIL

    with PIL.open(ruta) as im:
        if im.width > ANCHO_IMAGEN:
            im = im.resize((ANCHO_IMAGEN, round(im.height * ANCHO_IMAGEN / im.width)), PIL.LANCZOS)
        im = im.convert("RGB").quantize(colors=COLORES_IMAGEN)  # paleta reducida: las figuras son planas
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def mostrar_tabla(tabla: pd.DataFrame) -> None:
    from IPython.display import display

    display(tabla)


def mostrar_imagen(ruta: str | Path, ancho: int = ANCHO_IMAGEN) -> None:
    from IPython.display import Image, display

    display(Image(data=_reducida(Path(ruta)), format="png", width=ancho))


def mostrar_imagenes(rutas: list[str | Path], ancho: int = ANCHO_IMAGEN) -> None:
    for ruta in rutas:
        mostrar_imagen(ruta, ancho)


__all__ = [
    "cambio_negocio", "cambio_resumen_operacion", "comparar_carpetas", "correr_negocio", "figuras_negocio",
    "referencia_negocio", "tabla_flota_negocio", "tabla_sensibilidad_negocio", "tabla_temporada_negocio", "comparar_hipotesis", "correr_eda", "correr_operacion",
    "figura_operacion", "figuras_eda", "imprimir_bloques", "mostrar_imagen", "mostrar_imagenes", "mostrar_seccion", "mostrar_tabla", "referencia_eda",
    "referencia_operacion", "tabla_hipotesis", "tabla_implicaciones",
]
