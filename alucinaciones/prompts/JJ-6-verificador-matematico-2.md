# JJ-6 — 2.º prompt literal del orquestador (Opus 5.5) al verificador-matematico (Opus), 2026-11-29

Segunda pasada de tu verificación de JJ-6. Mismas reglas que la primera (`alucinaciones/prompts/JJ-6-verificador-matematico.md`):
no edites archivos del proyecto, no corras `pytest` ni `run.py` (el analista está corriendo procesos con torch: nada de torch tuyo),
recalcula con scripts propios en tu carpeta temporal.

Tras tu primer dictamen se aplicaron: (a) en `src/m3_recomendacion/negocio.py` y sus JSON: `semilla_app` y
`fraccion_semillas_algun_lugar_sobre_la_holgura` en `concentracion.json`; `esperado_condicional_independencia` y
`acierto_por_lugar_k3_esperado_total_independencia`; `estimacion_validacion.intervalo_predictivo` (beta-binomial de Jeffreys,
100 000 simulaciones) en `campana.json`; en `hipotesis_modelado.json`, semillas en que la red supera a la popularidad, error
estándar de la diferencia y sensibilidad al efecto mínimo. Ojo: el analista obtuvo para las conversiones incrementales un predictivo
[−20; +32] (sd 13,2, suma de las varianzas beta-binomiales de los dos grupos, independientes) frente a tu ≈ [−14; +27]: dictamina
cuál corresponde a lo declarado y por qué (¿grupos independientes o anidados?). (b) En el blog
(`blog/secciones/07-m3-recomendacion.md`, subsección «### Evaluación y preguntas de negocio», líneas ≈ 1300–1610, y frases del
descriptivo ≈ l. 273, 288-290, 468-470, 967, 989, 1297): tus E1–E5 y observaciones, y los tiempos de `summary.json`.

Verifica: que E1–E5 quedaron bien corregidos; que las cifras nuevas del blog coinciden con los JSON y con tus recálculos (incluidas
la fila «Algún lugar» de `m3-holguras`, `semilla_app`, el predictivo, 24 de 30 y 0,00019, «≈ 603 usuarios, error ≈ 0,004, solo se
detectaría ≈ 2× el azar (≈ 0,018)»); que ninguna conclusión nueva diga más que los números; y dictamina los comentarios
`<!-- revisar -->` nuevos o modificados del redactor. Entrega: APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO con la lista de lo
que quede mal (archivo y línea).
