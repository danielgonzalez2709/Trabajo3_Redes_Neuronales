# JJ-7 — prompt del orquestador (Opus 5.5) al revisor-spec (Sonnet), verificador de JJ-7, 2026-11-28

Revisa la tarea JJ-7 del Trabajo 3 (M3, Juan José; rama `dev/juanjose`, repositorio `C:\Repositorios\Trabajo3_Redes_Neuronales`):
exportación del recomendador de dos torres ya entrenado a la app. Solo lees y ejecutas; NO edites nada. Usa
`.venv\Scripts\python` (o `.venv/Scripts/python` en Bash).

## Qué revisar (ni más ni menos)
1. **Contrato núcleo §5.8** (`docs/spec/SPEC.md` §5.7–§5.8) y su esquema ejecutable `app/lib/contratos.ts` (validadores de M3,
   `validarCasosM3`, `validarCoherenciaM3`) y `app/lib/recomendar.ts`: compáralos CAMPO POR CAMPO contra los 4 JSON reales de
   `app/public/model/m3/` (`perfil_nuevo.json`, `destinos.json`, `usuarios.json`, `casos_paridad.json`). Abre los JSON con
   Python y comprueba tipos, longitudes, orden, que `juguete` sea `false` en los 4, ids como texto, dimensiones coherentes
   (salida de la torre = dimensión de los embeddings), top-K no creciente, `len(top_k) == k` en los casos, `top_k ≥ k_max` en
   usuarios, ningún visto en ningún top-K, calificaciones enteras 1..5. Corre `npm --prefix app test` y reporta el resultado de
   `app/tests/servido.test.ts`.
2. **Enunciado** (Anexo de `docs/spec/SPEC.md`, «Aplicación web», viñeta Recomendación): «elegir un usuario existente o crear
   un perfil nuevo y ver sus K destinos recomendados junto con su historial. Debe tener un listado de preferencias para
   elegir y que esto lleve a las recomendaciones de destinos de viaje», y «la aplicación debe usar los modelos guardados, sin
   reentrenar». ¿Los archivos dan todo lo necesario para eso?
3. **Decisiones D20–D25** (texto abajo) contra lo implementado en `src/m3_recomendacion/exportar.py` y los JSON.
4. **Que no se reentrena nada**: `exportar.py` solo carga `models/m3/red.pt` y `red.json`; no llama `ajustar`, no crea
   optimizadores ni hace pasos de gradiente. Que `run.py export` funciona sin `--config` (núcleo §4.1) y lo llama
   `src/comun/cli.py::_export` vía `main(None)`.
5. Que no se tocaron archivos de otros: `git status` y `git diff --stat` (deben cambiar solo `tests/test_export_m3.py`,
   `src/m3_recomendacion/exportar.py`, `src/m3_recomendacion/README.md`, `app/public/model/m3/*.json`,
   `results/data/m3/embeddings_2d.json`, y los archivos de `alucinaciones/prompts/JJ-7*.md`).
6. Corre `.venv\Scripts\python run.py export` dos veces y compara los hashes de los 5 archivos; corre
   `.venv\Scripts\python -m pytest -q tests/test_export_m3.py tests/test_fuga_m3.py tests/test_juguetes_app.py`.

## Decisiones de Juan José (D20–D25)
- D20. Modelo exportado: `models/m3/red.pt` (semilla 0 según `red.json`; no es de las casi degeneradas 8, 10, 13, 16).
- D21. Preferencias del perfil nuevo: un grupo «Tipos de destino que te interesan» con las 5 opciones reales de Preferences
  (Beaches, Historical, Nature, Adventure, City), etiquetas en español y codificación one-hot en el MISMO orden que en el
  entrenamiento (`columnas_usuario` de `red.json`: adventure, beaches, city, historical, nature); sin demografía. Torre de
  usuario = la de la red con el embedding de id en cero (dropout de id), exportada como capas {W salida × entrada, b,
  activacion}; debe reproducir `vector_usuario_sin_id`. El aviso debe advertir que en los datos solo hay 3 combinaciones de
  preferencias y que cualquier otra es una extrapolación.
- D22. `destinos.json`: los 1 000 destinos con id como texto, nombre, embedding de la torre de destinos, sesgo y
  `embedding_2d` con t-SNE de scikit-learn (semilla fija, parámetros declarados) sobre los embeddings; las mismas coordenadas
  en `results/data/m3/embeddings_2d.json`; atributos opcionales tipo y lugar.
- D23. `usuarios.json`: los 999 usuarios como «Usuario <id>» (sin nombre ni correo), con historial conocido (train ∪
  validación, con nombre del destino y origen) y `top_k` = 10 con la red excluyendo vistos; los 141 sin interacciones con
  historial vacío y top-K desde la torre sin id (sus preferencias).
- D24. `perfil_nuevo.json`: `k_defecto` = 5, `k_max` = 10, puntaje = producto punto + sesgo, `excluir_vistos` = true;
  desempate idéntico a `app/lib/recomendar.ts` (id ascendente como texto).
- D25. `casos_paridad.json`: ≥ 12 casos que cubran las 3 combinaciones reales, una sola preferencia, todas, (ninguna: NO, el
  contrato exige ≥ 1 opción), casos con vistos y K = 1, 5 y 10; cada uno con `vector_usuario` y `top_k` calculados en Python.

## Formato de tu respuesta
Veredicto APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO. Lista de hallazgos numerados, cada uno con archivo:línea o
campo del JSON, qué dice el Spec/contrato/decisión, qué hay, y gravedad (bloqueante / menor). Salidas reales de los comandos.
No propongas cambios al Spec ni a archivos de otros; si el contrato no alcanza, dilo como hallazgo para escalar.

---

## 2.ª vuelta (mensaje del orquestador al mismo revisor-spec, 2026-11-28)

Corregí tu hallazgo 1 en `src/m3_recomendacion/exportar.py` (solo el bloque `if __name__ == "__main__"`, que ahora llama
`main(sys.argv[1:])`, y el docstring de `main`; `main(None)` sigue sin leer `sys.argv`). Verifica SOLO esto, sin editar nada:
(a) `python -m src.m3_recomendacion.exportar --app <scratch>/app --embeddings-2d <scratch>/e2d.json` escribe únicamente en el
scratch y no toca `app/public/model/m3/` ni `results/data/m3/embeddings_2d.json` (compara hashes y fechas antes/después);
(b) `.venv\Scripts\python run.py export` sigue funcionando sin `--config` y da los mismos hashes; (c) nada más cambió en el
archivo frente a tu revisión. Los hallazgos 2 (D20–D25 en juanjose.md, JJ-7 ✅) los hace el orquestador en el cierre; 3 y 4 no
se cambian. Veredicto corto.
