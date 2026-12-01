# JO-11 — verificador-matematico (Opus) — prompt literal

Verificación independiente de JO-11 (blog de M2) en el repo del directorio actual, rama `dev/jose`. No edites el blog: reporta.

Revisa `blog/secciones/06-m2-conduccion.md` (desde «Caso de uso» hasta el final) y `blog/secciones/anexos/D-m2.md`:
1. **Fundamentación**: convolución, pooling, batch norm (entrenamiento frente a inferencia), softmax, derivación de la entropía
   cruzada desde la verosimilitud multinomial y su gradiente respecto a los logits, ajuste fino, transformaciones de aumento,
   exactitud/precisión/sensibilidad/F1 macro, CAM y Grad-CAM (pesos α como promedio espacial del gradiente del logit de la clase
   respecto a los mapas, ReLU final; equivalencia CAM ≡ Grad-CAM con cabeza GAP + lineal, salvo constante). Busca errores de índices,
   signos, normalizaciones, dimensiones y afirmaciones conceptuales falsas.
2. **Cifras**: contrasta cada cifra del texto y de las tablas con su archivo de origen en `results/data/m2/` (summary.json, semillas/,
   hpo_ensayos*.json, interpretabilidad/, alertas/resumen.json, exportar/resumen.json, eda/hipotesis.json). Recalcula las marcadas
   como «cálculo nuestro» (paradas en épocas 1–3, semillas que superan a la logística, 76,2 % de alertas en safe_driving, FA y ND
   por clase, escenarios de prevalencia 5/10/20 % con valor predictivo y alertas por 1.000, errores mutuos entre pares de clases).
3. **Veredictos de las hipótesis H-M2-1…7**: ¿siguen el criterio de «evidencia esperada» de `results/data/m2/eda/hipotesis.json`?
4. **Coherencia** con `docs/spec/partes/jose.md` §3.3–§3.6 (decisiones) y con el Anexo de `docs/spec/SPEC.md`, Módulo 2.

Entrega: veredicto CORRECTO / CON ERRORES, y una lista de hallazgos con archivo:línea, lo que dice, lo correcto y la evidencia
(cálculo o archivo). Separa errores de menores. Marca cuáles serían candidatos a la cacería (afirmación falsa generada por IA).
