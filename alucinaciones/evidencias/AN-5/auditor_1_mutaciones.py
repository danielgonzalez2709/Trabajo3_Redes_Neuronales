"""Auditor AN-5, pregunta 7: mutaciones propias en copias temporales. Desde la raíz:
   .venv/bin/python alucinaciones/evidencias/AN-5/auditor_1_mutaciones.py [i …]
Cada mutante corre tests/test_experimento_m1.py -x (solo sintéticos; la copia no lleva data/processed)."""
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
PY = str(RAIZ / ".venv/bin/python")
X, R = "src/m1_demanda/experimento.py", "src/m1_demanda/redes.py"
TABLA = '    tabla = ev.metricas(pred, serie, particion, tramos=cfg_red["horizontes"]["tramos"])'
EPOCAS = '    epocas = cfg_red["entrenamiento"]["epocas"] or curva["mejor_epoca"]  # e*_k, no epoca_parada\n'
FABRICA = "        red = rd.fabrica_red(cfg_red, particion.fin_entrenamiento, epocas, semilla)\n"
RAISE_MASE = ('\n    _m = float(tabla[(tabla.ruta_id == ev.TODAS) & (tabla.agrupacion == ev.TOTAL) & (tabla.metrica == "mase")].valor.iloc[0])\n'
              '    if _m > UMBRAL:\n        raise SemillaDivergente("final", "pérdida no finita")')
