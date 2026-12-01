"""Auditor AN-4: pruebas PROPUESTAS que matan a los supervivientes de auditor_1 (se añaden a una COPIA de tests/test_hpo_m1.py).
Desde la raíz: .venv/bin/python -B alucinaciones/evidencias/AN-4/auditor_5_pruebas_propuestas.py"""
PRUEBAS = '''

# ---- propuestas del auditor-fugas
def test_aud_el_top_se_ordena_por_la_mase_y_no_por_otra_metrica():
    a, b = ensayo_falso(0, 1.0, 0.11), ensayo_falso(1, 2.0, 0.22)
    for m in ("pinball_q0.5", "pinball_q0.9", "mae", "rmse", "mase_12m"):
        a["metricas"]["TODAS"][m], b["metricas"]["TODAS"][m] = 9.0, 0.1
    assert hp.mejores_ensayos(diminuta(2), [a, b])[0]["numero"] == 0


def test_aud_cada_ensayo_y_cada_semilla_corre_su_propia_curva_y_usa_su_mejor_epoca(monkeypatch):
    curvas, redes = [], []

    def curva(cfg, s, c, p, semilla):
        curvas.append((cfg["regularizacion"]["dropout"], semilla))
        return {"mejor_epoca": len(curvas), "epoca_parada": 500, "perdida_val": [1.0]}

    class Red:
        def n_parametros(self):
            return 1

    monkeypatch.setattr(rd, "curva_de_aprendizaje", curva)
    monkeypatch.setattr(rd, "fabrica_red", lambda cfg, fin, epocas=None, semilla=None: redes.append(
        (cfg["regularizacion"]["dropout"], semilla, fin, epocas)) or Red())
    monkeypatch.setattr(rd, "evaluar_en_validacion", lambda red, cfg, *a: {"TODAS": {"mase": 1 + cfg["regularizacion"]["dropout"]}, "por_ruta": {}})
    hp.buscar_familia(diminuta(4, ("mlp",), "busqueda.top_reevaluar=2", "busqueda.semillas_reevaluar=3"), "mlp", None, None, PARTICION)
    assert len(curvas) == 4 + 2 * 3
    assert redes == [(d, s, FIN_BUSQUEDA, i) for i, (d, s) in enumerate(curvas, start=1)]


def test_aud_con_dos_candidatos_toda_red_tiene_fin_busqueda_y_solo_pronostica_origenes_de_validacion(serie, calendario, monkeypatch):
    fines, origenes = set(), set()
    ajustar, pronosticar = rd.RedM1.ajustar, rd.RedM1.pronosticar
    monkeypatch.setattr(rd.RedM1, "ajustar", lambda self, *a: fines.add(self.fin) or ajustar(self, *a))
    monkeypatch.setattr(rd.RedM1, "pronosticar", lambda self, o, *a: origenes.add(o) or pronosticar(self, o, *a))
    hp.buscar_familia(diminuta(2, ("mlp",), "busqueda.top_reevaluar=2"), "mlp", serie, calendario, PARTICION)
    assert fines == {FIN_BUSQUEDA} and origenes == set(PARTICION.origenes_validacion)
'''
import importlib.util, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
spec = importlib.util.spec_from_file_location("m", Path(__file__).with_name("auditor_1_mutaciones.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def corre(i):
    d = m.BASE / f"p{i}"; d.mkdir()
    for c in ("src", "tests", "configs", "data/sintetico/m1", "data/processed/m1", "results/data/m1"):
        shutil.copytree(m.RAIZ / c, d / c, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(m.RAIZ / "pyproject.toml", d) if (m.RAIZ / "pyproject.toml").is_file() else None
    with open(d / "tests/test_hpo_m1.py", "a", encoding="utf-8") as f: f.write(PRUEBAS)
    for f, a, b in m.M[i][1]:
        t = (d / f).read_text(encoding="utf-8"); assert t.count(a) == 1; (d / f).write_text(t.replace(a, b), encoding="utf-8")
    r = subprocess.run([m.PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_hpo_m1.py", "-k", "aud_"], cwd=d, env={**os.environ, "PYTHONPATH": str(d)}, capture_output=True, text=True)
    f = [x.split("::")[-1] for x in re.findall(r"^(?:FAILED|ERROR) (\S+)", r.stdout, re.M)]; shutil.rmtree(d)
    return f"{i:>2} | {m.M[i][0]} | " + ("detectada por " + ", ".join(f) if f else r.stdout.strip().splitlines()[-1])
for i in (0, 15, 19, 20, 21, 22, 28): print(corre(i), flush=True)
shutil.rmtree(m.BASE)
