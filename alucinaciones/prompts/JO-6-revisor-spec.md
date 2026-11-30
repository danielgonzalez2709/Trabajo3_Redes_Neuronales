# JO-6 — prompt literal de la sesión principal a `revisor-spec` (Sonnet), 2026-11-30

Revisa la tarea **JO-6 (M2: 30 semillas)** en `C:\Users\Jose Miguel\Documents\ia\Trabajo3_Redes_Neuronales`, rama `dev/jose`,
último commit `feat(m2): JO-6 seeds stage...`. Aún NO se corrieron las 30 semillas: revisas el código antes de gastar 2 h de GPU.

Contrato (léelo tú mismo): `docs/spec/partes/jose.md` §3.3, **D11–D16** (y JO-5 D7–D8 que heredan); núcleo `docs/spec/SPEC.md`
§5.9, §6, §7.1 y el Anexo «Regla de comparación justa» y M2 tarea 6.

Archivos a revisar: `src/m2_conduccion/semillas.py`, `src/m2_conduccion/experimento.py`, `configs/m2/semillas_cnn_propia.yaml`,
`configs/m2/semillas_ajuste_fino.yaml`, `tests/test_semillas_m2.py` (puedes leer `busqueda.py`, `entrenamiento.py`,
`referencia.py` para contrastar).

Verifica exactamente, con evidencia `archivo:línea`:
1. Semilla efectiva `base_seed + run_id`, run_id 0…29, con `src/comun/seeds.py`; 30 archivos `semillas/<modelo>_seed<k>.json`.
2. Pesos solo con train; validación solo para la parada temprana con la mejor época restaurada; prueba evaluada UNA vez por
   corrida y nunca usada para elegir nada (ni la semilla final, ni la época, ni hiperparámetros). Busca cualquier camino por el
   que la prueba influya.
3. Hiperparámetros tomados de la búsqueda sin copia a mano (`hereda`), y mismo entrenamiento/aumentos/preprocesado que la
   búsqueda y que la logística (comparación justa: misma partición y preprocesamiento; evidencia SHA-256).
4. Métricas de prueba: exactitud, F1 macro, precisión y sensibilidad por clase, matriz de confusión; mismas definiciones que la
   logística (`referencia.metricas`).
5. `summary.json`: media, desviación, mejor, peor de cada métrica; `n_parametros` entrenables; `n_configuraciones_busqueda` = 30
   CNN / 10 ajuste fino leído de archivos; `tiempo_total_s` = búsqueda + semillas; `device`; `evidencia`; `modelo_final` =
   run_id 0; no borra `logistica` ni la otra red.
6. D14/D15: solo los pesos del run_id 0 en `models/m2/<modelo>.pt`; predicciones de prueba con probabilidades en el formato de la
   logística.
7. D16 reanudación correcta (huella completa; no salta una corrida con config distinta; reentrena el run_id 0 si faltan pesos).
8. Que nada sobreescriba archivos versionados de forma no declarada (el analista reemplaza `curvas/<modelo>.json` y
   `arquitectura/<modelo>.json` y respalda los de la búsqueda como `<modelo>_busqueda.json`: juzga si eso cumple D9/§5.9).
9. Ni más ni menos que el Spec: señala lo que sobra o falta.

Además, el analista propuso convenciones no escritas en el Spec: desviación muestral (ddof = 1) y `None` con una sola corrida;
tiempo de búsqueda de la CNN = ronda 1 + ronda 2. Di si contradicen algo del núcleo o del Anexo (no las decidas: escala).

Puedes correr `.venv/Scripts/python -m pytest tests/test_semillas_m2.py -q`. No edites archivos. Veredicto: APROBADO / NO APROBADO,
con lista numerada de hallazgos (bloqueante / no bloqueante) y evidencia.