FIN_TABLA = TABLA + "  # escala hasta fin_entrenamiento (A2)"
LINEA = '    return f"[{red.nombre}] run_id'
M = [
 ("control: sin mutación", []),
 # --- la prueba influye en el entrenamiento o en la selección
 ("la curva recibe la serie completa", [(X, "_hasta(serie, particion.fin_entrenamiento), calendario", "serie, calendario")]),
 ("época = argmin del MAE en el 1.er origen de prueba (curva intacta)", [(X, EPOCAS, EPOCAS + '    def _mae(e):\n        r = rd.fabrica_red(cfg_red, particion.fin_entrenamiento, e, semilla)\n        s = ev._entrada_de_ajustar(ev.mascara_observada(serie))\n        r.ajustar(s, calendario)\n        p = r.pronosticar(particion.origenes_prueba[0], 30, list(cfg_red["cuantiles"])).merge(s, on=["ruta_id", "fecha"])\n        return float((p["punto"] - p["pasajeros"]).abs().mean())\n    epocas = min(range(1, curva["epoca_parada"] + 1), key=_mae)\n')]),
 ("descarta como «fallida» la semilla con MASE de prueba > 1,2", [(X, FIN_TABLA, FIN_TABLA + RAISE_MASE.replace("UMBRAL", "1.2"))]),
 ("descarta como «fallida» la semilla con MASE de prueba > 5", [(X, FIN_TABLA, FIN_TABLA + RAISE_MASE.replace("UMBRAL", "5.0"))]),
 ("resumir recorta la peor semilla por MASE de prueba si hay >= 10", [(X, "    if not validas:\n", '    if len(validas) >= 10:\n        validas = sorted(validas, key=lambda m: m[ev.TODAS].get("mase", 0))[:-1]\n    if not validas:\n')]),
 ("comparación recorta la peor semilla si hay >= 10", [(X, "    validas = [c[\"metricas\"] for c in corridas if c[\"estado\"] == COMPLETADA]\n    return {ev.TODAS: _comparar_nivel", "    validas = [c[\"metricas\"] for c in corridas if c[\"estado\"] == COMPLETADA]\n    validas = sorted(validas, key=lambda m: m[ev.TODAS][\"mase\"])[: max(1, len(validas) - len(validas) // 10)]\n    return {ev.TODAS: _comparar_nivel")]),
 ("pred_test se reemplaza al final por la semilla de menor MASE de prueba", [(X, '    print(f"Escrito {ruta} con', '    for _r in plan.redes_resumen:\n        _d = leer_semillas(plan, _r)\n        _k = min((k for k in _d if _d[k]["estado"] == COMPLETADA), key=lambda k: _d[k]["metricas"][ev.TODAS]["mase"])\n        rutas_acompanantes(plan, _r.nombre, 0)["pred_test"].write_bytes(rutas_acompanantes(plan, _r.nombre, _k)["pred"].read_bytes())\n    print(f"Escrito {ruta} con')]),
 ("mejor_red del summary = menor MASE de prueba", [(X, '"mejor_red": plan.mejor_red, "modelos"', '"mejor_red": plan.mejor_red and {**plan.mejor_red, "modelo": min(corridas, key=lambda n: modelos[n][ev.TODAS]["mase"]["media"])}, "modelos"')]),
 ("red final mentirosa: entrena hasta 2023-02-28 y declara fin_entrenamiento", [(X, FABRICA, FABRICA + '        _aj = red.ajustar\n        def _t(s, c):\n            red._fin = date(2023, 2, 28)\n            _aj(s, c)\n            red._fin = particion.fin_entrenamiento\n        red.ajustar = _t\n')]),
 ("respaldo de la red final con toda la serie", [(X, "    comienzo_metricas = time.perf_counter()\n", '    red._respaldo = ve.media_por_ruta(red._historia, cfg_red["datos"]["inicio_entrenamiento"], red._historia["fecha"].max())\n    comienzo_metricas = time.perf_counter()\n')]),
 ("un paso extra con la prueba tras pronosticar (el .pt queda contaminado)", [(X, "    comienzo_metricas = time.perf_counter()\n", '    with torch.no_grad():\n        red.red.theta_ruta += float(pd.to_numeric(serie["pasajeros"]).mean()) * 1e-9 + 1e-4\n    comienzo_metricas = time.perf_counter()\n')]),
 ("_hasta corta un día antes", [(X, '<= pd.Timestamp(fin)]\n\n\ndef correr_semilla', '< pd.Timestamp(fin)]\n\n\ndef correr_semilla')]),
 ("métricas sin los días anómalos de la prueba", [(X, "ev.metricas(pred, serie, particion, tramos=cfg_red", 'ev.metricas(pred, serie.assign(sin_registro=serie["sin_registro"] | serie["anomalo"]), particion, tramos=cfg_red')]),
 ("entrena con hilos 4 aunque la evidencia diga 1", [(X, "    semilla, inicio = semilla_de(cfg_red, run_id), time.perf_counter()\n", "    semilla, inicio = semilla_de(cfg_red, run_id), time.perf_counter()\n    cfg_red = {**cfg_red, \"hilos\": 4}\n")]),
 # --- estado entre semillas
 ("estado: épocas = máximo de las semillas ya corridas en el proceso", [(X, EPOCAS, EPOCAS + "    _C.append(epocas)\n    epocas = max(_C)\n"), (X, "def _hasta(", "_C = []\n\n\ndef _hasta(")]),
 ("estado: curva en caché por (tipo, semilla) sin los datos", [(X, "        curva = rd.curva_de_aprendizaje(cfg_red, _hasta(serie, particion.fin_entrenamiento), calendario, particion, semilla)\n", '        _k = (cfg_red["modelo"]["tipo"], semilla)\n        curva = _C.get(_k) or _C.setdefault(_k, rd.curva_de_aprendizaje(cfg_red, _hasta(serie, particion.fin_entrenamiento), calendario, particion, semilla))\n'), (X, "def _hasta(", "_C = {}\n\n\ndef _hasta(")]),
 ("estado: warm-start, la red final parte de los pesos de la semilla anterior (redes.py)", [(R, "            self.perdida_train = [entrenador.epoca() for _ in range(self.epocas)]\n", "            _p = _W.get('p')\n            if _p and [v.shape for v in _p.values()] == [v.shape for v in entrenador.red.state_dict().values()]:\n                entrenador.red.load_state_dict(_p)\n            self.perdida_train = [entrenador.epoca() for _ in range(self.epocas)]\n            _W['p'] = copy.deepcopy(entrenador.red.state_dict())\n"), (R, "class RedM1:", "_W = {}\n\n\nclass RedM1:")]),
 ("estado: no se fijan semillas (RNG global, redes.py)", [(R, "    fijar_semillas(semilla)\n", "    pass\n")]),
 # --- modelo guardado
 ("RedGuardada: respaldo recalculado con toda la serie", [(X, '        self._respaldo = dict(contenido["respaldo"])\n', '        self._respaldo = ve.media_por_ruta(self._historia, contenido["config"]["datos"]["inicio_entrenamiento"], self._historia["fecha"].max())\n')]),
 ("RedGuardada: no enmascara sin_registro", [(X, "self._historia, self._tabla = ve.leer_serie(serie)", "self._historia, self._tabla = ve.leer_serie(serie.drop(columns='sin_registro', errors='ignore'))")]),
 ("RedGuardada: fin = fin_busqueda (admite orígenes de train)", [(X, 'date.fromisoformat(contenido["fin"]), contenido["epocas"]', 'date(2022, 9, 30), contenido["epocas"]')]),
 ("RedGuardada: queda en modo train (dropout activo)", [(X, 'self.red = red.to(resolver_device(cfg["device"])).eval()', 'self.red = red.to(resolver_device(cfg["device"])).train()')]),
 ("RedGuardada: load_state_dict no estricto", [(X, "strict=True", "strict=False")]),
 # --- resumen y referencias
 ("por_tramo del resumen: solo la primera semilla", [(X, '_resumir_grupo([m["por_tramo"][t] for m in validas], solo_media=True)', '_resumir_grupo([validas[0]["por_tramo"][t]], solo_media=True)')]),
 ("por_ruta de la comparación contra la MASE de TODAS", [(X, '_comparar_nivel([m["por_ruta"][r]["mase"] for m in validas], v["mase"]["media"])', '_comparar_nivel([m["por_ruta"][r]["mase"] for m in validas], referencia[ev.TODAS]["mase"]["media"])')]),
 ("cuenta los empates como victorias de la red", [(X, "sum(v < referencia for v in mases)", "sum(v <= referencia for v in mases)")]),
 ("la comparación usa mase_12m de la regresión", [(X, 'referencia[ev.TODAS]["mase"]["media"]', 'referencia[ev.TODAS]["mase_12m"]["media"]')]),
 ("los None se promedian en silencio", [(X, "    if nulos:\n", "    if nulos == len(valores):\n"), (X, "    ordenados = sorted(valores)  #", "    ordenados = sorted(v for v in valores if v is not None)  #")]),
 ("los presupuestos de las referencias no se comparan con los datos", [(X, "    if difieren:\n        raise ValueError(f\"La referencia", "    if False:\n        raise ValueError(f\"La referencia")]),
 ("leer_semillas incluye run_id >= n_semillas", [(X, "for k in _semillas_escritas(plan, red) if k < plan.n_semillas}", "for k in _semillas_escritas(plan, red)}")]),
 ("oficial desde 2 semillas", [(X, "SEMILLAS_OFICIALES = 30 ", "SEMILLAS_OFICIALES = 2 ")]),
 ("oficial con 29 semillas", [(X, "SEMILLAS_OFICIALES = 30 ", "SEMILLAS_OFICIALES = 29 ")]),
 # --- guardas T3/T5/T9
 ("T3: no se compara la red secuencial", [(X, "        problemas += diferencias_de_red(familia, cfg_red, doc)\n", '        problemas += diferencias_de_red(familia, cfg_red, doc) if familia == "mlp" else []\n')]),
 ("T3: diferencias_de_red ignora perdida.*", [(X, "for d in _diferencias(cfg_red, esperada)]", 'for d in _diferencias(cfg_red, esperada) if not d.startswith("perdida.")]')]),
 ("T3: control solo para run_id 0", [(X, '_candidato_ganador(familia, doc)["semillas"]}', '_candidato_ganador(familia, doc)["semillas"][:1]}')]),
 ("T3: el control se compara DESPUÉS de evaluar la prueba", [(X, "    if control is not None:\n        _exigir_mismas_epocas(curva, control, run_id)\n" + EPOCAS, EPOCAS), (X, "    comienzo_metricas = time.perf_counter()\n", "    if control is not None:\n        _exigir_mismas_epocas(curva, control, run_id)\n    comienzo_metricas = time.perf_counter()\n")]),
 ("T3: particion no oficial admitida", [(X, "    particion, n = rd.particion_oficial(cfg), numero_de_semillas(cfg)", "    particion, n = ev.construir_particion(cfg), numero_de_semillas(cfg)")]),
 ("T5: mejor_red.json solo se compara en `modelo`", [(X, "if load_json(ruta) != plan.mejor_red:", 'if load_json(ruta)["modelo"] != plan.mejor_red["modelo"]:')]),
 ("T5: mejor_red = mayor desviación/empate por mediana (usa desviacion)", [(X, 'key=lambda f: mase[f]["media"])', 'key=lambda f: mase[f]["desviacion"])')]),
 ("T5: solo se exige mejor_red.json si se entrena (no en solo_resumen)", [(X, "    if plan.oficial:\n        exigir_mejor_red(plan)", '    if plan.oficial and not cfg["experimento"]["solo_resumen"]:\n        exigir_mejor_red(plan)')]),
 ("T9: un campo de evidencia ausente en el archivo no cuenta", [(X, "if evidencia.get(c) != v]\n    if doc.get", "if c in evidencia and evidencia[c] != v]\n    if doc.get")]),
 ("T9: no se comprueba el SHA del .pt", [(X, "            elif rd.sha256(str(ruta)) != doc", '            elif clave != "modelo" and rd.sha256(str(ruta)) != doc')]),
 ("T9: huella_red sin base_seed", [(X, '{**bloques, "base_seed": cfg_red["semillas"]["base_seed"], "datos": fechas}', '{**bloques, "datos": fechas}')]),
 ("T9: huella_red sin las fechas de datos", [(X, '["base_seed"], "datos": fechas})', '["base_seed"]})')]),
 ("T9: evidencia sin instrucciones de la CPU", [(X, "/{torch.backends.cpu.get_cpu_capability()}", "")]),
 ("T9: codigo_sha256 constante en la evidencia de la semilla", [(X, '"red_sha256": huella_red(cfg_red), "codigo_sha256": hp.huella_codigo()', '"red_sha256": huella_red(cfg_red), "codigo_sha256": "0"')]),
 ("T9: cerrar no vuelve a comprobar las semillas de otro proceso", [(X, "    comprobar_semillas(plan, plan.redes_resumen)  # también", "    # también")]),
 ("T9: main comprueba solo las redes que corre", [(X, "    comprobar_semillas(plan, plan.redes_resumen)\n    for red in plan.redes_resumen:\n        exigir_fallidas_tolerables(plan, red)\n    serie", "    comprobar_semillas(plan, plan.redes)\n    for red in plan.redes_resumen:\n        exigir_fallidas_tolerables(plan, red)\n    serie")]),
 ("oficial admite --set de semillas.base_seed", [(X, 'PUEDEN_DIFERIR_DE_BASE = ("semillas.n",', 'PUEDEN_DIFERIR_DE_BASE = ("semillas.base_seed", "semillas.n",')]),
 ("oficial admite --set de horizontes.tramos", [(X, 'PUEDEN_DIFERIR_DE_BASE = ("semillas.n",', 'PUEDEN_DIFERIR_DE_BASE = ("horizontes.tramos", "semillas.n",')]),
 # --- modo en vivo
 ("en vivo: carpeta con x_demo/../m1 pasa", [(X, "    completa = Path(ruta).resolve()\n", "    completa = Path(ruta).absolute()\n")]),
 ("en vivo: solo se exige la carpeta, no modelos", [(X, '    for clave in ("carpeta", "modelos"):\n        ruta = cfg["experimento"][clave]', '    for clave in ("carpeta",):\n        ruta = cfg["experimento"][clave]')]),
 ("en vivo: la evidencia dice oficial: true", [(X, "evidencia_de_red(cfg, cfg, particion, None, False)", "evidencia_de_red(cfg, cfg, particion, None, True)")]),
 ("en vivo: conserva semillas de otra red", [(X, "if k not in plan.run_ids and not es_de_otra_red(k)}", "if k not in plan.run_ids}")]),
 ("en vivo: una fallida de la curva se reintenta con otra semilla", [(X, '            guardar_fallida(plan, red, run_id, error, time.perf_counter() - inicio)\n', '            if plan.oficial:\n                guardar_fallida(plan, red, run_id, error, time.perf_counter() - inicio)\n            else:\n                guardar_semilla(plan, red, {**correr_semilla(red.cfg, serie, calendario, plan.particion, run_id + 1000), "run_id": run_id})\n')]),
 # --- mirar la prueba antes de tiempo
 ("el avance muestra la MASE", [(X, LINEA, '    detalle += f" {doc[\'metricas\'][ev.TODAS][\'mase\']:.2f}" if doc["estado"] == COMPLETADA else ""\n' + LINEA)]),
 ("al faltar semillas se imprime el resumen parcial", [(X, "        print(mensaje, flush=True)\n        return 0", "        for _r in plan.redes_resumen:\n            _c = list(leer_semillas(plan, _r).values())\n            if _c:\n                print(resumir(_c)[ev.TODAS])\n        print(mensaje, flush=True)\n        return 0")]),
 ("el error de demasiadas fallidas muestra las MASE de las demás", [(X, "{maximo_de_fallidas(plan.n_semillas)} (T3b). Quedaron", "{maximo_de_fallidas(plan.n_semillas)} (T3b) {[d['metricas'][ev.TODAS]['mase'] for d in leer_semillas(plan, red).values() if 'metricas' in d]}. Quedaron")]),
]


