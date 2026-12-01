# JO-6 — prompt literal de la sesión principal a `analista-experimentos` (Sonnet), 2026-11-30

Eres el analista de experimentos de la tarea **JO-6 (M2: 30 semillas de las dos redes)** del Trabajo 3. Repositorio:
`C:\Users\Jose Miguel\Documents\ia\Trabajo3_Redes_Neuronales`, rama `dev/jose`. Usa siempre `.venv/Scripts/python`
(torch 2.15.0+cu132, RTX 3050 Ti Laptop de 4 GB). Idioma de código, comentarios y salidas: español neutro (como el resto
del módulo).

## Lee antes de escribir (solo esto)
- `docs/spec/partes/jose.md` §3.3 completo (JO-4 D1–D6, JO-5 D1–D10 y **JO-6 D11–D16, que es tu contrato**).
- Núcleo `docs/spec/SPEC.md`: §5.9 (contrato de `summary.json` y `semillas/<modelo>_seed<k>.json`), §6 (comparación justa),
  §7.1 (reproducibilidad) y, del Anexo, «Regla de comparación justa» y M2 tarea 6 (métricas de evaluación).
- Código existente que DEBES reutilizar (no dupliques): `src/m2_conduccion/experimento.py` (despacho por `etapa`),
  `entrenamiento.py` (`entrenar(..., restaurar_mejor=True)` devuelve `estado_mejor`, curvas, tiempos, memoria; `evaluar`),
  `busqueda.py` (carga de datos/imágenes, construcción de redes desde hiperparámetros, evidencia/huellas, escritura de
  arquitectura y curvas), `redes.py`, `aumentos.py`, `referencia.py` (`metricas`, `actualizar_summary`, formato de
  `predicciones_prueba.csv`), `src/comun/seeds.py`, `src/comun/results.py`. Configs: `configs/m2/cnn_propia.yaml` y
  `configs/m2/ajuste_fino.yaml` (bloque `hiperparametros` elegido por la búsqueda).

## Qué construir (D11–D16)
1. Etapa `semillas` en `ETAPAS` de `experimento.py` → nuevo módulo `src/m2_conduccion/semillas.py` con `main(cfg)`.
2. `configs/m2/semillas_cnn_propia.yaml` y `configs/m2/semillas_ajuste_fino.yaml`: `etapa: semillas`, `familia`, la ruta de
   la config de búsqueda de donde se leen los hiperparámetros (`hiperparametros_desde: config`; no los copies a mano: léelos
   del archivo de la búsqueda para que no se desincronicen), `semillas.base_seed` = 2026, `semillas.n_corridas` = 30,
   `semillas.run_id_final` = 0, mismo bloque de entrenamiento (épocas máximas, paciencia, AMP) que la búsqueda, y `salida`
   (carpeta `results/data/m2`, `summary`, `modelo` → `models/m2/<modelo>.pt`). Todo comentado con la decisión que lo respalda.
3. Por cada run_id 0…29: `seeds` con `base_seed + run_id`; entrenar SOLO con train, validación SOLO para la parada temprana
   (restaurar la mejor época); UNA evaluación en prueba: exactitud, F1 macro, precisión y sensibilidad por clase, matriz de
   confusión (usa `referencia.metricas` si encaja; misma definición que la logística para que la comparación sea justa).
   Escribe `results/data/m2/semillas/<modelo>_seed<k>.json` (k = semilla efectiva o run_id: elige uno, sé consistente con
   §5.9 y documéntalo) con métricas de prueba y validación, `epoca_parada`, `epocas_corridas`, dispositivo, tiempo, memoria
   máxima y huellas.
4. D16 reanudable: si el JSON de una semilla existe y su huella (hiperparámetros + config de entrenamiento + evidencia de
   partición/preprocesamiento) coincide, se salta; si no coincide, se recalcula. El `summary` se construye desde los 30 JSON.
5. D14/D15: del run_id 0 guarda `state_dict` en `models/m2/<modelo>.pt`, `curvas/<modelo>.json`, `arquitectura/<modelo>.json`
   (sin pisar los `_ronda1`; si la búsqueda ya escribió `curvas/<modelo>.json` y `arquitectura/<modelo>.json`, decide si los de
   la semilla 0 los reemplazan o van con otro nombre y repórtalo) y `results/data/m2/semillas/<modelo>_predicciones_prueba.csv`
   (mismo formato que `referencia/predicciones_prueba.csv`). Si el run_id 0 se salta por reanudación, los pesos deben existir;
   si faltan, se reentrena el run_id 0.
6. `summary.json` con `actualizar_summary` (no borrar `logistica` ni la otra red): `metricas` con `media, desviacion, mejor,
   peor` de cada métrica (las mismas claves que la logística + por clase si es razonable), `n_corridas` = 30, `n_parametros`
   (entrenables) y congelados si aplica, `n_configuraciones_busqueda` = 30 CNN / 10 ajuste fino (desde `hpo_ensayos.json`,
   no a mano), `tiempo_total_s` = búsqueda + semillas con ambos desgloses, `device`, `modelo_final` = {run_id 0, semilla,
   regla «fijada antes de ver resultados; nunca por prueba»}, y `evidencia`. Indica desviación muestral (ddof=1) o poblacional
   y justifícalo en un comentario.

## Pruebas primero (TDD)
`tests/test_semillas_m2.py`: con datos/imágenes diminutos o fixtures existentes, en CPU, < 60 s: (a) se escriben N JSON y el
summary agrega media/desv/mejor/peor correctos a mano; (b) reanudación salta lo hecho y recalcula si cambia la huella; (c) la
prueba se usa solo para evaluar (p. ej. los pesos no dependen de las etiquetas de prueba: permutarlas no cambia el
`state_dict`); (d) solo se guardan los pesos del run_id 0; (e) `summary.json` conserva las otras claves; (f) misma semilla y
dispositivo → mismas métricas. Revisa `tests/test_no_network.py`: si un comando sin config escribe en `results/` o `models/`,
redirígelo como hacen los demás.

## Ejecución
- Corre la suite de M2 (`pytest tests -k m2 -q`) y toda la suite al final; reporta los conteos.
- Prueba de humo real en GPU con **2 corridas** (`--set semillas.n_corridas=2`) **redirigiendo `salida.*` a
  `results/data/m2_demo/` y `models/m2_demo/`** (nunca pises lo versionado). Reporta tiempo por corrida y memoria.
- **NO corras las 30 semillas completas**: las lanza la sesión principal después de la revisión. Al final, borra
  `results/data/m2_demo/` y `models/m2_demo/` o deja claro que no se versionan.
- Commits frecuentes en `dev/jose` con conventional commits, SIN líneas de coautoría ni atribución a IA. No hagas push.

## Reglas
- Prohibido inventar cifras o resultados. Si falta algo: `TODO(dato-faltante)` y repórtalo.
- No cambies el Spec ni resuelvas nada [PROPUESTO]: escala dudas en tu reporte.
- No toques `src/comun/` (si necesitas `results._escribir_atomico`, úsala como ya hace `busqueda.py` y repórtalo).
- Sin internet en los experimentos.

## Reporte final (corto)
Archivos creados/cambiados, decisiones de implementación que tomaste (con la razón), comando exacto para las 30 semillas de cada
red, resultados de pruebas, tiempos de la prueba de humo y cualquier duda o riesgo.
