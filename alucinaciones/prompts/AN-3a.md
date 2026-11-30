# AN-3a — prompt literal del orquestador (Opus 5.5) al `implementador-experto`, 2026-11-29

Eres el implementador-experto de **AN-3** (MLP y red secuencial de M1). Dirige Andrés, rama `dev/andres` (ya activa). Responde en
español. Repositorio: el directorio actual. Python: `.venv/bin/python` (torch CPU, pandas 3). Sin internet. **No hagas commits ni
push ni cambies de rama.** Si algo contradice el Spec o el código de AN-1/AN-2, detente en ese punto y repórtalo; no lo resuelvas.

## Contexto que debes leer (y nada de otros módulos: ni M2 ni M3)
- `docs/spec/SPEC.md`: §0, §3, §4.1, §5.1–§5.3, §5.9, §6 y del Anexo solo Módulo 1: tareas 6–8, fundamentación y figuras comunes.
- `docs/spec/partes/andres.md` §3.0–§3.4: R1–R12 y B1–B7 son [DECIDIDO]; impleméntalas tal cual.
- `alucinaciones/prompts/AN-3.md`: **§3 (interfaz), §4 (pruebas mínimas) y §5 (código limpio) son tu especificación literal.** Donde
  choquen con B1–B7 o con las precisiones de abajo, ganan estas.
- `src/m1_demanda/{evaluacion,perdidas}.py`, `src/m1_demanda/README_evaluacion.md`, `configs/m1/evaluacion.yaml`,
  `tests/test_fuga_m1.py`, `src/comun/{seeds,torch_utils,config,results}.py`, y de `src/m1_demanda/referencia.py` solo `_leer_serie`,
  `_leer_calendario` y `_variables_calendario`.

## Archivos
Crear: `src/m1_demanda/ventanas.py` (numpy/pandas, sin torch), `src/m1_demanda/redes.py`, `configs/m1/base.yaml`,
`configs/m1/demo.yaml`, `tests/test_ventanas_m1.py`, `tests/test_redes_m1.py`. Editar: `tests/test_fuga_m1.py`, **solo agregando**.
No toques nada más: ni núcleo, ni `run.py`, ni `src/comun/`, ni `evaluacion.py`, `perdidas.py`, `referencia.py`, `pred_test_*`, ni
`results/`. El README de las redes lo hace el orquestador al cerrar.
Importante: NO corras la suite completa (`tests/test_no_network.py` reescribe archivos de M3 de otro integrante). Corre solo las pruebas
de M1 de esta tarea.

## Precisiones
1. **Config** (B3), claves exactas de `base.yaml` (`hereda: evaluacion.yaml`): `datos.calendario`,
   `modelo.{tipo: mlp|gru|lstm, ventana: 28, capas, unidades, dim_embedding: 3, unidades_decodificador: 32, k_inicial_maximo: 1000}`,
   `perdida.{familia: binomial_negativa, peso_cuantiles: 1.0}`, `regularizacion.{dropout: 0.1, weight_decay: 1e-4}`,
   `entrenamiento.{optimizador: adam, lr: 1e-3, tam_lote: 64, epocas: null, max_epocas: 200, paciencia: 15, recorte_gradiente: 1.0}`,
   `semillas.{base_seed: 2026, n: 30}`, `device: cpu`, `salida.carpeta: results/data/m1/redes`. Por defecto `tipo: mlp`, capas 2,
   unidades 64; la GRU se corre con `--set modelo.tipo=gru --set modelo.capas=1 --set modelo.unidades=32`. Nombre = `red_<tipo>`.
   `cuantiles` y la partición se heredan. `demo.yaml`: unidades 8, epocas 3 y max_epocas 3, carpeta `results/data/m1_demo/redes`.
   Valida la config con errores explícitos (tipo, familia u optimizador desconocidos, ventana < 1…).
2. **B1.** `dispersion_inicial(serie_ruta_hasta_fin, k_maximo)`: k₀ = m²/(Var(y_t − y_{t−7})/2 − m), varianza con ddof=1 y pares con
   ambos observados, m = media de los observados; denominador ≤ 0 → k_maximo; también se recorta por arriba en k_maximo; sin 2 pares
   o m ≤ 0 → ValueError. θ = softplus⁻¹(k₀) con una forma estable (k + log(−expm1(−k))), probada ida y vuelta con k de 1e-3 a
   1e3. Va en `ventanas.py` (numpy) salvo la inversa, que puede ir en `redes.py`. Documenta la derivación y que supone media estable
   e independencia entre t y t−7 (como A3). Da como resultado k entre ~20 y ~85 en los datos reales: compruébalo.
   El k que usa `forward` pasa por un piso positivo (p. ej. `tasa_positiva(theta)`), para que nunca sea 0 en float32.
3. **B2.** `escala_ventana` lanza error si todo es NaN (función pura). `ejemplo_de_origen` recibe el respaldo por ruta (media de
   train ≤ fin, calculada en `ajustar`) y lo usa solo entonces. `construir_ejemplos` DESCARTA las ventanas sin ningún
   observado y los ejemplos sin ningún objetivo observado.
