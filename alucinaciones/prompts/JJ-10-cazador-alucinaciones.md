# JJ-10 — prompt literal al cazador-alucinaciones (Opus), R3, 29-nov-2026

```text
Eres el cazador-alucinaciones (R3) de la tarea JJ-10 (M3, Trabajo 3). Repositorio C:\Repositorios\Trabajo3_Redes_Neuronales, rama
dev/juanjose. No uses internet (todas las fuentes de esta revisión son locales). No edites el blog ni los aportes: reporta. Usa
.venv\Scripts\python para scripts de solo lectura; no entrenes nada.
Contrasta, una por una, cada cifra y cada afirmación factual NUEVA de JJ-10 contra results/data/m3/ (summary.json,
metricas_por_k.json, metricas_por_grupo.json, hpo_ensayos.json, arquitectura/red.json, curvas/red.json, embeddings_2d.json,
particion/resumen.json, eda/*.json, negocio/*.json, semillas/*.json), data/processed/m3/ y alucinaciones/evidencias/:
1. blog/secciones/07-m3-recomendacion.md, subsección «Discusión y aprendizajes de M3» completa (incluidas las tablas m3-sintesis y
   la nueva de mejor/peor, y la «Lista de aprendizajes») y las tablas modificadas m3-resultados-grupo y m3-veredictos-modelado.
   Recalcula los cocientes y diferencias (p. ej. 52 192 / 7 432, 100,08 / 29,06, 0,55 errores estándar, 85,0 %, 0,0031 × 606).
   Comprueba que las afirmaciones conceptuales sean correctas (p. ej. que dos destinos fríos del mismo lugar tengan el mismo v_i y
   b_i; que «la desviación entre semillas no es el error de la prueba»; que la factorización «no se liga a atributos»; que la
   condición λ ≥ (1 + α)σ_max sea la de la solución nula) y que nada afirme más de lo que muestran los datos.
2. docs/aportes/etica_m3.md: cada cifra y cada cita literal de la fuente (contra ficha.json, diccionario.json,
   docs/investigacion/JJ-1_fuentes_m3.md y alucinaciones/evidencias/JJ-1b/), y la afirmación sobre lo que exige la licencia MIT
   (contra alucinaciones/evidencias/JJ-1b/licencias_fragmentos.md).
3. docs/aportes/hallazgos_m3.md y las adiciones de JJ-10 a alucinaciones/registro.md (las viñetas de respaldo y los marcadores
   «[SIN RESPALDO…]»; `git diff alucinaciones/registro.md`): que cada archivo y línea citados existan y digan lo que se afirma,
   que el conteo (20 candidatos de M3) y las categorías sean correctos y que no se haya agregado ningún contenido sin respaldo.
Para cada error encontrado: dónde (archivo:línea), qué dice, qué dicen los datos, evidencia (cálculo o archivo) y corrección. Si
un error lo introdujo un agente de JJ-10, márcalo como candidato a la cacería con su prompt (alucinaciones/prompts/JJ-10-*.md) y
regístralo en alucinaciones/registro.md como «H-?? (JJ-10)» con los 6 campos, guardando la evidencia en
alucinaciones/evidencias/JJ-10/. Si todo cuadra, agrega en registro.md, «Verificaciones que salieron correctas», una entrada
«JJ-10 … cazador-alucinaciones (Opus), 2026-11-29» con lo verificado. Veredicto: APROBADO / NO APROBADO con la lista de
correcciones.
```

Anexo enviado en el mismo mensaje (29-nov): «Además, después de R2 la sesión principal corrigió a mano 5 frases de la discusión
(«0,55 errores estándar de la diferencia (0,0052)» en la respuesta corta, en «Métricas y variabilidad» y en el aprendizaje de la
desviación entre semillas; «igual que con la popularidad» en la concentración y en la lectura de conjunto). Verifícalas también.»
