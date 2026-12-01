# JO-11 — documentador — prompt literal

Cierre documental de JO-11 (blog y fundamentación de M2) en la rama `dev/jose`, repo en el directorio actual. Tareas mecánicas;
no decides nada ni redactas contenido técnico nuevo. No hagas commits.

1. `docs/spec/PLAN.md`: JO-11 pasa a «✅ JO-11 blog (1-dic)» en la fila del Dom 29 (sigue el formato de JO-10).
2. `docs/spec/partes/jose.md` §4: estado de JO-11 → `✅ 1-dic`. En §3.6, al final del bloque [DECIDIDO] de JO-11, agrega una línea:
   «Resultado: blog 06 completado (caso de uso, modelos, 30 semillas, evaluación, Grad-CAM, cierre de H-M2-1…7, 3 preguntas de
   negocio, fundamentación, limitaciones) y anexo D (`blog/secciones/anexos/D-m2.md`); 10 referencias verificadas y 3 de medidas
   preventivas en `blog/references.bib` (`docs/investigacion/JO-11_fuentes_preventivas.md`); H-M2-1 y H-M2-3 refutadas, las otras
   cinco no concluyentes; `results/data/m2/eda/hipotesis.json` sigue con `pendiente` (sincronizarlo es código, pendiente).
   Revisado por verificador-matematico (CON ERRORES, 4 menores → corregidos). Lecturas de galería y Grad-CAM confirmadas a la vista
   por la sesión principal (7 de 10 errores son cabinas de bus).»
3. `alucinaciones/registro.md`: agrega al final 4 candidatos con el mismo formato que `### H-?? (JO-10)` (lee esa entrada y cópiala
   como plantilla), con evidencia = informe del verificador (resumido abajo) y archivo de origen
   `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv` o el indicado; prompt literal de origen:
   `alucinaciones/prompts/JO-11-redactor-tecnico.md`; detectado por `verificador-matematico` (Opus); corregido en `dev/jose`:
   - H-?? (JO-11) — «14 de las 17 no detectadas que el modelo toma por giro son de other_activities y 3 de texting_phone»: ese
     desglose es de TODAS las no detectadas; el modelo predice turning en 7 y safe_driving en 10. Matemáticas/Conceptos, menor; redactor.
   - H-?? (JO-11) — «74 falsas alarmas alertan solo porque el umbral es bajo»: 7 tienen P(con alerta) ≥ 0,5; solo 67 dependen
     del umbral. Matemáticas, menor; redactor.
   - H-?? (JO-11) — «la validación queda más cerca de prueba pero todavía por encima solo en el ajuste fino»: queda por encima en
     las dos redes (0,441 vs 0,382; 0,8155 vs 0,735), y faltaba la causa (la validación eligió la época). Matemáticas, menor; redactor.
   - H-?? (JO-11) — «la parada temprana actuó en las épocas 1 a 3 en 6 de 30»: `epoca_parada` es la época elegida; la parada actúa
     5 épocas después (paciencia 5). Conceptos, menor; origen probable en el orquestador (MEMORIA y el prompt ya decían «paradas en
     épocas 1–3»).
   Además, en la sección de cobertura o resumen si lleva conteos por módulo, actualízalos siguiendo el formato existente.
4. `docs/MEMORIA.md` (≤ 150 líneas; condensa si te pasas): en «Estado», una línea M2 JO-11 (`dev/jose`, en PR): blog 06 + anexo D,
   referencias, H-M2-1/3 refutadas; en «Decisiones vigentes», «M2 JO-11 [DECIDIDO, José, 1-dic; `jose.md` §3.6, D1–D9]» con D1
   (redistribución de imágenes: la decide Daniel), D6–D8 (supuesto de cámara, escenarios de prevalencia hipotéticos, aviso en cabina
   sin sanción) y D9 (medidas solo con fuente); en «Pendientes» de José: quitar JO-11 y lo resuelto (5 `revisar` del blog 06, ética C-6
   pasa a Daniel, cita de Grad-CAM), agregar «sincronizar veredictos de `hipotesis.json` con el blog» y JO-7/8/9/10/11 en un PR; en
   la cacería de M2: 4 candidatos de JO-11 (total M2: 17); en «Avisos»: «M2 (José → Daniel): decidir la redistribución de las
   7 276 imágenes (Zenodo vs CC BY 4.0; JO-11 D1)»; y arriba en la bitácora:
   «2026-12-01 · José · JO-11 ✅: blog 06 de M2 completo (modelos, 30 semillas, Grad-CAM, negocio, fundamentación) y anexo D;
   13 referencias verificadas; D1–D9; 4 candidatos.»
   Corrige además en MEMORIA la frase «6 de 30 paradas en épocas 1–3» por «mejor época en 1–3 en 6 de 30 corridas».

Reporta los archivos tocados y el número de líneas final de MEMORIA.
