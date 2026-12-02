# AN-9 — prompt a `verificador-matematico` (Opus), 2026-12-01

## Prompt

Verifica de forma independiente la matemática y las cifras de `blog/secciones/04-m1-redes.md` y `blog/secciones/anexos/E-m1-redes.md`
(AN-9, redactados por redactor-tecnico). No modifiques archivos del repositorio; usa scripts en el scratchpad. Español.
Cada punto con un cálculo propio (no te bases en las pruebas del repo):
1. GRU, ecuación del cuerpo: coincide con `torch.nn.GRU` (compara con la documentación y numéricamente contra `nn.GRU` y `src/m1_demanda/redes.py`);
   conteo de parámetros 3(u·d + u² + 2u) y totales (GRU 10 931; MLP según `results/data/m1/arquitectura/`).
2. Pinball: ρ_τ(u) = (τ − 1[u<0])u; el minimizador de E[ρ_τ(Y − q)] es el cuantil τ (derivada F(q) − τ), incluido el caso discreto (conteos).
3. NLL de Poisson y de binomial negativa (derivación Gamma–Poisson, Var = μ + μ²/k, relación k = 1/α de DeepAR); k₀ = m²/(Var(y_t − y_{t−7})/2 − m).
4. MASE (escala estacional de periodo 7 desde train, agregación), cobertura, cuantiles sin cruce por construcción.
5. Cifras: recalcula desde `results/data/m1/` (summary.json, hpo_ensayos.json, evaluacion/, valor_pronostico/, sensibilidad_red.json, pred_test_*.parquet)
   cada cifra de las tablas del cuerpo y del anexo; en especial la tabla `m1-redes-temporada` (cálculo propio del redactor: fecha ≥ 2023-12-10,
   276 filas, 22 fechas, 4 orígenes) y los tiempos por semilla (7 115 s / 30).
6. Coherencia: L = 56 en las ganadoras (el prompt del orquestador decía 28, error del orquestador); familia de pérdida ganadora (MLP NB, GRU Poisson).
7. Atribuciones: MASE estacional → hyndman2021, MASE con diferencia ingenua → hyndman2006; pinball «consistente», no «propia»; cobertura = definición propia.
Reporta por punto: CORRECTO / INCORRECTO / NO VERIFICABLE, con la corrección exacta y la línea del archivo. Guarda scripts y salidas en
`alucinaciones/evidencias/AN-9/` (puedes escribir solo ahí). Lista como candidatos a hallazgo todo error detectado y su probable origen.
