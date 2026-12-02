# AN-9 — cazador-alucinaciones (Opus), 2026-12-01

Alcance: `blog/secciones/04-m1-redes.md` (425 líneas) y `blog/secciones/anexos/E-m1-redes.md` (359 líneas, ya con la subsección
«Métricas completas»), en el estado del árbol de trabajo del 1-dic. Prompt literal: `alucinaciones/prompts/AN-9-cazador-alucinaciones.md`.
No se repite lo del verificador-matematico (`vm_0*`). No se editó el blog ni `alucinaciones/registro.md`.

Evidencia propia:
- `caz_01_comprobaciones.py` + `caz_01_comprobaciones_salida.txt` (orígenes por fecha de fin de año, escala de las NLL, CPU registrado).
- Fuentes primarias descargadas al scratchpad (no versionadas): Cho et al. 2014, versión ACL Anthology D14-1179 (11 págs., SHA-256
  `c948d89c…5a14a81`) y arXiv:1406.1078v3 (15 págs., `35acfcc5…82119c`); preprint de Hyndman y Koehler (2 nov 2005,
  robjhyndman.com/papers/mase.pdf); arXiv:1704.04110 (DeepAR); arXiv:0912.0902 (Gneiting 2011); Gneiting, Balabdaoui y Raftery 2007
  (copia de la Univ. de Washington); FPP3 §5.8 (otexts.com/fpp3/accuracy.html).
- Crossref (`api.crossref.org/works/<doi>`) para los 7 DOI nuevos.

## (a) Entradas nuevas de `references.bib` contra Crossref

| Clave | Autores | Año | Revista / editorial | Vol.(núm.) págs. | DOI | Veredicto |
|---|---|---|---|---|---|---|
| cho2014 | 7, coinciden | 2014 | EMNLP 2014, ACL | 1724–1734 | 10.3115/v1/D14-1179 | correcta |
| hyndman2006 | Hyndman, Koehler | 2006 | Int. J. Forecasting | 22(4) 679–688 | 10.1016/j.ijforecast.2006.03.001 | correcta |
| koenker1978 | Koenker, Bassett | 1978 | Econometrica | 46(1) 33–50 | 10.2307/1913643 | correcta (Crossref solo da la pág. inicial 33; 33–50 lo confirma la Econometric Society) |
| salinas2020 | 4, coinciden | 2020 | Int. J. Forecasting | 36(3) 1181–1191 | 10.1016/j.ijforecast.2019.07.001 | correcta |
| cameron2013 | Cameron, Trivedi | 2013 | Cambridge University Press, 2.ª ed. | — | 10.1017/CBO9781139013567 | correcta |
| gneiting2011b | Gneiting | 2011 | JASA | 106(494) 746–762 | 10.1198/jasa.2011.r10138 | correcta |
| gneiting2007 | Gneiting, Balabdaoui, Raftery | 2007 | JRSS-B | 69(2) 243–268 | 10.1111/j.1467-9868.2007.00587.x | correcta |

Nota menor: en Crossref el título de gneiting2007 va en mayúsculas de título («Probabilistic Forecasts, Calibration and Sharpness») y
el nombre de la revista es «Journal of the Royal Statistical Society Series B: Statistical Methodology» (OUP, que la reedita); el .bib
usa la forma de Wiley. No cambia la cita. No hay clave `gneiting2011` sin «b»: el sufijo no estorba (APA imprime el año).

## (a) Cada cita contra lo que se le atribuye

