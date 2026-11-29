"""Auditor AN-1, ataque 5: mutaciones en copia temporal. Uso: .venv/bin/python <este archivo> <carpeta_copia_base> (la crea quien llama)."""
import os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
BASE, PY = Path(sys.argv[1]), sys.argv[2]
EV, RF = "src/m1_demanda/evaluacion.py", "src/m1_demanda/referencia.py"
M = [
 ("ev: ajustar recibe toda la serie (anomalo, despachos)", EV, 'observada.rename(columns={"y": "pasajeros"})[COLUMNAS_AJUSTE].copy(deep=True)', 'observada.rename(columns={"y": "pasajeros"}).assign(anomalo=False)'),
 ("ev: sin copia del calendario", EV, "calendario.copy(deep=True))", "calendario)"),
 ("ev: ajusta una vez por origen", EV, "    pred = pd.concat([_pronosticar_origen(modelo, o,", "    [modelo.ajustar(_entrada_de_ajustar(observada), calendario.copy(deep=True)) for _ in origenes]\n    pred = pd.concat([_pronosticar_origen(modelo, o,"),
 ("ev: máscara rellena con el futuro (bfill)", EV, '"y": np.where(sin_registro, np.nan, y)})', '"y": pd.Series(np.where(sin_registro, np.nan, y)).bfill().to_numpy()})'),
 ("ev: no enmascara", EV, "np.where(sin_registro, np.nan, y)", "y"),
 ("ev: enmascara anómalos", EV, "sin_registro = serie[COLUMNA_MASCARA].to_numpy(dtype=bool)", 'sin_registro = serie[COLUMNA_MASCARA].to_numpy(dtype=bool) | (serie["anomalo"].to_numpy(dtype=bool) if "anomalo" in serie else False)'),
 ("ev: escala con toda la serie", EV, "y_train = _tramo_contiguo(grupo, ruta, inicio, fin)", 'y_train = _tramo_contiguo(grupo, ruta, inicio, max(grupo["fecha"]))'),
 ("ev: escala un día más allá del corte", EV, "y_train = _tramo_contiguo(grupo, ruta, inicio, fin)", "y_train = _tramo_contiguo(grupo, ruta, inicio, fin + pd.Timedelta(days=1))"),
 ("ev: metricas ignora fin_escala", EV, "escalas = escalas_por_ruta(serie, particion, fin)", "escalas = escalas_por_ruta(serie, particion)"),
 ("ev: sin guarda objetivo <= fin_escala", EV, 'if pred["fecha"].min() <= fin_escala:', "if False:"),
 ("ev: guarda con < en vez de <=", EV, 'if pred["fecha"].min() <= fin_escala:', 'if pred["fecha"].min() < fin_escala:'),
 ("ev: escala permite fin > train", EV, "if not inicio < fin <= particion.fin_entrenamiento:", "if not inicio < fin:"),
 ("ev: pasa origen + 1 al modelo", EV, "modelo.pronosticar(origen, horizonte, list(cuantiles))", "modelo.pronosticar(origen + pd.Timedelta(days=1), horizonte, list(cuantiles))"),
 ("ev: y del modelo en vez de la serie", EV, 'unido = _unir_observado(pred.rename(columns={"y": "y_pred"}), observada)', 'return pred'),
 ("ev: no exige los 40 orígenes en el archivo", EV, 'if set(_columna_fecha(pred["origen"])) != set(particion.origenes_prueba):', "if False:"),
 ("ev: validación puede pasar de fin_entrenamiento", EV, "if ultimo_val + pd.Timedelta(days=horizonte) > fin:", "if False:"),
 ("ev: validación 1 origen antes de fin_busqueda", EV, ".days // paso + 1", ".days // paso + 2"),
 ("ev: dispersión con toda la serie", EV, "_dispersion_ruta(_tramo_contiguo(g, r, particion.inicio_entrenamiento, particion.fin_entrenamiento), r)", "_dispersion_ruta(_tramo_contiguo(g, r, particion.inicio_entrenamiento, max(g['fecha'])), r)"),
 ("ref: ingenuo sin corte en el origen y rezago fijo 7", RF, "        vv = vv[: t0 + 1]  # solo fechas <= origen\n        h = np.arange(1, horizonte + 1)\n        punto = _punto_ingenuo(vv, np.full(h.shape, t0), h, self.retroceso)", "        h = np.arange(1, horizonte + 1)\n        punto = vv[np.minimum(t0 + h - 7, len(vv) - 1)]"),
 ("ref: errores del ingenuo hasta fin + 30", RF, "ok = t0g + hg <= self._n_fin  # objetivo <= fin_entrenamiento", "ok = t0g + hg <= self._n_fin + 30"),
 ("ref: medias móviles centradas + sin corte", RF, "rolling(self.vc, min_periods=1).mean()", "rolling(self.vc, min_periods=1, center=True).mean()"),
 ("ref: regresión sin corte + centradas", RF, "vv = self._v[ruta][: t0 + 1]  # solo fechas <= origen\n        h = np.arange(1, horizonte + 1)\n        X =", "vv = self._v[ruta]\n        h = np.arange(1, horizonte + 1)\n        X ="),
 ("ref: parámetros con toda la serie", RF, "vt = v[: self._n_fin + 1]  # parámetros solo con fechas <= fin_entrenamiento", "vt = v[: self._n_fin + 31]"),
 ("ref: regla 3 rota (no filtra inicio)", RF, "s = s[s[\"fecha\"] >= self.inicio]", "s = s.assign(pasajeros=s['pasajeros'] + s.loc[s['fecha'] < self.inicio, 'pasajeros'].mean())[s[\"fecha\"] >= self.inicio]"),
 ("ref: regla 0.9 ignorada", RF, "cals[aun_no_conocible, cols.index(vac)] = 0.0", "pass"),
 ("ref: regla 0.9 ignora el calendario en su _media (normaliza con toda la serie)", RF, "float(np.nanmean(np.log1p(vt)))", "float(np.nanmean(np.log1p(v)))"),
 ("ref+: media global sumada al intercepto", RF, "zhat = self._modelo[ruta].predict(X)", "zhat = self._modelo[ruta].predict(X) + 1e-6 * np.nanmean(self._v[ruta])"),
 ("ref: 20+21 juntas (centrada y sin corte)", RF, None, None),
]
RESTO = sys.argv[3:]  # índices; sin ellos, todas
def corre(i):
    n, f, a, b = M[i]
    d = BASE.parent / f"mut{i}"; shutil.copytree(BASE, d, symlinks=True)
    p = d / f; t = p.read_text(encoding="utf-8")
    if a is None:
        for j in (20, 21): t = t.replace(M[j][2], M[j][3], 1)
        a = b = "class"
    if t.count(a) < 1: return f"{i:2d} NO APLICADA {n}"
    p.write_text(t.replace(a, b, 1), encoding="utf-8")
    out = []
    for te in (["tests/test_fuga_m1.py", "tests/test_evaluacion_m1.py"] if f == EV else ["tests/test_fuga_m1.py", "tests/test_referencia_m1.py"]):
        r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", te], cwd=d, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"})
        m = re.search(r"(\d+) failed", r.stdout); e = re.search(r"(\d+) error", r.stdout)
        out.append(f"{te[11:-6]}={m.group(1) if m else 0}" + (f"+{e.group(1)}err" if e else ""))
    shutil.rmtree(d)
    vivo = all("=0" in x for x in out)  # los errores de fixture por archivos no copiados no cuentan
    return f"{i:2d} {'SOBREVIVE' if vivo else 'muerta   '} {' '.join(out):50s} {n}"
with ThreadPoolExecutor(7) as ex:
    for l in ex.map(corre, [int(x) for x in RESTO] or range(len(M))): print(l, flush=True)
