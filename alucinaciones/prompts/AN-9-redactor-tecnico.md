# AN-9 — prompt a `redactor-tecnico` (Sonnet), 2026-12-01

## Prompt

Redacta la sección «M1 — Redes neuronales para series de tiempo» del blog (`blog/secciones/04-m1-redes.md`, hoy un placeholder) y su
anexo de detalle `blog/secciones/anexos/E-m1-redes.md` (título «### Anexo E. M1: redes, búsqueda y fundamentación matemática»).
Español, lenguaje directo, rigor matemático: cada afirmación con su cifra o su ecuación; nada de adjetivos vacíos. Cuerpo = mensajes
principales; Anexo = detalle (espacios de búsqueda y ensayos, arquitecturas completas, derivaciones paso a paso, tablas por ruta y
tramo, sensibilidad de calendario). Imita el formato de `blog/secciones/05-m1-operacion.md` y `blog/secciones/anexos/D-m2.md`
(bloques `::: figura`, `::: tabla`, referencias `[[fig:id]]`, `[[tab:id]]`, citas `[@clave]`). No repitas lo de `02-fundamentos-comunes.md`
(activaciones, backprop, SGD/Adam, dropout, parada temprana): remite a él.

Estructura del cuerpo: (1) pregunta y respuesta corta; (2) diseño sin fuga: partición, origen rodante (40 orígenes de prueba, todos
viernes), máscara de `sin_registro`, escala de MASE y la aclaración A7 de `docs/spec/partes/andres.md` §3.1 (regla 0.9 = «conocible
en el origen»; 3 días de vacaciones de 52001 en train; fin de año de prueba pronosticado por un solo origen); (3) fundamentación:
definiciones de MASE, cobertura y pinball; por qué conteo → Poisson y binomial negativa (Var = μ + μ²/k) y derivación de ambas NLL;
derivación del pinball como la pérdida que minimiza el cuantil; ecuaciones de la GRU; cuantiles sin cruce; (4) modelos (MLP y GRU
globales con embedding de ruta, ventana L = 28, parámetros, búsqueda TPE 25 + 25); (5) resultados (tabla con MASE, presupuesto,
parámetros, tiempo; error por horizonte; por ruta; cobertura y pinball; temporada alta); (6) negocio 3 (valor del pronóstico: punto
frente a P90, red frente a regresión, r*, curva de costo, ¿justifica la red su complejidad?); (7) limitaciones y aprendizajes.

Fuentes de contenido (lee, no inventes): `docs/spec/partes/andres.md` §3.1–§3.7; Anexo M1 de `docs/spec/SPEC.md` (tareas 6–8, negocio 3,
fundamentación, figuras); `docs/aportes/figuras_m1_redes.md` (pies y lecturas de las 13 figuras, ya redactados: úsalos tal cual con su
bloque `::: figura`; figuras mínimas comunes por red: arquitectura, curvas con parada temprana, búsqueda, cajas de 30 semillas);
`docs/aportes/valor_pronostico_m1.md`; `src/m1_demanda/README_{evaluacion,redes}.md`; `src/m1_demanda/{perdidas,redes}.py` (ecuaciones
reales); cifras de `results/data/m1/{summary,mejor_red,hpo_ensayos,sensibilidad_red}.json`, `semillas/`, `evaluacion/`,
`arquitectura/`, `valor_pronostico/`. Toda cifra sale de un archivo de `results/`; pon la ruta en un comentario HTML bajo el bloque.

Reglas matemáticas obligatorias (verificadas por investigador-fuentes, 2026-12-01):
- GRU: el código usa la convención de `torch.nn.GRU`, NO la de Cho et al. (2014): r_t = σ(W_ir x_t + b_ir + W_hr h_{t−1} + b_hr);
  z_t = σ(W_iz x_t + b_iz + W_hz h_{t−1} + b_hz); n_t = tanh(W_in x_t + b_in + r_t ⊙ (W_hn h_{t−1} + b_hn)); h_t = (1 − z_t) ⊙ n_t + z_t ⊙ h_{t−1}.
  Cho aplica r antes de la matriz y no lleva sesgos; di que es una variante y cita ambos. Cuenta de parámetros: 3·(u·d + u² + 2u) por capa.
- MASE: escala estacional de periodo 7 = media de |y_t − y_{t−7}| en train (`hyndman2021` para la versión estacional; `hyndman2006` define
  el MASE con la diferencia ingenua; no atribuyas la versión estacional a H&K 2006).
- Pinball: ρ_τ(u) = (τ − 1[u<0])·u con u = y − q; cita `koenker1978` y `gneiting2011b`. Es «consistente» para el cuantil (no «propia»).
- Binomial negativa: k es el inverso del α de DeepAR (k = 1/α; Salinas et al., 2020). La forma con k no tiene fuente primaria abierta:
  `TODO(cita)` en esa frase. Poisson/NB como NLL de conteos: `cameron2013`.
- Cobertura = fracción de y ≤ q̂_τ; es definición propia respaldada por la calibración de `gneiting2007`; dilo.
- Claves nuevas ya en `blog/references.bib`: cho2014, hyndman2006, koenker1978, salinas2020, cameron2013, gneiting2011b, gneiting2007.
  Existentes útiles: hyndman2021, kingma2015, pascanu2013, prechelt1998, akiba2019, bergstra2011, loshchilov2019. No añadas claves nuevas.
- Lo que dependa de una decisión de Andrés y no esté en la spec: `<!-- revisar: Andrés -->`. Variables, normas y cifras: solo de archivos.
No toques otros archivos. No edites `references.bib`. Al terminar, lista: figuras y tablas definidas (ids) y dónde se citan, cifras con su
archivo de origen, y cualquier `TODO` o `revisar` que dejaste.