| # | Línea | Afirmación | Fuente primaria | Veredicto |
|---|---|---|---|---|
| C1 | 04:56 | MASE con la diferencia ingenua es de @hyndman2006; la estacional, de @hyndman2021 | Preprint H&K: escala = MAE dentro de muestra del ingenuo (paseo aleatorio); para estacionales solo menciona «naïve2» como referencia de medidas relativas, no un MASE estacional. FPP3 §5.8: «For seasonal time series, a scaled error can be defined using seasonal naïve forecasts: q_j = e_j / (1/(T−m) Σ |y_t − y_{t−m}|)» | correcta |
| C2 | 04:66 | ρ_τ es la de @koenker1978; consistente para el cuantil (no «propia») según @gneiting2011b | Gneiting 2011 (arXiv:0912.0902), resumen: «consistent for a quantile if and only if it is generalized piecewise linear»; distingue «proper scoring rule» (l.542 del texto extraído). Koenker y Bassett: texto completo no abierto (JSTOR); que la regresión cuantílica minimiza la función de verificación ρ_θ es su contribución reconocida (Koenker, «Quantile regression 40 years on», 2017) | correcta (Koenker: metadatos verificados; contenido por fuente secundaria del propio autor) |
| C3 | 04:74 | Contrastar frecuencia observada con la nominal es la calibración de @gneiting2007 | Gneiting et al. 2007, tablas 3 y 6: «Empirical coverage of central prediction intervals … The nominal coverage is 50% and 90%» | correcta (su cobertura es de intervalos centrales; la del blog, unilateral, se declara propia) |
| C4 | 04:94 | k = 1/α de DeepAR (@salinas2020) | arXiv:1704.04110 §3.1: «the shape parameter α scales the variance relative to the mean, i.e. Var[z] = µ + µ²α» | correcta |
| C5 | 04:117–128 | GRU de PyTorch ≠ @cho2014: Cho aplica r antes de U; misma mezcla h_t | Cho et al., ec. (7) h_j = z_j h_{t−1} + (1−z_j) h̃_j; ec. (8) h̃_j = φ([Wx]_j + [U(r ⊙ h_{t−1})]_j) | correcta |
| **C6** | 04:128 | Cho «escribe las ecuaciones sin sesgos (los omite por claridad, apéndice A.1)» | La versión citada (EMNLP, DOI 10.3115/v1/D14-1179, 11 págs.) termina en la pág. 1734 con las referencias y **no tiene apéndice**; sus ecs. (5)–(8) no llevan sesgos pero no dicen que se omitan. «To make the equations uncluttered, we omit biases» está en el **apéndice A.1 de arXiv:1406.1078v3**, no en la versión del DOI | **imprecisa** (ver H1) |
| C7 | 04:78 | «se busca la verosimilitud de un modelo de conteo [@cameron2013]» | Libro no abierto; que Poisson y BN son los modelos de conteo de referencia es el tema del libro (cap. 3) | no verificable en texto; atribución genérica razonable |
| C8 | 04:102 | Poisson estima bien la media aunque la varianza esté mal especificada (cuasi-verosimilitud, @cameron2013) | Libro no abierto. El resultado estándar (PML de Poisson consistente si la **media condicional** está bien especificada) existe, pero la frase omite esa condición | no verificable / imprecisa leve; ya tiene `revisar: Andrés` que pide la página |
| C9 | 04:202 | TPE [@bergstra2011; @akiba2019] | Claves verificadas en JJ-9; `hpo_ensayos.json`: `TPESampler`, `multivariate: true`, 10 de arranque, `NopPruner` | correcta |

## (b) Afirmaciones causales o generales sin evidencia

