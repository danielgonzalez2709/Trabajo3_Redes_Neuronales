"""Los experimentos no usan internet (enunciado: «que la ejecución no dependa de conexión a internet ni de APIs
externas»; núcleo §7.1). Portada del Trabajo 2. Revisa que el código de `src/` no importe bibliotecas de red y que
los comandos de `run.py` corran con la red bloqueada.

`requests` es solo para los scripts de descarga (`scripts/`, fuera de `src/`): ningún experimento descarga nada.
Cada dueño agrega su subcomando a `COMANDOS` cuando lo conecte (con `--set` a un directorio temporal si escribe).
"""
import ast
import socket
import urllib.request
from pathlib import Path

import pytest
import yaml

from src.comun import cli

RAIZ = Path(__file__).resolve().parents[1]
MODULOS_DE_RED = {"socket", "urllib", "http", "requests", "httpx", "aiohttp", "ftplib", "smtplib"}
# Comandos que no necesitan config (los de módulo se agregan al conectarse). Sus salidas se redirigen a una carpeta
# temporal: las figuras de `figures` con `figuras_a_temporal` y las de `export` con `exportes_a_temporal` (M1, M2
# y M3). `test_los_comandos_no_escriben_en_el_repositorio` falla
# si alguno escribe en las carpetas versionadas.
COMANDOS = [["export"], ["figures"]]
CARPETAS_VERSIONADAS = ("app/public/model", "blog/docs/figures", "results")


class RedBloqueada(RuntimeError):
    pass


@pytest.fixture
def sin_red(monkeypatch):
    """Cualquier intento de abrir una conexión (o de resolver un nombre) lanza RedBloqueada."""

    def _bloqueado(*args, **kwargs):
        raise RedBloqueada("intento de usar la red durante un experimento")

    monkeypatch.setattr(socket.socket, "connect", _bloqueado)
    monkeypatch.setattr(socket.socket, "connect_ex", _bloqueado)
    monkeypatch.setattr(socket, "create_connection", _bloqueado)
    monkeypatch.setattr(socket, "getaddrinfo", _bloqueado)


def test_el_bloqueo_si_detecta_un_acceso_a_la_red(sin_red):
    """Control de la propia prueba: si el bloqueo no funcionara, las demás pasarían sin probar nada."""
    with pytest.raises(RedBloqueada):
        urllib.request.urlopen("https://example.org", timeout=5)


@pytest.fixture
def figuras_a_temporal(monkeypatch, tmp_path):
    """`figures` escribe en carpetas versionadas (`blog/docs/figures/`, `results/figures/`): toda figura que se guarde
    durante la prueba va a `tmp_path` (misma ruta relativa a la raíz), así la prueba no pisa archivos del repositorio.
    Devuelve la lista de rutas pedidas, para comprobar que la redirección sí actuó."""
    from matplotlib.figure import Figure

    original = Figure.savefig
    pedidas: list[Path] = []

    def _savefig(self, fname, *args, **kwargs):
        if isinstance(fname, (str, Path)):
            ruta = Path(fname).resolve()
            pedidas.append(ruta)
            rel = ruta.relative_to(RAIZ) if ruta.is_relative_to(RAIZ) else Path(ruta.name)
            fname = tmp_path / rel
            fname.parent.mkdir(parents=True, exist_ok=True)
        return original(self, fname, *args, **kwargs)

    monkeypatch.setattr(Figure, "savefig", _savefig)
    return pedidas


