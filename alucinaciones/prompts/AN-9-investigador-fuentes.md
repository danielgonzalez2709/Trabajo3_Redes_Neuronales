# AN-9 — prompt a `investigador-fuentes`, 2026-12-01

## Prompt

Necesito la fuente primaria verificable (APA 7.ª ed., URL o DOI, fecha de consulta) de cada referencia del blog de M1
(series de tiempo con redes neuronales). No modifiques archivos del repositorio; entrega entradas BibTeX candidatas en
tu respuesta. No inventes: si no puedes abrir la fuente, di «no verificada». Compara con `blog/references.bib` para no duplicar.
1. Cho et al. (2014), GRU (encoder-decoder, EMNLP): ecuaciones de las compuertas de actualización y de reinicio tal como las
   escriben. Indica además si la ecuación del estado candidato y la mezcla h_t = (1-z)·h_{t-1} + z·h~ siguen la convención del
   artículo o la de la documentación de PyTorch `torch.nn.GRU`.
2. Hyndman y Koehler (2006), MASE: definición literal de la escala (diferencia ingenua; versión estacional).
3. Koenker y Bassett (1978), regresión cuantílica: pérdida de verificación (pinball).
4. Salinas et al. (2020), DeepAR (Int. J. Forecasting): verosimilitud binomial negativa/escalado por ventana.
5. Fuente estándar para Poisson y binomial negativa como NLL de conteos con Var = μ + μ²/k (libro o artículo de referencia).
6. Gneiting (2011) u otra fuente para el pinball como regla de puntuación propia del cuantil, si existe.
7. Una fuente para la cobertura empírica de un cuantil (o declara que es definición propia).
Responde en español, una tabla por referencia: clave BibTeX, cita APA, URL/DOI, estado (verificada / no verificada) y qué
afirmación del blog respalda.