| # | Línea | Afirmación | Evidencia | Veredicto | Probable origen |
|---|---|---|---|---|---|
| **H2** | 04:36 y 04:410 | «El tramo del 26 al 31 de diciembre de 2023 lo pronostica un solo origen (2023-12-01, h = 25 a 30)» | `caz_01`: con h = 1 el día siguiente al origen, el origen 2023-11-24 llega hasta el 24-dic (h = 30); el 25-dic solo lo pronostica 2023-12-01 (h = 24). Un solo origen: **25 al 31 de dic (7 fechas), h = 24 a 30** | **incorrecta** (menor; el mensaje se mantiene) | Spec `andres.md` §3.1 A7, l.87, escrita por la sesión orquestadora el 29-nov (commit `b305522`); el redactor la copió. Sin prompt literal del texto de A7 → origen «SIN PROMPT» |
| **H3** | 04:78 | «una pérdida cuadrática (que supone ruido simétrico de varianza constante) no es la adecuada» | Gneiting 2011 (arXiv:0912.0902, l.665 del texto extraído: «S(x, y) = (x − y)², which is consistent for the mean»): el error cuadrático es consistente para la media bajo cualquier distribución (Bregman); lo de «simétrico, varianza constante» es la lectura como NLL gaussiana homocedástica. Además la propia red usa la MASE (error absoluto) para elegir | **imprecisa** (Conceptos, menor) | redactor-tecnico (el prompt solo decía «por qué conteo → Poisson y binomial negativa») |
| **H4** | 04:202 (cuerpo) frente a E:179 (anexo) | Cuerpo: «sin podado (las verosimilitudes de Poisson y binomial negativa no están en la misma escala)». Anexo D1: la Poisson se entrena completa «para que la pérdida de Poisson sea comparable con la de la binomial negativa» | `caz_01` §2: con la Poisson completa las dos NLL están en nats por día del mismo y, y la BN con k = 1e9 da 4,267370 = Poisson completa 4,267370; sin log y! la Poisson da −1 409,7. `redes.py:431`: «Poisson con log y! (completa) para poder comparar familias». Las dos frases se contradicen; la del podado solo vale para la Poisson sin log y! | **imprecisa / contradicción interna** (Conceptos, menor) | Prompt literal del orquestador AN-4 (`alucinaciones/prompts/AN-4.md` l.38–39 y `AN-4d.md` l.4–6) → docstring de `hpo.py:9` y `crear_estudio` → spec S1 → redactor |
| H5 | 04:202 y aprendizaje 6 (04:421) | «el embedding permite compartir estructura entre rutas parecidas»; «Un modelo global con embedding comparte estructura entre rutas» | No se midió: no hay modelo por ruta ni análisis del embedding. La spec R1 solo da el motivo del tamaño de muestra (459 frente a 2 754 ventanas) | no verificable (afirmación general sin evidencia; menor) | redactor-tecnico |
| H6 | E:7 | «SGD con momento 0,9 necesita una tasa mayor que Adam» | Heurística general; la spec S6 solo fija rangos condicionales «nuestros, no de la literatura». No medido | no verificable (menor; basta «se dio a SGD un rango mayor») | redactor-tecnico |
| H7 | 04:166 | Pie de la tabla de modelos: «Los tiempos son CPU de un hilo (AMD Ryzen 5 3500U)», que incluye los de la búsqueda | `caz_01` §3: el CPU está en `summary.json` (AN-5) pero **no** en `hpo_ensayos.json` (solo `hilos: 1`, `device: cpu`). El de la búsqueda (32 y 97 min) no está registrado; probablemente la misma máquina (mismo autor de commit), pero no consta | imprecisa leve / no verificable para la búsqueda (Datos, menor) | redactor-tecnico (generalizó el CPU de AN-5) |

Verificadas como correctas en (b):
- «La causa no se ha establecido» (04:274), «solo se midió el síntoma» y la limitación «Atribución de causas» (04:412): bien acotadas.
- Sensibilidad al calendario (E:287–313): «no es un efecto causal», «la red extrapola»; las cifras de días activos y fuera de train
  coinciden con `sensibilidad_red.json` (fin de año 22 días y 0 fuera de train en las 6 rutas; vacaciones 28 días y 22 fuera, Cali→Bogotá 21 y 5).
  «Puentes bajan en todas, festivos suben en cinco de seis»: coincide con la tabla.
- Sobrecobertura: siempre como medición (cobertura 0,968/0,998), sin causa atribuida.
- «Poisson, Adam y GRU van confundidos» (E:102): de los 12 ensayos secuenciales con Poisson, 10 son GRU + Adam (18 es GRU + SGD; 22 es LSTM + SGD).
- «Bogotá → Sogamoso … es la del cambio de régimen» (04:306): yuxtaposición, pero la limitación de 04:412 dice que es interpretación.
- Aprendizajes 1–5, 7 y 8: cada uno con su cifra o con la regla declarada; ninguno usa «siempre».

## (c) Contraste con la spec de Andrés y con el código

