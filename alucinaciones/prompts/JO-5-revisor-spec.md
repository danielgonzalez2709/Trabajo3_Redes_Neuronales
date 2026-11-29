# JO-5 — prompt literal de la sesión principal (Opus 5.5) al revisor-spec (Sonnet), 2026-11-29

Revisa la tarea JO-5 del Trabajo 3 (M2: CNN propia + ajuste fino de ResNet-18 + búsqueda Optuna) en la rama `dev/jose`
(repo en el directorio actual, Windows, Python `.venv/Scripts/python`). Idioma: español neutro.

Contrato: `docs/spec/partes/jose.md` §3.3, decisiones **D1–D9 de JO-5** (y D1 de JO-4 para los pesos); `docs/spec/SPEC.md` §3
(filas Redes, Búsqueda, GPU, Interpretabilidad M2), §5.5, §5.6 (la arquitectura debe dejar listos `logits`, `mapas` de la
última conv y `pesos_cabeza`; el ONNX es JO-9), §5.9, §6, y del Anexo «Módulo 2 → Tareas», tarea 5 («optimicen arquitectura,
aumento de datos, regularización, optimizador y tasa de aprendizaje con un método de búsqueda justificado»). El prompt que
recibió el implementador está en `alucinaciones/prompts/JO-5-implementador.md`.

Diff a revisar: `git diff 9f76425..HEAD` (archivos nuevos `src/m2_conduccion/{redes,aumentos,entrenamiento,busqueda}.py`,
`configs/m2/{cnn_propia,ajuste_fino}.yaml`, `tests/test_redes_m2.py`; cambiado `src/m2_conduccion/experimento.py`).

Verifica, con evidencia `archivo:línea`, que se cumple EXACTAMENTE el Spec (ni más ni menos):
- Cada D1–D9 (rangos, magnitudes de aumento, volteo solo en train, lr condicionados al optimizador, épocas, paciencia, número
  de ensayos, semilla del sampler, criterio F1 macro de validación, AMP, determinismo, salidas y claves de §5.9).
- Ausencia de fuga: prueba no se carga ni se usa; normalización y aumentos sin estadísticas de validación/prueba.
- Comparación justa (§6): `n_configuraciones_busqueda`, `tiempo_total_s`, `device`, `evidencia` con huellas.
- Todo parámetro en la config (nada fijo en el código); `CrossEntropyLoss` sobre logits; cabeza GAP + lineal con CAM posible.
- Que las pruebas prueban lo que dicen (no solo que existen). Corre `.venv/Scripts/python -m pytest tests/test_redes_m2.py -q`.

Supuestos que declaró el implementador y que debes juzgar contra el Spec: rango de `factor_lr_cabeza` log [1, 10] marcado
PROPUESTO (D5/D6 no lo fijan); recorte como fracción de área; brillo/contraste multiplicativos; capas congeladas de la ResNet
en modo eval; mapas de la CNN tras el último maxpool; `en_borde` con el 10 % extremo; `sha256_imagenes` leído de
`procesado.json`; familias como claves de primer nivel en `hpo_ensayos.json`; con `--set salida.carpeta` hay que redirigir
también `salida.config_destino`. Los 3 fallos de la suite completa (`test_eda_m1.py::test_rutas_por_defecto...` y dos de
`test_export_m3.py`) están fuera del diff: solo dime si el diff los causa.

No edites nada. Entrega: veredicto APROBADO / NO APROBADO y la lista de hallazgos con severidad (BLOCKER, CRITICAL, WARNING,
SUGGESTION), `archivo:línea` y la cláusula del Spec que incumple. No inventes requisitos que el Spec no tiene.
