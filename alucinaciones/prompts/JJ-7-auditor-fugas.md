# JJ-7 — prompt del orquestador (Opus 5.5) al auditor-fugas (Opus), 2026-11-28

Auditoría adversarial de fuga de información en la tarea JJ-7 del Trabajo 3 (M3, Juan José; rama `dev/juanjose`,
repositorio `C:\Repositorios\Trabajo3_Redes_Neuronales`): exportación del recomendador de dos torres ya entrenado a la app
(`src/m3_recomendacion/exportar.py`, `tests/test_export_m3.py`, salidas `app/public/model/m3/*.json` y
`results/data/m3/embeddings_2d.json`). Usa `.venv\Scripts\python`. No edites código de producción; si escribes una prueba
nueva que demuestre ausencia o presencia de fuga, ponla SOLO en `tests/test_export_m3.py` y dilo.

Reglas del proyecto que aplican (núcleo §0, CLAUDE.md, `docs/spec/partes/juanjose.md` D8–D10, D15, D23):
- M3: ninguna interacción de PRUEBA puede usarse para entrenar ni para construir lo exportado, más allá de evaluar.
- D10: el historial conocido de un usuario es train ∪ validación; un destino ya visto nunca se recomienda.
- D15: índices de id calculados solo con train; índice 0 = «sin id» (perfiles nuevos, usuarios y destinos sin train).
- D6: nombre y correo de los usuarios no pasan a ninguna salida.

Qué verificar:
1. Los `top_k` de `usuarios.json` excluyen EXACTAMENTE train ∪ validación de cada usuario (contra
   `data/processed/m3/interacciones.parquet`); el `historial` exportado es train ∪ validación y no contiene ninguna interacción
   de prueba (comprueba por `(usuario_id, destino_id)` y por `(origen, id_origen)`).
2. Que nada de prueba entra en lo exportado: ¿`exportar.py` descarta prueba antes de cualquier cálculo? ¿El mapa de ids, los
   embeddings, los sesgos, la t-SNE, los casos de paridad o los textos dependen de alguna interacción de prueba? Haz la prueba
   de invariancia: altera o elimina las interacciones de prueba en una copia temporal de `data/processed/m3/` (o con el API de
   `exportar` si acepta rutas) y comprueba que los 5 archivos salen byte a byte iguales. Ojo: `red.json["mapa_ids"]` se
   comprueba contra `indices_de_id` (solo train): alterar prueba no debe romperlo.
3. Que `exportar.py` no lee salidas calculadas con todas las interacciones ni salidas de evaluación (guardas de
   `tests/test_fuga_m3.py`: `PROHIBIDAS_PARA_MODELOS`, `SALIDAS_DE_EVALUACION_M3`), y que `tests/test_fuga_m3.py` sigue en
   verde. Si la prueba de identidad del modelo (D20) lee `results/data/m3/semillas/red_seed0.json`, eso es solo en la prueba,
   no en `exportar.py`.
4. Que el top-K de un usuario CON train usa su embedding de id aprendido solo con train (el modelo fue entrenado en JJ-5 solo
   con train y validación para la parada temprana; aquí no se reentrena: comprueba que no hay `ajustar`, optimizador ni
   gradiente).
5. Privacidad (D6): ningún nombre ni correo de usuario en los JSON (si existen los CSV crudos en `data/raw/m3/`, contrasta los
   valores de `Name` y `Email`).
6. Cualquier otra vía de fuga que encuentres (p. ej. que el orden o el contenido de los `top_k` de usuarios revele el destino
   de prueba más allá de lo que haría el modelo; que la t-SNE use algo distinto de los v_i; que los casos de paridad usen
   historiales de usuarios reales con prueba).

Formato: veredicto SIN FUGA / FUGA (con evidencia), hallazgos numerados con archivo:línea, gravedad, y las pruebas que
corriste o escribiste con su salida real.
