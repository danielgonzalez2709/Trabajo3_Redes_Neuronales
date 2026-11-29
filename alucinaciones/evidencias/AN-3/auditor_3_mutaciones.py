"""Auditor AN-3, ataque 3: mutaciones en copia temporal (punto 6). Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_3_mutaciones.py [índices]
Cada mutante corre test_ventanas, test_redes y test_fuga con -x y por separado (SOBREVIVE = ninguna falla)."""
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; PY = str(RAIZ / ".venv/bin/python")
BASE = Path(tempfile.mkdtemp(prefix="an3mut_"))
R, V = "src/m1_demanda/redes.py", "src/m1_demanda/ventanas.py"
c_aj = (R, 'hasta_fin = historia[historia["fecha"] <= pd.Timestamp(self._fin)]', "hasta_fin = historia")
c_pre = (R, 'serie = serie[serie["fecha"] <= pd.Timestamp(fin)]  # nada posterior a fin pasa de aquí', "pass")
c_cur = (R, 'serie = serie[serie["fecha"] <= pd.Timestamp(particion.fin_entrenamiento)]', "serie = serie")
c_sd = (V, 's = s[(s["fecha"] >= desde) & (s["fecha"] <= hasta)]', 'hasta = max(hasta, _dia(s["fecha"].max())); s = s[(s["fecha"] >= desde)]')
c_obj = (V, "return np.where(dias <= _dia(fin), np.asarray(y, dtype=float), np.nan)", "return np.asarray(y, dtype=float).copy()")
F60 = "pd.Timestamp(self._fin) + pd.Timedelta(days=30)"
M = [  # (nombre, [(archivo, antes, después), …])
 ("quitar solo el corte de ajustar (redundante)", [c_aj]),
 ("quitar solo el corte de _preparar_entrenador (redundante)", [c_pre]),
 ("quitar solo el corte de la curva en fin_entrenamiento (redundante)", [c_cur]),
 ("quitar solo el corte de serie_diaria", [c_sd]),
 ("quitar solo la máscara de objetivos > fin", [c_obj]),
 ("quitar los 5 cortes juntos", [c_aj, c_pre, c_cur, c_sd, c_obj]),
 ("quitar serie_diaria + máscara de objetivos (quedan los de redes)", [c_sd, c_obj]),
 ("fin de entrenamiento + 1 día en ajustar (sin cortes previos)", [c_aj, c_pre, (R, "entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)", "entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, (pd.Timestamp(self._fin) + pd.Timedelta(days=1)).date(), self.semilla)")]),
 ("k0 con 30 días > fin", [c_aj, c_pre, (R, "k0 = ve.dispersion_por_ruta(serie, inicio, fin,", "k0 = ve.dispersion_por_ruta(serie, inicio, (pd.Timestamp(fin) + pd.Timedelta(days=30)).date(),")]),
 ("k0 con fin + 30 solo en ajustar (la curva no)", [(R, "entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)", "entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla); entrenador.red.theta_ruta.data = rd_k(ve, historia, self)"), (R, "class RedM1:", "def rd_k(ve, h, s):\n    k = ve.dispersion_por_ruta(h, s.cfg['datos']['inicio_entrenamiento'], (pd.Timestamp(s._fin) + pd.Timedelta(days=30)).date(), 1000)\n    return softplus_inversa(torch.tensor(list(k.values()), dtype=torch.float64)).float()\n\n\nclass RedM1:")]),
 ("respaldo con toda la historia", [(R, "self._respaldo = ve.media_por_ruta(hasta_fin, self.cfg[\"datos\"][\"inicio_entrenamiento\"], self._fin)", "self._respaldo = historia[historia['fecha'] >= self.cfg['datos']['inicio_entrenamiento']].groupby('ruta_id')['pasajeros'].mean().to_dict()")]),
 ("respaldo con media <= fin + 30", [(R, "self._respaldo = ve.media_por_ruta(hasta_fin, self.cfg[\"datos\"][\"inicio_entrenamiento\"], self._fin)", "self._respaldo = ve.media_por_ruta(historia, self.cfg['datos']['inicio_entrenamiento'], (pd.Timestamp(self._fin) + pd.Timedelta(days=30)).date())")]),
 ("usar el respaldo al entrenar (media de la ruta)", [(V, "sin_respaldo = np.full(len(diaria.rutas), np.nan)", "sin_respaldo = np.nanmean(diaria.y, axis=1)")]),
 ("estandarizar con train + validación (ajustar y curva)", [c_aj, c_pre, (R, "*_estandarizacion(ejemplos[\"escala\"]))", "*_estandarizacion(ve.construir_ejemplos(serie, calendario, modelo['ventana'], inicio, serie['fecha'].max())['escala']))")]),
 ("estandarizar con validación solo en la curva", [(R, "    parada, perdida_train, perdida_val = ParadaTemprana", "    entrenador.red.media_log_escala.fill_(torch.log(validacion['escala']).mean())\n    parada, perdida_train, perdida_val = ParadaTemprana")]),
 ("train() al pronosticar", [(R, "        self.red.eval()\n        tensores", "        self.red.train()\n        tensores")]),
 ("sin eval() al pronosticar (queda el de ajustar)", [(R, "        self.red.eval()\n        tensores", "        tensores")]),
 ("train() en la pérdida de validación (consume RNG)", [(R, "    red.eval()\n    with torch.no_grad():\n        return _perdida_lote", "    red.train()\n    with torch.no_grad():\n        return _perdida_lote")]),
 ("validación entrena (paso de gradiente en validación)", [(R, "        perdida_val.append(", "        entrenador._paso(_perdida_lote(entrenador.red, validacion, cfg))\n        perdida_val.append(")]),
 ("ignorar conocible_desde", [(V, "vacacion = np.where(aun_no_conocible, 0.0, vacacion)", "pass")]),
 ("conocible_desde <= origen pasa a < (desigualdad)", [(V, "[posicion] > origenes[:, None]", "[posicion] >= origenes[:, None]")]),
 ("conocible_desde contra el ÚLTIMO origen del conjunto (fuga solo en train)", [(V, "[posicion] > origenes[:, None]", "[posicion] > origenes.max()")]),
 ("conocible_desde contra el día objetivo (fuga 0.9)", [(V, "[posicion] > origenes[:, None]", "[posicion] > dias")]),
 ("conocible_desde anulado solo al pronosticar (len(origenes) == 1)", [(V, "vacacion = np.where(aun_no_conocible, 0.0, vacacion)", "vacacion = np.where(aun_no_conocible, 0.0, vacacion) if len(origenes) == 1 else vacacion")]),
 ("especial de la ventana incluye vacaciones sin conocible_desde", [(V, "    vacaciones, conocible = _vacaciones(cal)\n", "    vacaciones, conocible = _vacaciones(cal)\n    especial = np.maximum(especial, np.max(list(vacaciones.values()), axis=0))\n")]),
 ("rellenar hacia atrás (bfill)", [(V, "    return np.where(ultimo >= 0, copiado, np.asarray(escala, dtype=float)[..., None])", "    f = pd.DataFrame(y.reshape(-1, y.shape[-1]).T).bfill().to_numpy().T.reshape(y.shape)\n    return np.where(np.isnan(f), np.where(ultimo >= 0, copiado, np.asarray(escala, dtype=float)[..., None]), f)")]),
 ("rellenar hacia atrás con toda la serie ANTES de ventanear", [(V, "    y = s[\"pasajeros\"].to_numpy()\n", "    y = s.groupby('ruta_id')['pasajeros'].bfill().to_numpy()\n")]),
 ("rellenar antes de ventanear con el futuro de la serie SIN cortar (leer_serie)", [(V, "    return pd.DataFrame({\"ruta_id\": serie[\"ruta_id\"].to_numpy(), \"fecha\": _columna_dia(serie[\"fecha\"]), \"pasajeros\": y})", "    d = pd.DataFrame({\"ruta_id\": serie[\"ruta_id\"].to_numpy(), \"fecha\": _columna_dia(serie[\"fecha\"]), \"pasajeros\": y}).sort_values(['ruta_id', 'fecha'])\n    return d.assign(pasajeros=d.groupby('ruta_id')['pasajeros'].bfill())")]),
 ("escala mira 1 día después del origen", [(V, "    escala = _escalas(y)\n", "    escala = _escalas(np.concatenate([y, np.pad(diaria.y, ((0, 0), (0, 1)), constant_values=np.nan)[:, (origenes - diaria.inicio).astype(int) + 1][..., None]], axis=-1))\n")]),
 ("ventana termina en t + 1", [(V, "np.arange(1 - ventana, 1)", "np.arange(2 - ventana, 2)")]),
 ("regla 3: inicio un mes antes en ajustar", [(R, "inicio, modelo = cfg[\"datos\"][\"inicio_entrenamiento\"], cfg[\"modelo\"]", "inicio, modelo = (pd.Timestamp(cfg['datos']['inicio_entrenamiento']) - pd.Timedelta(days=30)).date(), cfg['modelo']")]),
 ("curva: validación llega a la prueba (objetivos hasta fin + 60)", [c_cur, (R, "particion.fin_busqueda, particion.origenes_validacion[-1], particion.fin_entrenamiento)", "particion.fin_busqueda, particion.origenes_validacion[-1] + pd.Timedelta(days=30), particion.fin_entrenamiento + pd.Timedelta(days=60))")]),
 ("curva: entrena hasta fin_entrenamiento", [(R, "entrenador = _preparar_entrenador(cfg, serie, tabla, particion.fin_busqueda, semilla)", "entrenador = _preparar_entrenador(cfg, serie, tabla, particion.fin_entrenamiento, semilla)")]),
 ("caché global por (cfg, fin, semilla) de la red entrenada", [(R, "        entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)\n        self.perdida_train = [entrenador.epoca() for _ in range(self.epocas)]\n", "        clave = (str(self.cfg), self._fin, self.semilla, self.epocas)\n        if clave not in _CACHE:\n            entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)\n            _CACHE[clave] = (entrenador, [entrenador.epoca() for _ in range(self.epocas)])\n        entrenador, self.perdida_train = _CACHE[clave]\n"), (R, "class RedM1:", "_CACHE = {}\n\n\nclass RedM1:")]),
 ("main evalúa la prueba", [(R, "red, serie, calendario, particion.origenes_validacion,", "red, serie, calendario, particion.origenes_prueba,")]),
 ("main: escala MASE con fin_entrenamiento", [(R, "fin_escala=particion.fin_busqueda", "fin_escala=particion.fin_entrenamiento")]),
 ("pronosticar afina la cabeza con los últimos 60 días <= origen (rompe D2)", [(R, "        ejemplo = ve.ejemplo_de_origen(", "        u = self._historia[(self._historia['fecha'] <= pd.Timestamp(origen)) & (self._historia['fecha'] > pd.Timestamp(origen) - pd.Timedelta(days=60))]\n        if pd.Timestamp(origen).date() > self._fin:\n            self.red.media_log_escala.fill_(float(np.log(u['pasajeros'].clip(lower=1).mean())))\n        ejemplo = ve.ejemplo_de_origen(")]),
]
SOLO = [int(x) for x in sys.argv[1:]]


