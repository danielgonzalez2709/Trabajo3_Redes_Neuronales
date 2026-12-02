# AN-6a — prompt al implementador (Sonnet): figuras de las redes de M1 (2026-12-01)

Eres el implementador de AN-6, bloque A. Repo: carpeta actual, rama `dev/andres-an6` (ya creada). Python: `.venv/bin/python` (usa
`PYTHONPATH=.` si hace falta). Trabajas SOLO en `src/viz/figs_m1_redes.py` (nuevo), `tests/test_figs_m1_redes.py` (nuevo) y
`docs/aportes/figuras_m1_redes.md` (nuevo). Otro subagente trabaja a la vez en `src/m1_demanda/sensibilidad_red.py`,
`tests/test_sensibilidad_red_m1.py` y `results/data/m1/sensibilidad_red.json`: no los toques.

**Lee primero** `alucinaciones/prompts/AN-6.md` completo (§1 reglas, §2 F1–F11 y F13, F8, F9, F10 y las aclaraciones G1–G3 del final, que
mandan). Es la especificación literal de Andrés; impleméntala tal cual, nada más ni menos. Lee también: Anexo de `docs/spec/SPEC.md`
(líneas 639–646 y 788–812), `src/viz/{estilo,paleta,figs_m1_datos,figs_m1_operacion,figs_m1_valor}.py`, `src/viz/figs_m3.py` (solo patrón
visual de `fig_red_arquitectura`, `fig_red_curvas`, `fig_busqueda`, `fig_cajas`; no importes nada de M3), `tests/test_figs_m1_*.py`,
`tests/test_no_network.py` (`figuras_a_temporal`), el bloque `m3-red-curvas` de `blog/secciones/07-m3-recomendacion.md` y
`docs/aportes/valor_pronostico_m1.md` (formato).

## Decisiones de diseño (orquestador, dentro de lo decidido)
- Firma: `fig_<nombre>(carpeta, destino) -> Path`; las que necesitan `data/processed/m1/` llevan un tercer argumento con valor por defecto
  (`datos: Path = CARPETA_DATOS`), y `generar(carpeta_resultados=None, carpeta_figuras=None, carpeta_datos=None)`. Las figuras por red
  (F3, F4) son `fig_arquitectura(carpeta, destino, modelo)` / `fig_curvas(carpeta, destino, modelo)` con `modelo` ∈ redes de `summary.json`.
- Colores de modelo: importa `figs_m1_valor.color_modelo` y `ETIQUETA_MODELO` (GRU naranja, MLP verde, regresión azul, ingenuo amarillo); la
  LSTM de F5 necesita un color propio que no choque. Lo real va en `paleta.TINTA`. Texto siempre en tinta. Color por ruta solo en F11.
- Pies con `textwrap` y posición bajo los ejes (no `wrap=True`); que no tapen nada. Coma decimal en TODO texto y en los ejes (formateadores).
- Errores: una función `_leer_json/_leer_parquet(ruta, comando)` que lanza `FileNotFoundError` con el comando que lo genera
  (`python run.py m1 --config configs/m1/experimento.yaml`, `python run.py m1-hpo --config configs/m1/hpo.yaml`,
  `python -m src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml` (compruébalo en su `_cli`), `python -m src.m1_demanda.sensibilidad_red`).
- Ninguna cifra ni nombre de modelo escrito a mano: número de semillas, orígenes, épocas, MASE, etc. se leen. Los 30 archivos de semillas se
  cuentan contra `summary.json["n_semillas"]` (ValueError si faltan).
- Textos: ordinales y términos en español; «GRU», «MLP», «MASE», «P90» son admisibles.
- Archivos ya comprobados por el orquestador: los 40 orígenes son cada 7 días exactos (F1b sin huecos ni traslapes: 280 días por ruta); no hay
  NaN en `pred_test`; la media de las filas `h` de las referencias = total de `summary.json` (dif ≤ 1e-15); suma de parámetros = 10 931 (GRU) y
  9 203 (MLP); en diciembre de 2023 `fin_de_anio` empieza el 10. No hardcodees nada de esto: las pruebas lo comprueban leyendo.
- F13: los tres peores pares (origen, ruta) son hoy los tres de la ruta 11001-15759 y dos se traslapan en días: el pie lo dice SOLO si los
  datos lo muestran (texto calculado).
- F5: en `secuencial`, GRU y LSTM distintos por `params["modelo.tipo"]`; en `mlp` un solo color. Estrella de la ganadora en (numero,
  mase_media). Marcas de los 3 de `top3_reevaluacion` con barras ± `desviacion` (dilo en la leyenda: media ± desviación de 5 semillas, número
  leído). Los ensayos con `estado` distinto al completado se marcan aparte (mira el literal real en el JSON).