| Afirmación del blog | Spec / código | Veredicto |
|---|---|---|
| Pruebas comparan (8) a mano contra `nn.GRU` (04:128) | `tests/test_redes_m1.py::test_ecuaciones_de_la_gru_del_docstring_contra_pytorch` | correcta |
| Red tramposa que valida dentro de `ajustar()` (04:38) | `tests/test_fuga_m1.py:670` `RedQueValidaEnAjustar` | correcta |
| `especial` = festivo ∨ puente ∨ Semana Santa ∨ fin de año (04:162) | `ventanas.py:7,43` | correcta |
| 200 épocas, paciencia 15, k₀ tope 1 000, λ_q = 1, lote 64, recorte 1,0 | `configs/m1/base.yaml` l.19, 23, 32–36 | correcta |
| Stirling para k grande, doble precisión, error 5,9e-8 con float32, «no es cota demostrada» (E:197) | `perdidas.py:32, 117–131, 149–152` | correcta |
| Empate de PyTorch da (1 − 2τ)/2 (E:215) | `perdidas.py:165` usa `torch.maximum`; `vm_01` lo midió | correcta |
| TPE multivariado, 10 de arranque, sin podado | `hpo_ensayos.json` `sampler` | correcta |
| Ganadoras en el borde (04:212) | Spec §3.4 añade «2 capas» en la secuencial; el blog lo omite | correcta (omisión, no error) |
| Tarea 8 pide RMSE | Ahora en el anexo E («Métricas completas», `m1-redes-rmse-ruta`) | cubierto |
| Criterio de aceptación de AN-9: «Ecuaciones LSTM/GRU» | Solo la GRU (la ganadora); la LSTM fue hiperparámetro y no ganó | observación para Andrés, no error |
| Cobertura P50 del ingenuo: 0,533 (cuerpo, tabla `m1-redes-cuantiles`) y 0,532 (anexo, `m1-redes-metricas-completas`) | `summary.json`: 0,5325 | inconsistencia de redondeo entre tablas (menor; unificar) |

## (d) Marcas

- `revisar: Andrés`: **4**, no 5, todas en el cuerpo (04:34 A7; 04:102 cuasi-verosimilitud y página de Cameron; 04:212 no ampliar el
  espacio; 04:370 cifras de cruces de AN-7). El anexo no tiene ninguna. Con el `TODO(cita)` de 04:94 suman 5 marcas: probablemente el
  prompt contó las cinco juntas.
- `TODO(cita)`: 1 (04:94, forma con k de la BN). Además el texto visible lo dice («no tiene una fuente primaria abierta que hayamos podido verificar»).
- Ninguna fue borrada. Todas son comentarios HTML (convención del proyecto): visibles en la fuente, **invisibles en la página publicada**
  (no hay hook en `blog/hooks/` que las muestre o haga fallar `--strict`). Si deben resolverse antes de publicar, hay que buscarlas en la fuente.

## Candidatos para Andrés (AN-10) — no registrados

| Id | Categoría | Severidad | Afirmación | Origen | Prompt literal |
|---|---|---|---|---|---|
| H1 (C6) | Bibliografía | menor | «apéndice A.1» de Cho et al. atribuido a la versión del DOI (EMNLP), que no tiene apéndice | redactor-tecnico o investigador-fuentes (no está guardada la respuesta del investigador) | `AN-9-redactor-tecnico.md` (decía solo «no lleva sesgos») |
| H2 | Datos (cifras) | menor | «del 26 al 31-dic lo pronostica un solo origen, h = 25 a 30»; es del 25 al 31, h = 24 a 30 | sesión orquestadora al escribir A7 (29-nov) | SIN PROMPT para A7; el redactor lo reprodujo con `AN-9-redactor-tecnico.md` |
| H3 | Conceptos | menor | la pérdida cuadrática «supone ruido simétrico de varianza constante» | redactor-tecnico | `AN-9-redactor-tecnico.md` |
| H4 | Conceptos | menor | «sin podado porque las NLL no están en la misma escala», contradicho por la Poisson completa del propio código | orquestador AN-4 | `AN-4.md` l.38–39 y `AN-4d.md` l.4–6 |
| H5–H7 | Conceptos / Datos | menores | embedding «comparte estructura»; SGD «necesita» lr mayor; CPU de la búsqueda no registrado | redactor-tecnico | `AN-9-redactor-tecnico.md` |

Correcciones propuestas (no aplicadas): H1 «… y escribe las ecuaciones sin sesgos (la versión de arXiv, apéndice A.1, aclara que los omite
por claridad)» o quitar «apéndice A.1»; H2 «del 25 al 31 … (h = 24 a 30)» en 04:36 y 04:410, y en `andres.md` A7; H3 «una pérdida
cuadrática estima la media pero no aprovecha que los datos son conteos ni modela su varianza»; H4 quitar el paréntesis del podado o
cambiarlo por «el objetivo es la MASE de validación, no la pérdida por época»; H5 «se espera que comparta…» o quitarlo del aprendizaje 6;
H6 «se dio a SGD un rango de tasas mayor»; H7 «Los tiempos de las 30 semillas son de un AMD Ryzen 5 3500U (un hilo); el CPU de la búsqueda no se registró».