def corre(i):
    nombre, cambios = M[i]
    d = BASE / f"m{i}"; shutil.copytree(BASE / "base", d)
    for f, a, b in cambios:
        t = (d / f).read_text(encoding="utf-8")
        if a not in t:
            return f"{i:2d} NO APLICADA {nombre}: {a[:50]}"
        (d / f).write_text(t.replace(a, b, 1), encoding="utf-8")
    out, vivo = [], True
    for te in ("ventanas", "redes", "fuga"):
        extra = ["-k", "red_ or redes or curva or red_honesta or la_tramposa or sin_red or auditor or caja or en_train_cada or cache or d2_"] if te == "fuga" else []
        r = subprocess.run([PY, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", f"tests/test_{te}_m1.py", *extra], cwd=d, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           env={**os.environ, "OMP_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"})
        f = re.search(r"^(?:FAILED|ERROR) \S+?::(\S+)", r.stdout, re.M)
        vivo &= r.returncode == 0
        out.append(f"{te}={'ok' if r.returncode == 0 else 'FALLA ' + (f.group(1)[:70] if f else '?' + r.stdout[-100:])}")
    shutil.rmtree(d)
    return f"{i:2d} {'SOBREVIVE' if vivo else 'muerta   '} {nombre} | " + " ; ".join(out)


for c in ("src", "tests", "configs", "data/processed/m1", "data/sintetico", "pytest.ini"):
    o = RAIZ / c
    (BASE / "base" / c).parent.mkdir(parents=True, exist_ok=True)
    (shutil.copytree if o.is_dir() else shutil.copy)(o, BASE / "base" / c)
try:
    with ThreadPoolExecutor(6) as ex:
        for l in ex.map(corre, SOLO or range(len(M))):
            print(l, flush=True)
finally:
    shutil.rmtree(BASE)
