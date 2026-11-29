# JJ-7 — prompt del orquestador (Opus 5.5) al documentador, 2026-11-28

Actualiza `C:\Repositorios\Trabajo3_Redes_Neuronales\docs\MEMORIA.md` por el cierre de la tarea JJ-7 (Juan José). Reglas: NO
borres nada de otros integrantes; mantén el archivo ≤ 150 líneas (si te pasas, condensa SOLO líneas de Juan José/M3, sin perder
datos vigentes); estilo y formato iguales a los existentes; solo editas ese archivo. Sin commits.

Cambios:
1. **Estado:** agrega, después de la viñeta de JJ-5, una viñeta:
   «JJ-7 (exportación de M3 a la app) en `dev/juanjose`, pendiente de PR: `run.py export` → `src/m3_recomendacion/exportar.py`
   (sin `--config`; carga `models/m3/red.{pt,json}`, semilla 0, sin reentrenar; descarta prueba al leer) escribe los 4 JSON reales
   de `app/public/model/m3/` (`juguete: false`; 1,10 MB en total) y `results/data/m3/embeddings_2d.json` (t-SNE de los v_i, misma
   que `destinos.json`, para la figura de JJ-6). Perfil nuevo: «Tipos de destino que te interesan» con las 5 preferencias (orden
   del entrenamiento: Aventura, Playas, Ciudad, Historia, Naturaleza) y la torre de usuario 5→64→32 sin id (|Δ| 6,2e-8 frente a la
   red; pesos en float32 corto, no a 6 decimales: así daba 3,0e-6). 14 casos de paridad; 29 top-5 distintos en las 31 selecciones.
   `tests/test_export_m3.py` (54 pruebas, 3 `lento` por bits exactos de Windows). npm 163 pasadas; pytest 757 pasadas. Revisado por
   revisor-spec (aprobado con observaciones), auditor-fugas (SIN FUGA; mutante muerto) y revisor-calidad (aprobado con
   observaciones; aplicadas 3 de 20).»
2. **Decisiones vigentes:** agrega al final de las de M3:
   «M3 [DECIDIDO, Juan José, 28-nov; `juanjose.md` §3.3b, D20–D25]: se exporta la red de la semilla 0; perfil nuevo = 5 preferencias
   one-hot en el orden del entrenamiento con la MLP de usuario sin id; `destinos.json` con v_i, b_i, `atributos {tipo, lugar}` y
   t-SNE (perplexity 30, PCA, `random_state` 2026); usuarios «Usuario <id>» con historial train ∪ validación (`origen` y `nombre`
   como campos extra) y top-10 de la red sin el historial; `k_defecto` 5, `k_max` 10, desempate por id como texto (el de
   `recomendar.ts`); 14 casos de paridad sin caso «ninguna» (el contrato exige ≥ 1 opción).»
3. **Avisos para el equipo:** agrega «M3/JJ-7 (Daniel, DA-8): los 4 JSON de `app/public/model/m3/` ya son reales; solo hay 3
   combinaciones de preferencias en los datos (las otras son extrapolación, lo dice el `aviso`); los nombres repetidos se muestran
   con `nombresParaMostrar`; `historial[].origen` y `historial[].nombre` son extras que el contrato ignora. Regenerar con
   `run.py export` (≈ 12 s); `python -m src.m3_recomendacion.exportar --app <carpeta>` escribe en otra carpeta.»
4. **Pendientes**, en el bloque de Juan José: reemplaza «PR de JJ-4 + JJ-5 (ver Avisos; …)» por «PR de JJ-4 + JJ-5 (#7, abierto) y
   PR de JJ-7 (incluir `src/m3_recomendacion/exportar.py`, `tests/test_export_m3.py`, `app/public/model/m3/*.json`,
   `results/data/m3/embeddings_2d.json`, README y `alucinaciones/evidencias/JJ-7/`)» conservando el resto de esa viñeta; y agrega
   una subviñeta: «JJ-7, no bloqueante: hallazgos 2–5 y 9–20 del revisor-calidad (partir `exportar()`, duplicación con
   `generar_juguetes_app.py`, miembros privados de `RedDosTorres`, mensaje si falta `red.pt`, etc.); revisar el texto de
   `aviso`/`modelo` de los JSON; texto «141 usuarios» escrito a mano en `usuarios.json["modelo"]` (auditor-fugas O1).»
5. **Cacería**, en «Candidatos de M3»: agrega «JJ-7 (2): `__main__` de `exportar.py` descartaba las opciones y escribía en lo
   versionado (Código, menor; implementador); salto de prueba atribuido a datos crudos faltantes (Código, menor; revisor-spec).»
6. **Bitácora**, línea nueva arriba: «2026-11-28 · Juan José · JJ-7 ✅: exportación de M3 a la app (4 JSON reales, semilla 0,
   paridad 1e-9, 29 top-5 distintos en 31 selecciones, t-SNE en `embeddings_2d.json`); D20–D25; 2 candidatos a la cacería.»
