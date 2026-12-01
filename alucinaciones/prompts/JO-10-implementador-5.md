# JO-10 — prompt de la sesión principal a `implementador` (Sonnet), parte 3: figuras comunes de M2, 2026-12-01

Mensaje de José que lo origina: «sí, apruebo los 5, continua» (seguir con JO-10 hasta cerrarla).

## Prompt

Tarea: JO-10, parte 3 de 3 — figuras mínimas COMUNES del Anexo para cada red neuronal final de M2 (CNN propia y ajuste fino
de ResNet-18). Rama `dev/jose`; no hagas commits ni push. Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. Español neutro y
profesional en títulos, ejes y pies. Solo lectura de `results/`: NO entrenes ni recalcules nada.

### Lee antes de empezar
- `CLAUDE.md` (prueba primero, nada inventado).
- `docs/spec/SPEC.md`: Anexo, «Figuras mínimas comunes, para cada red neuronal final de cada módulo» (diagrama de arquitectura
  con capas, dimensiones de entrada y salida, activaciones y parámetros entrenables; curvas de aprendizaje con pérdida de
  entrenamiento y validación por época señalando dónde actuó la parada temprana; resultados de la búsqueda: desempeño en
  validación de las configuraciones probadas; comparación entre modelos: métrica principal con su variabilidad entre las 30
  semillas, p. ej. cajas).
- `docs/spec/partes/jose.md` §3.3 (JO-5 D1–D10: búsqueda en 2 rondas para la CNN propia, presupuesto 30 = 15 + 15; JO-6
  D11–D16: semilla 0 = modelo final; curvas/ y arquitectura/ de la semilla 0 y los de la búsqueda como `<modelo>_busqueda.json`).
- El patrón ya aceptado en M3, para imitar estilo y estructura: `src/viz/figs_m3.py` (`fig_red_arquitectura`,
  `fig_red_curvas` + `_marcar_parada`, `fig_busqueda`, `fig_cajas`) y sus pruebas (búscalas con `rg -l figs_m3 tests`).
- Lo existente de M2: `src/viz/figs_m2.py` y cómo se llaman sus figuras (busca con `rg` en `src/m2_conduccion/` y `run.py`
  quién las genera y cómo entra M2 en `run.py figures`).
- Datos de entrada: `results/data/m2/arquitectura/{cnn_propia,ajuste_fino}.json`, `results/data/m2/curvas/{cnn_propia,ajuste_fino}.json`,
  `results/data/m2/hpo_ensayos.json` y `results/data/m2/hpo_ensayos_cnn_propia_ronda1.json`, `results/data/m2/summary.json`
  y las métricas por semilla de `results/data/m2/semillas/`. Inspecciona sus claves reales antes de escribir nada.

### Qué hacer
- En `src/viz/figs_m2.py`: funciones para (a) arquitectura de cada red (para el ajuste fino, a nivel de bloques de ResNet-18 +
  cabeza, con parámetros entrenables según lo descongelado; todo sale de `arquitectura/*.json`); (b) curvas de pérdida
  train/validación por época de la semilla 0, marcando la época elegida por la parada temprana (y F1 macro de validación si
  está en el JSON); (c) búsqueda: F1 macro de validación por ensayo, para la CNN las dos rondas distinguidas; (d) cajas de F1
  macro de prueba de las 30 semillas de CNN propia y ajuste fino, con la logística como punto (determinista, 1 corrida).
- Guardarlas en `blog/docs/figures/m2/` con nombres claros (p. ej. `arquitectura_cnn_propia.png`, `curvas_ajuste_fino.png`,
  `busqueda_hpo.png`, `cajas_f1_semillas.png`) y conectarlas al mecanismo existente de generación de M2 (la etapa o función que
  ya regenera las figuras de M2 / `run.py figures`) SIN tocar `run.py` ni `src/comun/`. Si conectarlas exige tocar un
  compartido, no lo hagas: deja un comando propio de M2 documentado y repórtalo.
- Regenerar SOLO las figuras nuevas; las PNG versionadas existentes no deben cambiar (comprueba con `git status`; si alguna
  cambia, restáurala con `git checkout` y repórtalo).
- Cifras en las figuras: con coma decimal como el resto del blog de M2 (revisa `figs_m2.py`).

### Pruebas primero
- `tests/` (archivo de figuras de M2 existente o uno nuevo): cada función produce una figura con los datos reales o un fixture
  mínimo; la época marcada coincide con la del JSON; el número de puntos de la búsqueda = número de ensayos de los JSON (30 de
  la CNN = 15 + 15; 10 del ajuste fino); las cajas tienen 30 valores por red y coinciden con la media de `summary.json`.

### Aceptación
- Pruebas en verde (las nuevas + `tests/test_no_network.py`).
- Las 4 familias de figuras existen en `blog/docs/figures/m2/` para ambas redes.
- `git status`: solo tus archivos y las PNG nuevas.

Reporte: archivos, figuras generadas (rutas), cifras clave que muestran (de dónde salen), comando para regenerarlas, pruebas y
decisiones [PROPUESTO].
