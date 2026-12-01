# JO-8 — Política de alertas, generalización y medidas preventivas (borrador de apoyo para el blog de M2)

Borrador para José y para el redactor de JO-11. Todas las cifras salen de `results/data/m2/alertas/` (comando:
`.venv/bin/python run.py m2 --config configs/m2/alertas.yaml`, CPU, ≈ 28 s) y de `results/data/m2/interpretabilidad/` y
`results/data/m2/particion/`. No hay cifras, normas ni estudios externos: donde haría falta uno, `TODO(cita)`.
Modelo: ajuste fino de ResNet-18, semilla 0 (modelo final de JO-6), sin reentrenar. Unidad: imagen (el conjunto no trae
secuencias). Figura: `blog/docs/figures/m2/alertas_umbral.png`.

## 1. Política de alertas (pregunta de negocio 1)

**Agrupación (D8).** «Sin alerta» = `safe_driving`, `turning`; «con alerta» = `texting_phone`, `talking_phone`,
`other_activities`. Justificación: la fuente define `turning` como «the driver is turning the car, requiring full attention»
(`results/data/m2/eda/procesado.json`), una maniobra legítima; alertarla produciría fatiga de alertas. Costo declarado: una
distracción que el modelo toma por giro no dispara la alerta.

**Regla (D9).** P(con alerta) = suma de las probabilidades de las tres clases «con alerta»; hay alerta si P ≥ umbral.

**Criterio (D11).** Costo = FA + c·ND por 1.000 imágenes (FA = falsa alarma, ND = distracción no detectada), c = 5 principal
(fijado antes de ver resultados) y c ∈ {1, 2, 10} como sensibilidad. El umbral se elige con la curva de **validación**
(rejilla 0,01 … 0,99, empate → umbral mayor); la prueba se evaluó una vez con ese umbral.

### (a) Tabla por 1.000 imágenes de prueba (n = 1 090; 58,4 % son «con alerta»)

| Umbral | VP | FP | VN | FN | FA /1000 | ND /1000 | Sensibilidad | Especificidad | Costo c = 5 |
|---|---|---|---|---|---|---|---|---|---|
| 0,10 | 633 | 249 | 204 | 4 | 228,4 | 3,7 | 0,994 | 0,450 | 246,8 |
| 0,20 **(elegido, c = 5)** | 620 | 224 | 229 | 17 | 205,5 | 15,6 | 0,973 | 0,506 | 283,5 |
| 0,30 | 613 | 200 | 253 | 24 | 183,5 | 22,0 | 0,962 | 0,558 | 293,6 |
| 0,40 | 611 | 176 | 277 | 26 | 161,5 | 23,9 | 0,959 | 0,611 | 280,7 |
| 0,50 | 603 | 155 | 298 | 34 | 142,2 | 31,2 | 0,947 | 0,658 | 298,2 |
| 0,60 | 591 | 135 | 318 | 46 | 123,9 | 42,2 | 0,928 | 0,702 | 334,9 |
| 0,70 | 583 | 118 | 335 | 54 | 108,3 | 49,5 | 0,915 | 0,740 | 356,0 |
| 0,80 | 565 | 92 | 361 | 72 | 84,4 | 66,1 | 0,887 | 0,797 | 414,7 |
| 0,90 | 538 | 58 | 395 | 99 | 53,2 | 90,8 | 0,845 | 0,872 | 507,3 |

VP = alerta con distracción real; FP = falsa alarma; VN = sin alerta y sin distracción; FN = distracción no detectada.
La curva completa (99 umbrales) está en `curva_prueba.csv`; la de validación, en `curva_validacion.csv`.

### Umbral elegido por cada c (validación → prueba)

| c | Umbral | FA val. | ND val. | FA prueba | ND prueba | Alertas emitidas, val. | Alertas emitidas, prueba |
|---|---|---|---|---|---|---|---|
| 1 | 0,84 | 53,2 | 48,6 | 72,5 | 77,1 | 0,589 | 0,580 |
| 2 | 0,65 | 70,6 | 38,5 | 118,3 | 46,8 | 0,617 | 0,656 |
| **5** | **0,20** | **164,1** | **10,1** | **205,5** | **15,6** | 0,739 | 0,774 |
| 10 | 0,05 | 219,1 | 2,7 | 248,6 | 0,0 | 0,801 | 0,833 |

(FA y ND por 1.000 imágenes.) Justificación del umbral con c = 5: en validación el costo FA + 5·ND es mínimo en 0,20
(214,5; el siguiente, 0,19 y 0,21, 217,2). En prueba ese umbral da FA 205,5 y ND 15,6 (costo 283,5). Las tasas de «con alerta»
reales son 0,585 (validación) y 0,584 (prueba).

Lectura honesta del resultado: con c = 5 el sistema emite alerta en el 77,4 % de las imágenes de prueba, aunque solo el
58,4 % son distracciones; el 26,5 % de las alertas es falsa (224 de 844). La especificidad es 0,506: la mitad de las
imágenes sin distracción dispara alerta. Con c = 1 el sistema alerta menos (FA 72,5) pero deja pasar 77,1 de cada 1.000.
Elegir c es una decisión de la empresa; `TODO(cita)` si se quiere respaldar el 5 con un estudio de costos (no hay ninguno en el repo).