4. **B4.** `curva_de_aprendizaje` devuelve `{perdida_train, perdida_val, mejor_epoca, epoca_parada, paciencia, max_epocas, n_train,
   n_val, tiempo_s, …}`. Mejora = pérdida de validación ESTRICTAMENTE menor. Para cuando las épocas sin mejora superan `paciencia` de
   forma que con paciencia = 0 se detiene en la primera época sin mejora y con paciencia = p tras p épocas seguidas
   sin mejorar (p ≥ 1). `perdida_train` = media durante la época (con dropout), ponderada por nº de días observados; `RedM1` guarda
   su propio historial `perdida_train` para poder comprobar, con igualdad EXACTA, que reentrenar con `epocas = mejor_epoca` reproduce
   las primeras `mejor_epoca` épocas. Curva y `ajustar()` comparten la misma función de época, sin código duplicado. `mejor_epoca` con
   pérdidas no finitas → error. La validación: orígenes diarios de `fin_busqueda` al último origen de validación inclusive (63 × 6
   = 378 ejemplos con la partición real), objetivos ≤ `fin_entrenamiento`; entradas ≤ origen. La curva NUNCA usa datos > `fin_entrenamiento`.
   La estandarización de log-escala y k₀ salen solo de train (≤ `fin_busqueda`).
5. `perdida_total(salida, y, escala, familia, cuantiles, peso_cuantiles)`: máscara = ~isnan(y); Poisson con `completa=True`.
   **Ojo con el orden**: `perdidas.pinball_multiple(qhats, y, …)`. k se expande a la forma de μ.
6. `fin` es propiedad de solo lectura. `ajustar()` empieza por `serie[fecha <= fin]` para todo lo AJUSTADO; la historia completa
   se guarda para `pronosticar()`, que solo mira ≤ origen y cuyo resultado no depende del número de orígenes. Reajustar el mismo
   objeto equivale a uno nuevo. `pronosticar` falla claro si: no está ajustado, horizonte > 30 o < 1, cuantiles ≠ entrenados, origen
   < fin, origen sin ventana completa o posterior al último día de la serie. Horizonte < 30 → las primeras filas. Regla 3: nada
   anterior a `inicio_entrenamiento`. Huecos de FECHA (no NaN) → error, como en el arnés.
7. Recorta `max(0, q)` solo en `pronosticar` (B7). Los cuantiles finales van a float64 sin crear cruces.
8. Vacación nula → 0; calendario que no cubre una fecha → error; falta la columna de vacaciones del municipio → error.
9. `main(cfg)` + `_cli` (`--config`, `--set`, como `evaluacion.py`): imprime la config resuelta; curva (semilla base) → red nueva con
   `mejor_epoca`, `fin = fin_busqueda` → `evaluar_origen_rodante` en los 9 orígenes de VALIDACIÓN → `metricas(...,
   fin_escala=fin_busqueda)`. Escribe en `salida.carpeta`: `curvas/<modelo>.json`, `arquitectura/<modelo>.json`,
   `validacion_<modelo>.json` (parámetros, mejor_epoca, epoca_parada, MAE, RMSE, MASE, mase_12m, pinball, cobertura agregadas y por
   ruta, tiempos, config usada). Con `epocas` dada en la config, la red final usa esas. NUNCA evalúa en prueba ni escribe `pred_test_*`.
   Con los sintéticos no corre `main` (no tienen calendario): las pruebas usan un fixture.
10. `parametros_teoricos(cfg_modelo, n_rutas)`: fórmula a mano con el doble sesgo de PyTorch; incluye embedding y θ_ruta.
11. Pruebas rápidas: las fábricas diminutas (unidades 8, 2 épocas, ventana 14) deben correr en segundos; si hay decenas de
    ajustes idénticos, baja lote/épocas o vectoriza `construir_ejemplos`, pero NO metas cachés en el código de producción.
    Reporta cuánto suma `test_fuga_m1.py` antes y después. El tramposo `RedQueValidaEnAjustar` hereda de `RedM1` y elige las épocas
    mirando datos > fin; comprueba que la perturbación lo detecta (con una config en la que el número de épocas sí cambie).
12. B6: sobreajuste de un lote pequeño en 200 pasos → MAE del punto y pinball bajan ≥ 50 %, pérdida total baja.
13. Vectoriza donde no oscurezca: AN-5 hará 30 semillas y AN-4 50 ensayos; `construir_ejemplos` no debe dominar el tiempo.

## Entrega
Formulación (5–10 líneas), archivos, salida real de las pruebas con tiempos, k₀ por ruta en datos reales con `fin_busqueda`,
nº de parámetros de las dos redes por defecto (el prototipo del orquestador dio MLP 14 237 y GRU 5 469: confirma o explica la
diferencia), riesgos residuales y todo lo que hayas tenido que decidir tú. No afirmes nada que no hayas corrido.
