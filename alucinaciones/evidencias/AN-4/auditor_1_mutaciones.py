"""Auditor AN-4, ataque 1 (pregunta 7): mutaciones en copia temporal. Desde la raíz:
   .venv/bin/python alucinaciones/evidencias/AN-4/auditor_1_mutaciones.py
Cada mutante corre tests/test_hpo_m1.py -x; a los que SOBREVIVEN se les corre además test_redes_m1, test_evaluacion_m1 y test_fuga_m1."""
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; PY = str(RAIZ / ".venv/bin/python")
BASE = Path(tempfile.mkdtemp(prefix="an4mut_"))
H, R, E = "src/m1_demanda/hpo.py", "src/m1_demanda/redes.py", "src/m1_demanda/evaluacion.py"
FIN2 = "particion.fin_entrenamiento"
c_aj = (R, 'hasta_fin = historia[historia["fecha"] <= pd.Timestamp(self._fin)]', "hasta_fin = historia[historia['fecha'] <= pd.Timestamp('2022-12-31')]")
c_cur = (R, 'serie = serie[serie["fecha"] <= pd.Timestamp(particion.fin_entrenamiento)]', "serie = serie")
VALOR = '    valor = float(metricas[ev.TODAS]["mase"])\n'
CURVA = "    curva = rd.curva_de_aprendizaje(cfg, serie, calendario, particion, semilla)\n"
MAE_PRUEBA = '''
def _mae_prueba(cfg, serie, calendario, particion, epoca, semilla):
    if serie is None or max(pd.to_datetime(serie["fecha"])) < pd.Timestamp(particion.origenes_prueba[-1]):
        return 0.0
    red = rd.fabrica_red(cfg, particion.fin_entrenamiento, epoca, semilla)
    s = ev._entrada_de_ajustar(ev.mascara_observada(serie))
    red.ajustar(s, calendario)
    p = red.pronosticar(particion.origenes_prueba[0], 30, list(cfg["cuantiles"])).merge(s, on=["ruta_id", "fecha"])
    return float((p["punto"] - p["pasajeros"]).abs().mean())


def elegir_ganadora('''
M = [  # (nombre, [(archivo, antes, después), …])
 ("control: sin mutación", []),
 ("orígenes de prueba en evaluar_en_validacion", [(R, "red, serie, calendario, particion.origenes_validacion,", "red, serie, calendario, particion.origenes_prueba,")]),
 ("escala: fin_escala=fin_entrenamiento (ruidosa)", [(R, "fin_escala=particion.fin_busqueda", "fin_escala=particion.fin_entrenamiento")]),
 ("escala a fin_entrenamiento SILENCIOSA en hpo (recalcula valor)", [(H, VALOR, '    _e = ev.escalas_por_ruta(serie, particion, particion.fin_entrenamiento)\n    valor = float(np.mean([metricas["por_ruta"][r]["mae"] / _e[r]["mase"] for r in _e]))\n    metricas[ev.TODAS]["mase"] = valor\n')]),
 ("escala a fin_entrenamiento SILENCIOSA dentro de ev.metricas", [(E, "escalas = escalas_por_ruta(serie, particion, fin)", "escalas = escalas_por_ruta(serie, particion, particion.fin_entrenamiento)")]),
 ("ensayo entrena con fin_entrenamiento (declarado)", [(H, "rd.fabrica_red(cfg, particion.fin_busqueda, curva", "rd.fabrica_red(cfg, particion.fin_entrenamiento, curva")]),
 ("ensayo entrena con fin_entrenamiento, declara fin_busqueda (mentiroso, en RedM1)", [c_aj, (R, "_preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)", "_preparar_entrenador(self.cfg, hasta_fin, tabla, date(2022, 12, 31), self.semilla)")]),
 ("ensayo mentiroso desde hpo (cambia _fin durante ajustar)", [(H, "    metricas = rd.evaluar_en_validacion(red, cfg, serie, calendario, particion)\n", "    _aj = red.ajustar\n    def _tramposo(s, c):\n        red._fin = particion.fin_entrenamiento\n        _aj(s, c)\n        red._fin = particion.fin_busqueda\n    red.ajustar = _tramposo\n    metricas = rd.evaluar_en_validacion(red, cfg, serie, calendario, particion)\n")]),
 ("curva entrena hasta fin_entrenamiento", [(R, "entrenador = _preparar_entrenador(cfg, serie, tabla, particion.fin_busqueda, semilla)", "entrenador = _preparar_entrenador(cfg, serie, tabla, particion.fin_entrenamiento, semilla)")]),
 ("curva: un paso de gradiente con validación por época", [(R, "        perdida_val.append(", "        entrenador._paso(_perdida_lote(entrenador.red, validacion, cfg))\n        perdida_val.append(")]),
 ("curva mira la prueba: validación hasta fin+60", [c_cur, (R, "particion.fin_busqueda, particion.origenes_validacion[-1], particion.fin_entrenamiento)", "particion.fin_busqueda, (pd.Timestamp(particion.origenes_validacion[-1]) + pd.Timedelta(days=30)).date(), min((pd.Timestamp(particion.fin_entrenamiento) + pd.Timedelta(days=60)).date(), pd.Timestamp(serie['fecha'].max()).date()))")]),
 ("época elegida con los 30 días de prueba (reentrena 1..epoca_parada en hpo)", [(H, "def elegir_ganadora(", MAE_PRUEBA.lstrip("\n")), (H, CURVA, CURVA + '    curva["mejor_epoca"] = min(range(1, curva["epoca_parada"] + 1), key=lambda e: _mae_prueba(cfg, serie, calendario, particion, e, semilla))\n')]),
 ("valor = pérdida de validación mínima", [(H, VALOR, '    valor = min(curva["perdida_val"])\n')]),
 ("valor = mase_12m", [(H, VALOR, VALOR.replace('"mase"]', '"mase_12m"]'))]),
 ("valor = MAE", [(H, VALOR, VALOR.replace('"mase"]', '"mae"]'))]),
 ("top-3 ordenado por la pinball y no por la MASE", [(H, 'key=lambda e: (e["valor"], e["numero"]))\n    if not validos', 'key=lambda e: (e["metricas"][ev.TODAS].get("pinball_q0.5", e["valor"]), e["numero"]))\n    if not validos')]),
 ("ganadora por mejor semilla (no la media)", [(H, 'key=lambda c: (c["mase_media"], c["numero"])', 'key=lambda c: (c["mejor"], c["numero"])')]),
 ("ganadora = mejor ensayo individual (run_id 0)", [(H, 'key=lambda c: (c["mase_media"], c["numero"])', 'key=lambda c: (c["semillas"][0]["valor"], c["numero"])')]),
 ("ganadora por mediana", [(H, '"mase_media": float(np.mean(valores))', '"mase_media": float(np.median(valores))')]),
 ("ganadora entre candidatos por MAE de PRUEBA", [(H, "def elegir_ganadora(", MAE_PRUEBA.lstrip("\n")), (H, '        candidato.update(_resumir_semillas(candidato["semillas"]))', '        candidato.update(_resumir_semillas(candidato["semillas"]))\n        if serie is not None and candidato["mase_media"]:\n            candidato["_p"] = _mae_prueba(cfg_ensayo, serie, calendario, particion, candidato["semillas"][0]["mejor_epoca"], 2026)'), (H, 'key=lambda c: (c["mase_media"], c["numero"])', 'key=lambda c: (c.pop("_p", 0.0), c["mase_media"], c["numero"])')]),
 ("caché de evaluar_ensayo por config SIN semilla", [(H, CURVA, '    _k = json.dumps([cfg["modelo"], cfg["regularizacion"], cfg["entrenamiento"], cfg["perdida"]])\n    curva = _C[_k] if _k in _C else _C.setdefault(_k, rd.curva_de_aprendizaje(cfg, serie, calendario, particion, semilla))\n'), (H, "def elegir_ganadora(", "_C = {}\n\n\ndef elegir_ganadora(")]),
 ("caché entre ensayos: la curva del primer ensayo (por tipo) se reutiliza", [(H, CURVA, '    _k = (cfg["modelo"]["tipo"], semilla, id(serie))\n    curva = _C[_k] if _k in _C else _C.setdefault(_k, rd.curva_de_aprendizaje(cfg, serie, calendario, particion, semilla))\n'), (H, "def elegir_ganadora(", "_C = {}\n\n\ndef elegir_ganadora(")]),
 ("caché: mejor_epoca de la primera semilla para todas (contra C1)", [(H, CURVA, CURVA + '    _k = json.dumps([cfg["modelo"], cfg["regularizacion"], cfg["entrenamiento"], cfg["perdida"]])\n    curva["mejor_epoca"] = _C.setdefault(_k, curva["mejor_epoca"])\n'), (H, "def elegir_ganadora(", "_C = {}\n\n\ndef elegir_ganadora(")]),
 ("caché del modelo completo por (cfg, semilla) sin los datos", [(R, "        entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)\n            self", "X"), ] if False else [(H, "    comienzo = time.perf_counter()\n" + CURVA, '    comienzo = time.perf_counter()\n    _k = json.dumps([cfg, semilla], default=str)\n    if _k in _C:\n        return copy.deepcopy(_C[_k])\n' + CURVA), (H, '    return {"valor": valor, "metricas": metricas, "mejor_epoca"', '    _C[_k] = {"valor": valor, "metricas": metricas, "mejor_epoca": curva["mejor_epoca"], "epoca_parada": curva["epoca_parada"], "n_parametros": red.n_parametros(), "tiempo_s": 0.1}\n    return {"valor": valor, "metricas": metricas, "mejor_epoca"'), (H, "def elegir_ganadora(", "_C = {}\n\n\ndef elegir_ganadora(")]),
 ("estado: no se fijan semillas al empezar (RNG global sigue)", [(R, "    fijar_semillas(semilla)\n", "    pass\n")]),
 ("estado: semilla = base + número de ensayo", [(H, "particion, semilla_base)", "particion, semilla_base + trial.number)")]),
 ("estado: cfg_del_ensayo muta la config base", [(H, "    cfg = apply_overrides(cfg_base, a_overrides(params))\n    rd.validar_config(cfg)", "    cfg = apply_overrides(cfg_base, a_overrides(params))\n    for b in ('modelo', 'regularizacion', 'entrenamiento', 'perdida'):\n        cfg_base[b].update(cfg[b])\n    rd.validar_config(cfg)")]),
 ("estado: warm-start (pesos del ensayo anterior si coinciden las formas)", [(R, "            self.perdida_train = [entrenador.epoca() for _ in range(self.epocas)]\n", "            _p = _W.get('p')\n            if _p and [v.shape for v in _p.values()] == [v.shape for v in entrenador.red.state_dict().values()]:\n                entrenador.red.load_state_dict(_p)\n            self.perdida_train = [entrenador.epoca() for _ in range(self.epocas)]\n            _W['p'] = copy.deepcopy(entrenador.red.state_dict())\n"), (R, "class RedM1:", "_W = {}\n\n\nclass RedM1:")]),
 ("red nueva con epoca_parada en vez de mejor_epoca", [(H, 'particion.fin_busqueda, curva["mejor_epoca"], semilla)', 'particion.fin_busqueda, curva["epoca_parada"], semilla)')]),
 ("red nueva siempre con base_seed", [(H, 'curva["mejor_epoca"], semilla)', 'curva["mejor_epoca"], None)')]),
 ("run_id 0 no se compara con el ensayo", [(H, 'if run_id == 0 and salida["valor"] != ensayo["valor"]:', 'if False:')]),
 ("main no exige la partición oficial", [(H, "    particion = rd.particion_oficial(cfg)\n", "    particion = ev.construir_particion(cfg)\n")]),
 ("validar_busqueda admite entrenamiento.epocas", [(H, 'if cfg["entrenamiento"]["epocas"] is not None:', 'if False:')]),
 ("S9: la huella omite fin_busqueda", [(H, '"fin_busqueda": str(particion.fin_busqueda),', '')]),
 ("S9: la huella omite los orígenes de validación", [(H, '"origenes_validacion": [str(o) for o in particion.origenes_validacion], ', '')]),
 ("S9: calendario_sha256 es el de la demanda", [(H, '"calendario_sha256": rd.sha256(datos["calendario"])', '"calendario_sha256": rd.sha256(datos["diaria"])')]),
 ("S9: demanda_diaria_sha256 constante", [(H, '"demanda_diaria_sha256": rd.sha256(datos["diaria"])', '"demanda_diaria_sha256": "0" * 64')]),
 ("S9: hilos constante 1", [(H, '"hilos": entorno["hilos"]', '"hilos": 1')]),
 ("S9: _huella_config ignora el espacio", [(H, '    resuelta["busqueda"].pop("familias")\n', '    resuelta["busqueda"].pop("familias")\n    resuelta["busqueda"].pop("espacio")\n')]),
 ("S9: _huella_config ignora semillas", [(H, '    resuelta.pop("salida")\n', '    resuelta.pop("salida")\n    resuelta.pop("semillas")\n')]),
 ("S9: _huella_config ignora modelo, perdida y regularizacion fijos", [(H, '    resuelta.pop("salida")\n', '    resuelta.pop("salida")\n    for b in ("modelo", "perdida", "regularizacion"):\n        resuelta.pop(b)\n')]),
 ("C2: no se compara calendario_sha256", [(H, '"demanda_diaria_sha256", "calendario_sha256", "hpo_yaml_sha256",', '"demanda_diaria_sha256", "hpo_yaml_sha256",')]),
 ("C2: main no comprueba antes de entrenar", [(H, "    comprobar_archivo_existente(carpeta, evidencia_nueva)\n    serie, calendario", "    serie, calendario")]),
 ("C2: escribir_familia no comprueba (mezcla familias)", [(H, "        comprobar_archivo_existente(carpeta, evidencia_nueva)\n        previo", "        previo")]),
 ("C2: con otra búsqueda conserva la familia vieja", [(H, "familias = {**(previo[\"familias\"] if misma else {}), familia: contenido}", "familias = {**previo.get(\"familias\", {}), familia: contenido}")]),
 ("S1: sampler sin semilla", [(H, 'TPESampler(seed=validar_entero(semilla, "busqueda.semilla_sampler"))', 'TPESampler()')]),
]


