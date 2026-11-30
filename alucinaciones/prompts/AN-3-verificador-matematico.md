# AN-3 — prompt literal al `verificador-matematico` (Opus), 2026-11-29

Verifica de forma independiente la matemática de AN-3 (solo lectura en `src/` y `tests/`; scripts y salidas en
`alucinaciones/evidencias/AN-3/`, con prefijo `mat_`; Python: `.venv/bin/python`). Contexto: `docs/spec/partes/andres.md` §3.1 (A3), §3.3 (R2, R6, B1).
1. `parametros_teoricos` (`src/m1_demanda/redes.py`): deriva a mano los parámetros de MLP, GRU y LSTM (1–3 capas), embedding, θ y decodificador,
   con el DOBLE sesgo de PyTorch; compara con `nn.Module` en una rejilla. Confirma 14 237 (MLP por defecto) y 5 469 (GRU 1×32).
2. Ecuaciones de la GRU y la LSTM del docstring de `CodificadorRecurrente` frente a la documentación oficial de PyTorch (abre la página;
   cita URL y fecha): compuertas, qué multiplica r, qué pesa z, sesgos, dropout entre capas. Recalcula a mano contra `nn.GRU`/`nn.LSTM`.
3. B1: k₀ = m²/(Var(y_t − y_{t−7})/2 − m) (`ventanas.dispersion_inicial`). Deriva; di qué supone; simula BN con k conocido (sesgo y varianza con
   n = 487), con estacionalidad semanal, con tendencia y con cambio de nivel. ¿Son ciertas las frases del docstring sobre hacia dónde se
   mueve k₀? Recalcula k₀ de las 6 rutas con `fin_busqueda` (datos reales) por tu cuenta.
4. `softplus_inversa`: estabilidad de 1e-6 a 1e6 en float64 y al pasar a float32.
5. Escalado: μ = e·softplus(z)+ε y q̂ = e·cuantiles_monotonos: no cruce tras multiplicar por e, dividir entre e en la pérdida, max(0, ·) y float64.
   La pinball en unidades de escala ¿sigue teniendo el cuantil como mínimo? Di qué población de «cuantil» se optimiza al mezclar rutas y horizontes.
6. La pérdida media por época «ponderada por objetivos observados» ¿es exactamente la media sobre los días observados? ¿y
   `perdida_total` coincide con sumar NLL y pinball calculadas aparte (scipy, float64)?
7. L2 de `weight_decay` sobre θ_ruta: ¿hacia qué k empuja, y cuánto, con el término de la NLL? (solo cuantifica; lo decide Andrés).
Salida: tabla afirmación | derivación o prueba | veredicto. Bloqueante o no. CANDIDATO A HALLAZGO (Matemáticas) solo con evidencia, en especial
todo lo que un docstring afirme y sea falso. No uses comandos que esperen entrada por teclado.