Diagnóstico posterior, **no usado para elegir** (solo se mira después): con la curva de prueba el costo mínimo con c = 5 estaría
en 0,11 (244,0), no en 0,20 (283,5). La curva de costo en validación y en prueba es poco profunda entre 0,05 y 0,25
(214 a 232 en validación), así que el umbral elegido depende del ruido de la muestra; sirve más como zona (0,1–0,25) que como valor exacto.

### (b) Qué errores de clase se vuelven ND y FA con la agrupación (matriz de confusión de prueba, regla argmax)

Matriz (filas = verdad, columnas = predicción; `results/data/m2/interpretabilidad/metricas_prueba.json`):

| Verdadera \ predicha | other_activities | safe_driving | talking_phone | texting_phone | turning |
|---|---|---|---|---|---|
| other_activities (177) | 142 | 14 | 2 | 6 | 13 |
| safe_driving (252) | 121 | 105 | 0 | 12 | 14 |
| talking_phone (227) | 17 | 0 | 203 | 5 | 2 |
| texting_phone (233) | 67 | 4 | 1 | 158 | 3 |
| turning (201) | 12 | 7 | 1 | 4 | 177 |

Con la agrupación D8 y la regla «la clase predicha decide» (no el umbral), los 305 errores de clase se reparten así:

| Efecto | Errores de clase (conteo) | Total |
|---|---|---|
| **Falsa alarma** (real sin alerta → predicha con alerta) | safe→other 121, safe→texting 12, safe→talking 0, turning→other 12, turning→texting 4, turning→talking 1 | 150 (137,6 por 1.000) |
| **No detectada** (real con alerta → predicha sin alerta) | other→safe 14, other→turning 13, texting→safe 4, texting→turning 3, talking→safe 0, talking→turning 2 | 36 (33,0 por 1.000) |
| **Sin efecto en la alerta** (error dentro del mismo grupo) | texting→other 67, talking→other 17, safe→turning 14, other→texting 6, turning→safe 7, talking→texting 5, other→talking 2, texting→talking 1 | 119 |

Hechos para el blog:
- El error dominante de la matriz, `safe_driving`→`other_activities` (121), es una falsa alarma. Con el umbral 0,20, de las 224
  falsas alarmas 192 vienen de `safe_driving` (76,2 % de sus imágenes alertan) y 32 de `turning` (15,9 %).
- Las 17 ND con el umbral 0,20 son 14 de `other_activities`, 3 de `texting_phone` y 0 de `talking_phone`; `talking_phone` alerta en
  227 de 227.
- 119 de los 305 errores (39 %) no cambian la alerta: la agrupación «absorbe» la confusión `texting_phone`→`other_activities`
  (67, el segundo error más frecuente), que como clase es un error pero como alerta no.
- La agrupación convierte la mayor debilidad por clase (sensibilidad de `safe_driving` 0,417; precisión de `other_activities` 0,396) en
  falsas alarmas, no en distracciones perdidas.

## 2. Generalización a una flota colombiana (pregunta de negocio 2) — solo hechos medidos y preguntas abiertas

Hechos del repo que condicionan la generalización:
- **Prevalencia.** Las tasas FA y ND «por 1.000 imágenes» dependen de la proporción de distracciones, que aquí es 58,4 % en prueba
  (clases entre 16,3 % y 23,1 % del conjunto, `results/data/m2/eda/`). En una flota real esa proporción es una incógnita
  (`TODO(dato-faltante)`: no hay fuente en el repo). Con la sensibilidad (0,973) y la especificidad (0,506) medidas en el umbral 0,20,
  FA por 1.000 = 1.000·(1 − π)·(1 − 0,506) y ND por 1.000 = 1.000·π·(1 − 0,973). Escenarios **hipotéticos**, no estimaciones:
  π = 0,10 daría FA 445,0 y ND 2,7 (82,1 % de las alertas serían falsas); π = 0,05 daría FA 469,8 y ND 1,3 (90,6 % falsas).
  Supone que la especificidad y la sensibilidad no cambian al cambiar π (falta validarlo).
- **Origen de los datos.** Dhaka (Bangladesh), conductores de carros particulares y buses públicos, celulares como cámara
  (Anexo; `JO-1_fuentes_m2.md`). La fuente no etiqueta tipo de vehículo, iluminación ni ángulo (F-42); lo que se sabe del ángulo y del vehículo
  sale de la muestra anotada de 100 imágenes (κ de ángulo 0,72, JO-2). Resolución medida: 640×480 en el 91 % de las imágenes.
- **Fuga residual por conductor** (`particion/resumen.json`, `fuga_residual`): la fuente no trae id de conductor (178 conductores según el
  artículo). En prueba 1 026 de 1 090 imágenes tienen en train un vecino con coseno entre 0,90 y 0,95, 0 con coseno ≥ 0,95 y 75 de 155
  fotos con marca de tiempo tienen una de train a ≤ 60 s (0 a ≤ 10 s). El desempeño en prueba puede sobrestimar el de conductores nuevos.