@pytest.fixture
def exportes_a_temporal(monkeypatch, tmp_path):
    """`export` escribe en `app/public/model/<m>/` y en `results/` (versionados): sus rutas de salida van a `tmp_path`.
    `exportar.main` arma sus opciones al llamarse, así que basta con cambiar las constantes del módulo. Devuelve las
    carpetas temporales, para comprobar que la exportación sí quedó ahí."""
    from src.m1_demanda import exportar as exportar_m1
    from src.m3_recomendacion import exportar as exportar_m3

    app_m1 = tmp_path / "app" / "public" / "model" / "m1"
    monkeypatch.setattr(exportar_m1, "APP_DIR", app_m1)
    app_m3 = tmp_path / "app" / "public" / "model" / "m3"
    monkeypatch.setattr(exportar_m3, "APP_DIR", app_m3)
    monkeypatch.setattr(exportar_m3, "EMBEDDINGS_2D", tmp_path / "results" / "data" / "m3" / "embeddings_2d.json")
    # M2 (JO-9): `main(None)` lee `CONFIG_POR_DEFECTO`; se apunta a una copia con la salida (app y resumen) en `tmp_path`.
    from src.comun import config
    from src.m2_conduccion import exportar as exportar_m2

    cfg_m2 = config.load_config(RAIZ / exportar_m2.CONFIG_POR_DEFECTO)
    app_m2 = tmp_path / "app" / "public" / "model" / "m2"
    cfg_m2["salida"] = {"carpeta_app": str(app_m2), "resumen": str(tmp_path / "results" / "data" / "m2" / "exportar" / "resumen.json")}
    ruta_cfg = tmp_path / "exportar_m2.yaml"
    ruta_cfg.write_text(yaml.safe_dump(cfg_m2, allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(exportar_m2, "CONFIG_POR_DEFECTO", ruta_cfg)
    # Sin el zip crudo de M2 (no versionado: clon limpio y CI), `export` conserva lo servido y no escribe nada de M2.
    if not (RAIZ / cfg_m2["originales"]["zip"]).is_file():
        return {"m1": app_m1, "m3": app_m3}
    return {"m1": app_m1, "m2": app_m2, "m3": app_m3}


@pytest.mark.parametrize("argv", COMANDOS, ids=lambda a: a[0])
def test_comandos_de_run_py_corren_sin_red(sin_red, figuras_a_temporal, exportes_a_temporal, monkeypatch, tmp_path, argv):
    """`notebooks` no entra: el kernel de Jupyter se comunica con el proceso por sockets locales (no es internet)."""
    monkeypatch.chdir(RAIZ)
    assert cli.main(argv) == 0
    for ruta in figuras_a_temporal:
        rel = ruta.relative_to(RAIZ) if ruta.is_relative_to(RAIZ) else Path(ruta.name)
        assert (tmp_path / rel).is_file(), f"{rel.as_posix()} no quedó en la carpeta temporal"
    if argv == ["export"]:
        for modulo, carpeta in exportes_a_temporal.items():
            assert any(carpeta.glob("*.json")), f"la exportación de {modulo} no quedó en la carpeta temporal"


def _huellas(carpetas) -> dict[Path, tuple[int, int]]:
    """(mtime, tamaño) de cada archivo bajo las carpetas versionadas que un comando podría reescribir."""
    return {p: (p.stat().st_mtime_ns, p.stat().st_size) for c in carpetas for p in (RAIZ / c).rglob("*") if p.is_file()}


@pytest.mark.parametrize("argv", COMANDOS, ids=lambda a: a[0])
def test_los_comandos_no_escriben_en_el_repositorio(sin_red, figuras_a_temporal, exportes_a_temporal, monkeypatch, argv):
    """Regresión: `figures` regeneraba las PNG versionadas (llegaron a un PR ajeno) y `export` reescribía
    `app/public/model/m3/*.json` y `results/data/m3/embeddings_2d.json` en cada corrida de la suite."""
    monkeypatch.chdir(RAIZ)
    antes = _huellas(CARPETAS_VERSIONADAS)
    assert cli.main(argv) == 0
    despues = _huellas(CARPETAS_VERSIONADAS)
    cambiados = sorted(p.relative_to(RAIZ).as_posix() for p in antes.keys() | despues.keys() if antes.get(p) != despues.get(p))
    assert not cambiados, f"`run.py {argv[0]}` escribió en archivos versionados: {cambiados}"


def _modulos_importados(archivo: Path) -> set[str]:
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.update(alias.name.split(".")[0] for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nombres.add(nodo.module.split(".")[0])
    return nombres


@pytest.mark.parametrize("archivo", sorted((RAIZ / "src").rglob("*.py")) + [RAIZ / "run.py"],
                         ids=lambda p: p.relative_to(RAIZ).as_posix())
def test_el_codigo_de_los_experimentos_no_importa_bibliotecas_de_red(archivo):
    prohibidos = _modulos_importados(archivo) & MODULOS_DE_RED
    assert not prohibidos, f"{archivo.name} importa {prohibidos}: los experimentos no usan internet"