def preparar_base(b: Path) -> None:
    for c in ("src", "tests", "configs"):
        shutil.copytree(RAIZ / c, b / c, ignore=shutil.ignore_patterns("__pycache__"))
    for c in ("data/sintetico/m1", "results/data/m1"):
        shutil.copytree(RAIZ / c, b / c)
    for f in ("run.py", "pyproject.toml", "pytest.ini", "setup.cfg"):
        if (RAIZ / f).is_file():
            shutil.copy(RAIZ / f, b / f)


def corre(i: int):
    nombre, cambios = M[i]
    d = BASE / f"m{i}"
    shutil.copytree(BASE / "base", d)
    for f, a, b in cambios:
        t = (d / f).read_text(encoding="utf-8")
        if t.count(a) != 1:
            return i, nombre, f"NO SE PUDO PLANTAR ({t.count(a)} apariciones: {a[:70]!r})"
        (d / f).write_text(t.replace(a, b), encoding="utf-8")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(d), "OMP_NUM_THREADS": "1"}
    r = subprocess.run([PY, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "--deselect", "x", f"--basetemp={BASE}/tmp{i}",
                        "tests/test_experimento_m1.py"], cwd=d, env=env, capture_output=True, text=True)
    falla = re.findall(r"^(?:FAILED|ERROR) (\S+)", r.stdout, re.M)
    ultimo = (r.stdout.strip() or r.stderr.strip()).splitlines()[-1]
    res = f"detectada | {falla[0].split('::')[-1] if falla else ultimo}" if r.returncode else (
        f"en verde | {ultimo}" if not cambios else f"SOBREVIVE | {ultimo}")
    shutil.rmtree(d)
    shutil.rmtree(BASE / f"tmp{i}", ignore_errors=True)
    return i, nombre, res


if __name__ == "__main__":
    BASE = Path(tempfile.mkdtemp(prefix="an5mut_"))
    preparar_base(BASE / "base") if not (BASE / "base").mkdir() else None
    solo = [int(x) for x in sys.argv[1:]] or range(len(M))
    for i in solo:  # que todas se puedan plantar, antes de correr nada
        for f, a, _ in M[i][1]:
            n = (RAIZ / f).read_text(encoding="utf-8").count(a)
            if n != 1:
                print(f"AVISO {i}: {n} apariciones de {a[:70]!r}", flush=True)
    with ThreadPoolExecutor(5) as grupo:
        for i, nombre, res in grupo.map(corre, solo):
            print(f"{i:>2} | {nombre} | {res}", flush=True)
    shutil.rmtree(BASE)