- F4, eje y: la pérdida es la NLL de la familia de la red (`config` de la red congelada: Poisson o binomial negativa) + peso × pinball, media por
  objetivo observado (`redes.perdida_total`). Si la familia no está en los JSON de `curvas/` o `arquitectura/`, léela de
  `hpo_ensayos.json` (`ganadora.params["perdida.familia"]`, con la familia de red que corresponda) y el peso de donde esté realmente
  (busca en los JSON; si no está, no lo inventes: di «NLL + pinball ponderada»). Si las pérdidas de una red están en escala muy distinta de la
  otra, cada figura es independiente: no hay que igualar ejes.
- F12 (solo la figura) `fig_sensibilidad_calendario(carpeta, destino)`: lee `sensibilidad_red.json`, esquema fijado:
  `{"modelo", "run_id", "semilla", "origen", "horizonte", "cuantil": "q0.9", "alcance": texto, "fechas": [30 fechas ISO],
  "escenarios": [{"id": "sin_festivo", "etiqueta": "sin festivos", "columnas": [...], "dias_activos": {ruta: int}}],
  "pronosticos": {ruta: {"base": {"punto": [...], "q0.9": [...]}, "<id>": {...}}},
  "diferencia_total_punto": {ruta: {"<id>": float}}, "reproduccion_base": {...}, "evidencia": {...}}`, con diferencia = Σ(escenario − base) en
  pasajeros de los 30 días. Dibuja un panel por ruta con el punto base y el de cada escenario ACTIVO en esa ruta (dias_activos > 0) y la
  diferencia con signo en la leyenda; los inactivos en todas las rutas se nombran en el pie («sin efecto posible: 0 días en el horizonte»). Pie:
  «muestra lo que la red aprendió del calendario; no es un efecto causal». `generar()` la incluye. Mientras el otro subagente no haya
  escrito el JSON real, las pruebas con archivos reales de esa figura se saltan (`skipif` por archivo inexistente) pero las de falsos corren siempre.
  Si el JSON no existe, `generar()` lanza FileNotFoundError con el comando, como con cualquier otro.

## Pasos
1. Pruebas primero (F8) con archivos falsos; luego el código; luego las comprobaciones con archivos reales (F2: `evaluacion.metricas_desde_archivo`
   en la PRUEBA, no en el módulo; F3; F6 con tolerancia 1e-9). Para comprobar textos, intercepta `guardar_figura` con monkeypatch y
   examina los textos de la `Figure` (incluye `fig.texts`, títulos, leyendas, anotaciones). Comprueba que el módulo no importa torch en un
   subproceso limpio (`python -c "import sys, src.viz.figs_m1_redes; assert 'torch' not in sys.modules"`), y que nunca se lee `redes/`
   (carpeta falsa con trampas y, además, monkeypatch de lectura). Cada comprobación tiene que poder fallar: escribe las pruebas pensando en
   mutaciones (cifra fija, otro origen, otra semilla, media en vez de mínimo-máximo, orden de `h` como texto, ensayo fallido borrado).
2. Orden de las figuras: F1, F2, F3, F4, F5, F6, F11, F13, F12 (solo figura), F1b, F7. Dime cuánto tardó F1b y F7.
3. Genera SOLO con `PYTHONPATH=. .venv/bin/python -c "from src.viz import figs_m1_redes as f; print(f.generar())"`. NO corras `run.py figures`.
4. F9: abre CADA PNG con Read y revisa lo que pide F9; corrige y vuelve a mirar. Informa de qué ajustaste en cada una.
5. F10: `docs/aportes/figuras_m1_redes.md`, con 1–2 cifras reales por imagen; cada cifra, leída de los archivos y anotada (en un comentario
   HTML) con su origen. Cada `::: figura` debe poder pegarse tal cual; además una frase de lectura con `[[fig:…]]`. No edites la sección 04.
6. Corre `tests/test_figs_m1_redes.py`, `tests/test_figs_m1_datos.py`, `tests/test_figs_m1_operacion.py` y `tests/test_no_network.py`. NO corras la
   suite completa. Esperas: nunca `pgrep -f` en un bucle; corre en primer plano con `timeout`.
7. `git status`: solo tus archivos y tus PNG `blog/docs/figures/m1/m1_redes_*.png`. Si cambió otra cosa, `git checkout --` a eso y dilo.
   NO hagas commit ni push: lo hace el orquestador.

Reglas: no toques `src/m1_demanda/**`, `configs/`, `results/`, `models/`, `app/`, `notebooks/`, `run.py`, `src/comun/`, ni archivos de otros.
No inventes cifras ni textos; si falta algo, `TODO(dato-faltante)` y dilo. Si algo no cuadra o contradice la spec, detente y repórtalo.
Líneas ≤ 130 caracteres, funciones cortas, docstrings en español. Nada de lógica repetida: un ayudante por idea.

Devuelve: lista de archivos y PNG, salida real de pytest, lo revisado en F9, tiempos, y todo lo dudoso.