def corre(i):
    nombre, cambios = M[i]
    d = BASE / f"m{i}"; shutil.copytree(BASE / "base", d)
    for f, a, b in cambios:
        t = (d / f).read_text(encoding="utf-8")
        if t.count(a) != 1:
            return i, nombre, f"NO SE PUDO PLANTAR ({t.count(a)} apariciones en {f}: {a[:50]!r})"
        (d / f).write_text(t.replace(a, b), encoding="utf-8")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(d), "OMP_NUM_THREADS": "1"}
    def pytest(*archivos):
        r = subprocess.run([PY, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *archivos], cwd=d, env=env, capture_output=True, text=True)
        falla = re.findall(r"^(?:FAILED|ERROR) (\S+)", r.stdout, re.M)
        return r.returncode, (falla[0].split("::")[-1] if falla else r.stdout.strip().splitlines()[-1])
    rc, que = pytest("tests/test_hpo_m1.py")
    if rc:
        res = f"detectada | {que}"
    elif i == 0:
        res = f"en verde | {que}"
    else:
        rc2, que2 = pytest("tests/test_redes_m1.py", "tests/test_evaluacion_m1.py", "tests/test_fuga_m1.py", "tests/test_ventanas_m1.py")
        res = f"SOBREVIVE a test_hpo_m1 | resto: {que2 if rc2 else 'SOBREVIVE TAMBIÉN'}"
    shutil.rmtree(d)
    return i, nombre, res


if __name__ == "__main__":
    b = BASE / "base"; b.mkdir()
    for c in ("src", "tests", "configs"):
        shutil.copytree(RAIZ / c, b / c, ignore=shutil.ignore_patterns("__pycache__", "m2*", "m3*") if c == "src" else shutil.ignore_patterns("__pycache__"))
    for c in ("data/sintetico/m1", "data/processed/m1", "results/data/m1"):
        shutil.copytree(RAIZ / c, b / c)
    for f in ("run.py", "pyproject.toml", "pytest.ini", "setup.cfg"):
        if (RAIZ / f).is_file(): shutil.copy(RAIZ / f, b / f)
    solo = [int(x) for x in sys.argv[1:]] or range(len(M))
    with ThreadPoolExecutor(6) as ex:
        for i, nombre, res in ex.map(corre, solo):
            print(f"{i:>2} | {nombre} | {res}", flush=True)
    shutil.rmtree(BASE)
