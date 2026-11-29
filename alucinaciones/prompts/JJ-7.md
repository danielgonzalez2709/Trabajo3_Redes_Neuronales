# JJ-7 — prompt literal de Juan José a la sesión principal (Opus 5.5), 2026-11-28

Tarea JJ-7 (exportación del recomendador de M3 a la app + paridad). Te dirige Juan José; rama dev/juanjose (JJ-1 a JJ-5 hechas; el PR #7 con JJ-4 y JJ-5 está abierto). Daniel necesita estos archivos hoy (sáb 28 en la noche) para la página de recomendación (DA-8).

ANTES DE NADA
1. Guarda este prompt LITERAL en alucinaciones/prompts/JJ-7.md antes de despachar subagentes, y cada prompt a un subagente en alucinaciones/prompts/JJ-7-<agente>.md.
2. Lee: docs/spec/SPEC.md (§0, §4.1 —run.py export no recibe --config—, §5.8 contrato M3 de la app, §5.9 y el Anexo "Aplicación web", viñeta de Recomendación), docs/spec/partes/juanjose.md (§3.0 y D1–D19), docs/MEMORIA.md, app/lib/contratos.ts (validadores de M3 y validarCasosM3), app/lib/recomendar.ts, app/tests/ (recomendar.test.ts, servido.test.ts, contratos.test.ts), app/tests/fixtures/juguete/m3/ (ejemplo completo del formato), scripts/generar_juguetes_app.py, src/m3_recomendacion/red.py (capas_torre_usuario, vector_usuario_sin_id), models/m3/red.pt y red.json, results/data/m3/semillas/red_seed*.json y src/comun/cli.py (_export).
3. Reglas: NO commits, NI push, NI PR (los hace Juan José en GitHub Desktop). Siempre .venv\Scripts\python. Prueba primero, luego código. Sin internet en el código de src/. NO reentrenes nada: se exporta el modelo guardado. No toques archivos de otros (app/lib/, app/tests/ de Daniel, src/comun/, run.py, SPEC.md); si el contrato no alcanza, DETENTE y dímelo para pedirle el cambio a Daniel por PR.

QUÉ PIDE EL ENUNCIADO (Aplicación web, Recomendación)
«Elegir un usuario existente o crear un perfil nuevo y ver sus K destinos recomendados junto con su historial. Debe tener un listado de preferencias para elegir y que esto lleve a las recomendaciones de destinos de viaje.» La app usa los modelos guardados, sin reentrenar.

DECISIONES (regístralas en juanjose.md como [DECIDIDO, Juan José, 28-nov]; si alguna choca con el contrato, con D1–D19 o con algo medido, dímelo ANTES de implementarla)
- D20. Modelo exportado: el de models/m3/red.pt; di qué semilla es. Si es una de las 4 semillas casi degeneradas de JJ-5 (8, 10, 13, 16: el mismo primer destino para todos), dímelo antes de seguir.
- D21. Preferencias del perfil nuevo: un grupo «Tipos de destino que te interesan» con las 5 opciones reales de Preferences (Beaches, Historical, Nature, Adventure, City), con etiquetas en español y codificación one-hot en el MISMO orden que en el entrenamiento (sin demografía: D19 la dejó fuera). La torre de usuario del perfil nuevo es la de la red con el embedding de id en cero (dropout de id, D15), exportada como capas {W salida × entrada, b, activacion: relu | ninguna}; si el embedding de id entra concatenado, la primera capa se exporta solo con las columnas de las preferencias y se comprueba numéricamente que da el mismo vector que vector_usuario_sin_id. Advierte en el resumen: en los datos solo existen 3 combinaciones de preferencias, así que cualquier otra combinación que el usuario marque en la app es una extrapolación de la red.
- D22. destinos.json: los 1 000 destinos con id como texto, nombre (la app ya muestra «Nombre (#id)» si se repite), embedding de la torre de destinos, sesgo y embedding_2d calculado con t-SNE de scikit-learn (semilla fija, parámetros declarados) sobre los embeddings; guarda también esas coordenadas en results/data/m3/embeddings_2d.json para que la figura de JJ-6 use exactamente las mismas. atributos opcionales: tipo y lugar.
- D23. usuarios.json: los 999 usuarios, identificados como «Usuario <id>» (sin nombre ni correo: D6), con historial conocido (train ∪ validación, con nombre del destino y origen) y top_k = 10 precomputado con la red, excluyendo vistos; los 141 sin interacciones salen con historial vacío y su top_k desde la torre sin id (sus preferencias).
- D24. perfil_nuevo.json: k_defecto = 5 y k_max = 10 (caso de uso de JJ-2), puntaje = producto punto + sesgo, excluir_vistos = true. Regla de desempate idéntica a la de app/lib/recomendar.ts; verifícala leyendo el código, no la supongas.
- D25. casos_paridad.json: al menos 12 casos que cubran las 3 combinaciones reales, una sola preferencia, todas, ninguna (si el contrato la permite), casos con vistos y K = 1, 5 y 10; cada uno con vector_usuario y top_k calculados en Python con la red.

QUÉ CONSTRUIR (implementador, Sonnet; prueba primero)
X1. tests/test_export_m3.py: los 4 JSON pasan los validadores (si no se pueden llamar desde Python, replica las reglas de contratos.ts y deja el chequeo real a npm test); la torre exportada reproduce vector_usuario_sin_id con tolerancia ≤ 1e-6 para cada selección de los casos; el top_k de casos_paridad.json coincide con el que calcula la red de Python; ningún top_k incluye vistos; sin nombres ni correos en ningún JSON; determinismo (dos exportaciones → mismos bytes).
X2. src/m3_recomendacion/exportar.py con main(None) (lo llama run.py export) que lee models/m3/ y data/processed/m3/ y escribe app/public/model/m3/{perfil_nuevo,destinos,usuarios,casos_paridad}.json, más results/data/m3/embeddings_2d.json. Comprueba que el tamaño total de los 4 JSON sea razonable para una página web (redondea floats a 6 decimales si hace falta y dilo).
X3. Corre la parte de la app: si hay Node instalado, npm --prefix app ci y npm --prefix app test (deben pasar servido.test.ts, contratos y paridad con los archivos reales); si no hay Node, dilo y que la CI lo verifique.
X4. src/m3_recomendacion/README.md: sección de exportación.

REVISIÓN (si falla, vuelve al autor; si al final corriges algo tú, vuelve a pasar el revisor correspondiente)
R1. revisor-spec (Sonnet) — verificador de JJ-7: §5.8 campo por campo contra los JSON reales, la viñeta de Recomendación del enunciado, D20–D25 y que no se reentrena nada.
R2. auditor-fugas (Opus): que los top_k de usuarios.json excluyan train ∪ validación, y que nada de prueba se use para construir lo exportado (más allá de evaluar).
R3. revisor-calidad (Haiku): código y pruebas.

CIERRE
- Corre y pega la salida real de: .venv\Scripts\python run.py export (dos veces, mismos bytes); npm --prefix app test (si hay Node); .venv\Scripts\python -m pytest -q -m "not lento" (todo en verde).
- Marca JJ-7 ✅ en docs/spec/PLAN.md y en juanjose.md; que el documentador actualice docs/MEMORIA.md sin borrar nada de otros.
- Muéstrame: archivos creados/modificados con su tamaño, semilla exportada, cuántos top-5 distintos produce el perfil nuevo para las 31 selecciones posibles de preferencias (si casi todas dan lo mismo, dilo: es coherente con datos sin patrón), resultado de paridad, veredictos de R1–R3, candidatos a la cacería (sin numerar, H-?? (JJ-7)) y lo que deba decidir Juan José (incluido un mensaje corto para Daniel con lo que necesita saber para DA-8). Luego DETENTE.
