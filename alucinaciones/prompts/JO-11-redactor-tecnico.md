# JO-11 — redactor-tecnico (Sonnet) — prompt literal

Tarea JO-11 del Trabajo 3 (rama `dev/jose`, repo en el directorio actual): completar el capítulo de M2 del blog,
`blog/secciones/06-m2-conduccion.md`, con modelos, resultados, interpretabilidad, preguntas de negocio, fundamentación matemática
de M2 y discusión. Idioma del blog: español neutro y profesional. Aceptación: las figuras mínimas de M2 y las comunes por red
final, numeradas, con título y fuente, y TODAS citadas en el texto; ninguna figura huérfana.

## Lee antes de escribir (y nada de otras partes)
1. `docs/spec/SPEC.md`: Anexo, «Módulo 2» completo (Datos, Tareas, Preguntas de negocio, Fundamentación matemática, Figuras
   mínimas) y «Entregables §1 Reporte técnico» (incluidas las figuras mínimas comunes por red final). Núcleo §5.5, §5.6, §5.12 y §6.
2. `docs/spec/partes/jose.md` completo, en especial §3.3 (JO-4/5/6), §3.4 (JO-7/8/9), §3.5 (JO-10) y §3.6 (decisiones de JO-11,
   D1–D9, que mandan).
3. El propio `blog/secciones/06-m2-conduccion.md` (ya tiene descriptivo y partición: NO reescribir esas partes salvo lo que
   piden D1–D5) y `blog/secciones/07-m3-recomendacion.md` como modelo de estructura, convenciones de tablas (`::: tabla`),
   referencias cruzadas (`[[fig:…]]`, `[[tab:…]]`) y citas (`[@clave]`). Mira cómo se insertan las figuras en 06/07 y repítelo.
4. Resultados (la única fuente de cifras): `results/data/m2/summary.json`, `results/data/m2/hpo_ensayos.json`
   (+ `hpo_ensayos_cnn_propia_ronda1.json`), `results/data/m2/semillas/`, `results/data/m2/arquitectura/`, `results/data/m2/curvas/`,
   `results/data/m2/interpretabilidad/` (`metricas_prueba.json`, `galeria.csv`, `resumen.json`), `results/data/m2/alertas/`
   (`resumen.json`, curvas), `results/data/m2/exportar/resumen.json`, `results/data/m2/eda/hipotesis.json`,
   `results/data/m2/particion/resumen.json`; configs en `configs/m2/`.
5. Borradores: `docs/investigacion/JO-8_negocio.md`, `docs/investigacion/JO-7_errores_observados.md` (explicar los 10 errores de
   la galería), `docs/investigacion/JO-1_fuentes_m2.md` (cómo se construyó el conjunto y aumento previo según el artículo).
6. Figuras disponibles en `blog/docs/figures/m2/` (17 PNG). Usa las que ya existen; no generes figuras nuevas ni toques código.

## Qué escribir (después de «Partición», en este orden)
1. **Caso de uso** (Anexo, tarea 1): quién recibe la alerta, cuándo, qué acción (D8: aviso en cabina y registro para el despachador,
   nunca sanción automática), restricciones del vehículo (cámara, cómputo, latencia: usa solo lo medido en el repo, p. ej. el
   tamaño del ONNX; lo que no esté medido se dice que no se midió).
2. **Modelos**: logística sobre ResNet-18 congelada (JO-4), CNN propia y ajuste fino (JO-5), búsqueda justificada (Optuna TPE,
   espacios, presupuesto 30 = 15 + 15 de la CNN y 10 del ajuste fino, ampliación D10), aumento de datos usado, regularización,
   optimizador. Figuras de arquitectura, curvas (parada temprana) y búsqueda.
3. **Resultados con 30 semillas** (JO-6): F1 macro ± desviación, cajas de las 30 semillas, logística determinista (una corrida).
   Declara que la validación de la búsqueda queda por encima de la prueba (0,554/0,826 frente a 0,382/0,735) y que la CNN propia
   queda por debajo de la logística y es inestable (paradas en épocas 1–3: verifica la cifra en `semillas/`).
4. **Evaluación del mejor modelo** (JO-7): exactitud, F1 macro, precisión y sensibilidad por clase, matriz de confusión, 10 aciertos
   y 10 errores con explicación. Advertencia de la fuga residual por conductor (H-M2-6).
