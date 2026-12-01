# JO-7 — Observación humana de los 10 errores de la galería (José, 30-nov-2026)

Fuente de las imágenes: `results/data/m2/interpretabilidad/galeria.csv` (tipo `error`) y
`blog/docs/figures/m2/{galeria_errores,gradcam_errores}.png`. Modelo: ajuste fino, semilla 0.

## Observaciones de José (literal, revisión visual)
- m2_04429 (verdadera `texting_phone`, predicha `other_activities`, 0,45): el teléfono puede no ser tan claro o distinguible.
  En las otras imágenes de teléfono sí lo es.
- Las demás imágenes son relativamente claras y fáciles de interpretar a ojo humano.
- Ninguna de las dos imágenes de `safe_driving` predichas como `turning` (m2_01238, m2_01226) parece estar girando.
- En el ajuste fino, el mapa Grad-CAM parece apuntar a las zonas correctas (conductor, manos, teléfono).

## Lectura para el blog (a confirmar por José en JO-11)
- 9 de 10 errores no se explican por ambigüedad visual de la imagen ni por la región que mira el modelo: el modelo atiende
  al conductor, pero no distingue la acción. Respuesta a la tarea 7 del Anexo: mira al conductor, no al fondo.
- Hipótesis (no verificadas): resolución gruesa del mapa (7×7) que no permite saber si se apoya en la mano o en el teléfono,
  y la clase `other_activities` como clase heterogénea que absorbe casos (6 de 10 errores terminan en ella).

## Comparación con la CNN propia (observación de José, 30-nov-2026)
- La CNN desde cero a veces centra su foco en elementos del entorno que no tienen que ver con el conductor. Contraste para
  el blog: el ajuste fino mira al conductor; la CNN propia, no siempre (coherente con su F1 macro 0,361 frente a 0,727).
