# AN-6b — prompt al implementador (Sonnet): sensibilidad de la red al calendario, F12a (2026-12-01)

Eres el implementador de AN-6, bloque B. Repo: carpeta actual, rama `dev/andres-an6`. Python: `.venv/bin/python` (`PYTHONPATH=.`). Trabajas SOLO
en `src/m1_demanda/sensibilidad_red.py` (nuevo), `tests/test_sensibilidad_red_m1.py` (nuevo) y `results/data/m1/sensibilidad_red.json` (nuevo,
generado por el comando). Otro subagente trabaja en `src/viz/figs_m1_redes.py` y sus pruebas: no los toques. Ningún archivo existente cambia.

**Lee primero** `alucinaciones/prompts/AN-6.md` (§1, F12 y las aclaraciones G1–G3: G2 manda: se apaga SOLO en fechas > origen), y
`src/m1_demanda/{ventanas,redes,experimento,evaluacion,exportar_pronosticos}.py` (de `redes`/`experimento`: `RedM1.pronosticar`, `RedGuardada`,
`cargar_modelo`; de `evaluacion`: `mascara_observada`, `construir_particion`; `exportar_pronosticos` como patrón de lectura de config y de
guardas), `src/comun/{results,config}.py`, `configs/m1/experimento.yaml`.

## Qué hacer
`python -m src.m1_demanda.sensibilidad_red [--config configs/m1/experimento.yaml] [--salida <ruta.json>]` (por defecto
`results/data/m1/sensibilidad_red.json`):
1. Modelo = `mejor_red.json["modelo"]`; semilla 0 (run_id 0); `.pt` de `models/m1/`; guarda: el SHA-256 del `.pt` es el de
   `semillas/<modelo>_seed0.json["archivos"]["modelo"]`, el de `pred_test` el de `archivos["pred_test"]`, y los de demanda y calendario los de
   `evidencia`; si no, ValueError claro.
2. Origen = último de prueba de la partición. Serie = `ruta_id, fecha, pasajeros` con NaN en `sin_registro` (como entrega el arnés; con
   `mascara_observada`), truncada en fecha ≤ origen. Calendario completo.
3. Base: `cargar_modelo(...).pronosticar(origen, 30, cuantiles)`.
4. **Guarda (prueba ANTES del código):** el base reproduce las filas de `pred_test_<modelo>.parquet` de ese origen (punto y los 4 cuantiles, por
   ruta y h) con tolerancia relativa 1e-5; si no, ValueError con la diferencia máxima y NO se escribe nada. Si con los archivos reales no se cumple,
   DETENTE y reporta la diferencia.
5. Escenarios: uno por cada entrada de calendario binaria que la red recibe en el decodificador (R5 de `ventanas.py`: las de
   `COLUMNAS_CALENDARIO` más las vacaciones del municipio de origen; léelas de ahí, no las copies a mano). El día de la semana no se apaga (no es
   una señal que pueda «no existir»; dilo en el docstring). Apagar = poner en False esa columna (las `vacaciones_escolares_<municipio>`, para
   vacaciones; nunca `*_conocible_desde`) en las filas con fecha > origen; todo lo demás igual. Un escenario a la vez.
   Comprueba que el tensor de calendario del escenario difiere del base solo en esa columna y que `pasado` es idéntico (prueba).
6. `dias_activos[ruta]` = nº de días del horizonte en que la entrada base vale 1 para esa ruta (sacado del tensor que entra a la red, con la regla
   0.9 ya aplicada). Los escenarios con 0 en todas las rutas se conservan con diferencia 0 exacta.
7. Escribe, atómico y determinista (dos corridas idénticas byte a byte; sin tiempos ni fechas de corrida), este esquema:
   `{"modelo", "run_id", "semilla", "origen", "horizonte", "cuantil": "q0.9", "alcance": "solo los días posteriores al origen (el pasado no cambia)",
   "fechas": [30 ISO], "escenarios": [{"id": "sin_festivo", "etiqueta": "sin festivos", "columnas": [...], "dias_activos": {ruta: int}}],
   "pronosticos": {ruta: {"base": {"punto": [30], "q0.9": [30]}, "sin_festivo": {...}, ...}},
   "diferencia_total_punto": {ruta: {"sin_festivo": Σ(escenario − base)}},
   "reproduccion_base": {"tolerancia_relativa": 1e-5, "max_diferencia_relativa": x},
   "evidencia": {"modelo_sha256", "pred_test_sha256", "calendario_sha256", "demanda_diaria_sha256", "version_torch"}, "nota": "muestra lo que la red aprendió
   del calendario; no es un efecto causal"}`. `id` = `sin_<columna>` (vacaciones: `sin_vacaciones`). Etiquetas en español.
   Ten en cuenta que el tiempo (`max_diferencia_relativa`) depende de la máquina solo si el pronóstico no es idéntico; si varía entre corridas,
   repórtalo.
8. Pruebas en `tests/test_sensibilidad_red_m1.py`, antes del código: con red diminuta y datos falsos pequeños cuando se pueda (mira cómo lo hacen
   `tests/test_exportar_pronosticos_m1.py` y `test_experimento_m1.py`); guarda de reproducción (perturba un valor del pred_test → error y no
   escribe); SHA cambiado → error; apagar solo futuro (cambio en una fecha ≤ origen hace fallar); solo cambia una columna; escenario inactivo =
   diferencia 0 exacta; la serie no contiene nada posterior al origen (perturbar el futuro de la demanda no cambia el JSON); dos corridas
   idénticas; con archivos reales: el JSON versionado es el de una corrida nueva (tolerancia relativa 1e-5 en los números) y el base
   reproduce `pred_test`. Escribe pruebas que puedan fallar ante mutaciones.
9. Corre el comando real una vez; `git status`: solo tus 3 archivos. Corre tus pruebas y `tests/test_no_network.py`
   (solo la parte que no ejecuta `figures`/`export` si tardan: usa `-k importa`). NO la suite completa. Sin commit ni push.
   Esperas: nunca `pgrep -f` en un bucle.

No entrenes, no recalcules métricas, no dibujes. No inventes cifras. Si algo no cuadra, detente y dilo. Líneas ≤ 130 caracteres, funciones
cortas, docstrings en español.

Devuelve: archivos, salida real de pytest, la tabla real de `diferencia_total_punto` y `dias_activos`, `max_diferencia_relativa`, y lo dudoso.