- **Brecha entre conjuntos.** F1 macro del ajuste fino: validación de la búsqueda 0,826; prueba 0,735 ± 0,027 en 30 semillas (semilla 0:
  0,727). En esta etapa, la validación del modelo final (parada temprana incluida) es más optimista que la prueba: FA 164,1 frente a 205,5 y
  ND 10,1 frente a 15,6 por 1.000.
- **Variabilidad entre semillas.** Rango de F1 macro de prueba [0,683; 0,788]: el umbral de una sola semilla (la 0) no es el de las otras 29
  (no se calculó; pregunta abierta).
- **Precisión en el borde.** Precisión de las alertas en prueba con c = 5: 0,735 (620 de 844).

Hipótesis falsables para la flota colombiana (a validar, no a afirmar):
- H-A1: con otra prevalencia de distracción la proporción de alertas falsas sube por encima del 26,5 % medido, aunque la sensibilidad se mantenga.
- H-A2: la especificidad en conductores nuevos es menor que 0,506 (la fuga residual por conductor hace optimista la medida).
- H-A3: la sensibilidad cae de noche o con una cámara distinta a un celular; no hay datos de iluminación en la fuente para anticiparlo.

Preguntas abiertas para José (el repo no las responde):
1. ¿Qué cámara, ángulo y montaje usaría la empresa colombiana? (`TODO(dato-faltante)`).
2. ¿Hay datos propios de la empresa, aunque sean 100 imágenes anotadas, para medir la especificidad y la sensibilidad antes de desplegar?
3. ¿Qué prevalencia de distracción es plausible en la flota, y de qué fuente? (`TODO(cita)`).
4. ¿Cómo se validaría? Propuesta mínima a discutir: grabar unas horas en vehículos de la flota con consentimiento, anotar con el mismo libro de
   códigos de JO-2 y medir FA y ND por 1.000 imágenes con este mismo umbral antes de cambiarlo; separar por conductor para no repetir la fuga residual.

## 3. Medidas preventivas (pregunta de negocio 3) — solo hechos medidos

Con base en las clases más frecuentes y en los errores del modelo:
- **Clases más frecuentes** (train: `safe_driving` 1 175, `texting_phone` 1 095, `talking_phone` 1 059, `turning` 937, `other_activities` 829;
  prueba: 252 / 233 / 227 / 201 / 177). Escribir y hablar por teléfono suman 460 de 1 090 imágenes de prueba (42,2 %) y son las dos
  distracciones mejor detectadas: `talking_phone` con sensibilidad 0,894 y precisión 0,981; `texting_phone` con 0,678 y 0,854.
- **Errores dominantes.** `safe_driving`→`other_activities` (121), `texting_phone`→`other_activities` (67) y `talking_phone`→`other_activities` (17):
  `other_activities` funciona como clase «cajón» (precisión 0,396, sensibilidad 0,802). Con la agrupación, esto produce falsas alarmas
  (primer caso) o errores sin efecto (segundo y tercero).
- **Medidas que se desprenden de los datos** (para que José decida cuáles se recomiendan; ninguna se prueba aquí):
  - Como el teléfono (escribir o hablar) es lo más frecuente y lo mejor detectado, una política específica para ese par es la de mayor
    cobertura medida; `other_activities` es la clase más difícil de convertir en una alerta confiable.
  - Revisión humana de una muestra de las alertas antes de actuar con consecuencias para el conductor: de las 224 falsas alarmas del umbral
    0,20, 133 (59,4 %) tienen `other_activities` como clase más probable, 17 son `texting_phone` o `talking_phone`, y 74 (33,0 %) tienen
    una clase «sin alerta» como la más probable y alertan solo porque el umbral es bajo (P(con alerta) ≥ 0,20). Es el costo de elegir c = 5.
  - Reportar la tasa de alertas por conductor y por turno para no depender de una alerta aislada (el conjunto no tiene secuencias; la
    propuesta no se probó).
  - Medidas no basadas en el modelo (capacitación, pausas, normas de uso del teléfono): `TODO(cita)`; el repo no tiene fuente.

Preguntas abiertas para José: ¿qué acción desencadena la alerta (aviso sonoro, mensaje al despachador, registro)?, porque de eso depende el
costo real de una falsa alarma frente a una ND y, con él, el valor de c = 5 (no hay un dato que lo fije).

## 4. Candidatos sospechosos para la cacería (a revisar)

- La tasa de alertas es mayor que la prevalencia real (77,4 % frente a 58,4 % con c = 5): coherente con el costo, pero conviene que el blog no la
  presente como «detecta distracciones» sin esa advertencia.
- La validación de la etapa se calcula en CPU float32 y la prueba viene de la GPU con AMP fp16 (JO-6): el F1 macro de validación en CPU coincide
  con el del registro de JO-6 (0,81830 en ambos), pero no se comprobó la diferencia de probabilidades en validación (JO-7 midió ≤ 4,4e-3 en prueba).
