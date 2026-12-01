"""Notebooks como capa delgada sobre src/ (núcleo §5.10).

- Fuente: `notebooks/NN_nombre.py` en formato *percent* de Jupytext (celdas `# %%`).
- `python run.py notebooks` convierte cada fuente a `.ipynb` y la ejecuta (modo demo); el `.ipynb` con salidas se versiona.
- `correr_demo` (celdas de `00_sustentacion`, una por módulo): ejecuta un subcomando de `run.py` en otro proceso.
  Recibe `cfg["demos"][nombre] = {subcomando, config, requiere?, salida_temporal?}`.
- Primera celda de código = parámetros (`CONFIG`, `SET`); la segunda llama a `config_notebook(CONFIG, SET)`, que usa el
  mismo cargador del CLI (una clave inexistente es un error) e imprime la config resuelta.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import yaml

from src.comun.config import apply_overrides, load_config

CARPETA = Path("notebooks")
TIEMPO_MAX_CELDA_S = 600


def config_notebook(config: str | Path, cambios: dict | None = None, imprimir: bool = True) -> dict:
    """Carga `config` y aplica `cambios` ({"a.b": valor}) como si fueran `--set a.b=valor`."""
    overrides = [f"{clave}={_valor_set(valor)}" for clave, valor in (cambios or {}).items()]
    cfg = apply_overrides(load_config(config), overrides)
    if imprimir:
        print("Configuración final resuelta:")
        print(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), end="")
    return cfg


def _valor_set(valor) -> str:
    return yaml.safe_dump(valor, default_flow_style=True).strip().removesuffix("...").strip()


def _faltantes(demo: dict) -> list[str]:
    return [r for r in [demo["config"], *demo.get("requiere", [])] if not Path(r).is_file()]


def _argumentos(demo: dict, cambios: dict, salida_temporal: str | None) -> list[str]:
    args = [demo["subcomando"], "--config", demo["config"]]
    sets = dict(cambios)
    destino = demo.get("salida_temporal")
    if destino and salida_temporal:
        # Una clave (texto) va a la carpeta temporal; un dict {clave: subcarpeta} manda cada clave a su subcarpeta (M1
        # exige que resultados y modelos terminen en `_demo`). Un cambio del usuario sobre la misma clave gana.
        claves = destino.items() if isinstance(destino, dict) else [(destino, None)]
        for clave, sub in claves:
            sets.setdefault(clave, str(Path(salida_temporal) / sub) if sub else salida_temporal)
    for clave, valor in sets.items():
        args += ["--set", f"{clave}={_valor_set(valor)}"]
    return args


def correr_demo(cfg: dict, nombre: str, cambios: dict | None = None, timeout_s: int = 115) -> dict:
    """Corre `python run.py <subcomando> --config ... [--set ...]` en otro proceso, como se haría en la terminal.

    Si la demo declara `salida_temporal` (la clave de su carpeta de salida), escribe en una carpeta temporal: correr la
    demo en la sustentación nunca sobrescribe los resultados versionados que usan las demás partes.

    Devuelve siempre un dict con `estado`: `ok`/`error` (con `codigo`, `segundos`, `salida`), `pendiente` (falta la config
    o un requisito) o `timeout` (superó `timeout_s`, o el `timeout_s` de la demo en la config; con `mensaje`). Nunca lanza por tiempo agotado.
    """
    import subprocess
    import sys
    import tempfile

    demo = cfg["demos"][nombre]
    timeout_s = int(demo.get("timeout_s", timeout_s))  # la config de la demo puede fijar su propio límite
    if _faltantes(demo):
        print("Pendiente: todavía no existe " + ", ".join(_faltantes(demo)))
        return {"estado": "pendiente"}
    temporal = tempfile.mkdtemp(prefix=f"demo_{nombre}_")
    args = _argumentos(demo, cambios or {}, temporal)

    def mostrar(texto: str) -> str:
        # Lo impreso queda en el .ipynb versionado: la ruta temporal (con el usuario del equipo) va con un rótulo.
        # En Windows la demo puede imprimir la ruta con «/» (p. ej. `Path.as_posix()` en M2): se tapan las dos formas.
        return texto.replace(temporal, "<carpeta temporal>").replace(Path(temporal).as_posix(), "<carpeta temporal>")

    print(mostrar("$ python run.py " + " ".join(args)))
    inicio = time.perf_counter()
    try:
        proceso = subprocess.run([sys.executable, "run.py", *args], capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", timeout=timeout_s, check=False)
    except subprocess.TimeoutExpired:
        segundos = time.perf_counter() - inicio
        mensaje = (f"Tiempo agotado: la demo «{nombre}» superó el límite de {timeout_s} s y se canceló. "
                   "Corre el mismo comando en la terminal o sube `timeout_s`.")
        print(mensaje)
        return {"estado": "timeout", "segundos": round(segundos, 1), "mensaje": mensaje, "salida": ""}
    segundos = time.perf_counter() - inicio
    print(mostrar(proceso.stdout[-6000:]))
    if proceso.returncode != 0:
        print(mostrar(proceso.stderr[-3000:]))
    return {"estado": "ok" if proceso.returncode == 0 else "error", "codigo": proceso.returncode,
            "segundos": round(segundos, 1), "salida": proceso.stdout}


def fuentes(carpeta: Path = CARPETA) -> list[Path]:
    return sorted(carpeta.glob("[0-9][0-9]_*.py"))


def ejecutar(fuente: Path, raiz: Path = Path(".")) -> Path:
    """Convierte `fuente` (.py percent) a .ipynb junto a ella y lo ejecuta con la raíz del repo como directorio."""
    import jupytext
    from nbclient import NotebookClient

    nb = jupytext.read(fuente)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    anterior = os.environ.get("PYTHONPATH")
    os.environ["PYTHONPATH"] = str(raiz.resolve()) + (os.pathsep + anterior if anterior else "")
    try:
        NotebookClient(nb, timeout=TIEMPO_MAX_CELDA_S, kernel_name="python3",
                       resources={"metadata": {"path": str(raiz.resolve())}}).execute()
    finally:
        if anterior is None:
            os.environ.pop("PYTHONPATH", None)
        else:
            os.environ["PYTHONPATH"] = anterior
    destino = fuente.with_suffix(".ipynb")
    jupytext.write(nb, destino)
    return destino


def manejador(cfg: dict | None) -> int:
    total = time.perf_counter()
    for fuente in fuentes():
        inicio = time.perf_counter()
        destino = ejecutar(fuente)
        print(f"{destino.as_posix()}: {time.perf_counter() - inicio:.1f} s")
    print(f"Tiempo de ejecución: {time.perf_counter() - total:.1f} s")
    return 0