5. **Interpretabilidad**: Grad-CAM citado [@selvaraju2020], CAM ≡ Grad-CAM con la cabeza GAP + lineal (diferencia medida), qué
   mira el modelo en aciertos y errores (describe lo que se ve, sin métrica de «mira al conductor», JO-7 D7).
6. **Cierre de las hipótesis H-M2-1…H-M2-7** (D3): veredicto con los criterios de `hipotesis.json`; las que no se pueden cerrar con lo
   medido quedan «no concluyente» y se dice por qué.
7. **Preguntas de negocio**: (1) política de alertas: agrupación (turning sin alerta, D8 de JO-8), umbral 0,20 con c = 5, FA y ND por
   1.000 imágenes con varios umbrales, figura `alertas_umbral.png`; (2) generalización con D6 y D7 (escenarios 5 %, 10 %, 20 %
   ROTULADOS como hipotéticos; calcula valor predictivo y alertas por 1.000 a partir de la sensibilidad y especificidad medidas,
   mostrando la fórmula); (3) medidas preventivas basadas en los errores y clases medidos. Para medidas NO basadas en el modelo
   (D9) deja exactamente esta marca y nada más: `<!-- pendiente: JO-11 D9, medidas no basadas en el modelo (investigador-fuentes) -->`.
8. **Fundamentación matemática de M2** (Anexo): convolución, pooling, batch norm; softmax y entropía cruzada derivada de la
   verosimilitud multinomial; ajuste fino y transformaciones de aumento usadas; métricas (exactitud, precisión, sensibilidad, F1
   macro) y Grad-CAM/CAM. Notación coherente; la entropía cruzada de PyTorch incluye log-softmax (no aplicar softmax dos veces).
9. **Limitaciones y discusión de M2**: fuga por conductor, preprocesado distinto de la app (D2), cámara/país, ruido de etiqueta, sin
   métrica de foco del Grad-CAM, ética remitida a la sección 10 con D1 (la decisión de redistribución es de Daniel).

Además, en lo ya escrito: aplica D1 (línea ~72: el responsable es Daniel), D2 (~143), D3 (~365), D4 (~401: reemplazar el
[PROPUESTO] por lo decidido en JO-5) y D5 (~548), y QUITA esas 5 marcas `<!-- revisar: José … -->` una vez aplicadas.
En `blog/secciones/10-etica.md` solo cambia la marca de la l.46 para que diga que la decisión es de Daniel (D1); no toques el resto.

## Citas
Usa estas claves exactas; otro agente las agrega verificadas a `blog/references.bib` en paralelo (tú NO edites el .bib):
`afridi2024` (conjunto en Mendeley), `afridi2025` (artículo en Data in Brief), `selvaraju2020` (Grad-CAM, IJCV),
`zhou2016` (CAM), `he2016` (ResNet), `ioffe2015` (batch norm), `loshchilov2019` (AdamW), `akiba2019` (Optuna),
`bergstra2011` (TPE), `deng2009` (ImageNet). No cites nada fuera de esta lista: si hace falta otra fuente, `TODO(cita)`.

## Reglas
- Prohibido inventar cifras, nombres o referencias: toda cifra sale de un archivo de `results/` y el texto dice de cuál
  (campo «Fuente:» de tablas y figuras). Si un dato no está, `TODO(dato-faltante)`.
- Mensajes principales en el cuerpo y el detalle largo (tablas de hiperparámetros completas, derivaciones largas) en un anexo nuevo
  `blog/secciones/anexos/D-m2.md` si hace falta (recomendación del profesor); cítalo desde el cuerpo.
- No toques código, configs, resultados ni otras secciones del blog (salvo la marca de 10-etica.md). No hagas commits.
- Si cambias la estructura de anexos, revisa cómo se incluyen los existentes (A, B, C) y sigue el mismo mecanismo.
- Al terminar, compila el blog si hay un comando documentado (busca en `blog/` o README; `mkdocs build` en modo estricto si existe)
  y reporta el resultado.

## Entrega
Resumen corto: secciones escritas, figuras y tablas usadas (con su número), lista de cada cifra con su archivo de origen, marcas
`TODO` que quedaron y afirmaciones de las que dudes (candidatas a la cacería).
