# AN-1 / AN-2 — prompt literal al `documentador` (Haiku), 2026-11-29

Edita SOLO `docs/MEMORIA.md`. Hoy tiene 150 líneas y el límite es ≤ 150: lo que agregues se compensa uniendo líneas, SIN borrar ninguna decisión vigente,
pendiente, aviso ni candidato de otra persona, y sin cambiar ninguna cifra. Para hacer espacio: junta líneas cortadas de un mismo punto (máximo ~200
caracteres por línea) y condensa la bitácora de 2026-11-27. Nada de contenido técnico nuevo. Agrega (no inventes nada más):
- Estado: Spec v0.8. «M1 (Andrés): AN-1 ✅ (arnés `src/m1_demanda/evaluacion.py`, config `configs/m1/evaluacion.yaml`, resultados `results/data/m1/evaluacion/`)
  y AN-2 ✅ (`src/m1_demanda/perdidas.py`). MASE de prueba: ingenuo 1,357; regresión 1,099. Guía: `src/m1_demanda/README_evaluacion.md`.»
- Decisiones: «M1 [DECIDIDO, Andrés, 28–29-nov; `andres.md` §3.1–§3.2]: D1–D7 y A1–A7. Búsqueda ≤ 2022-09-30 con 9 orígenes de validación (2022-10-06 … 2022-12-01);
  prueba = 40 orígenes de Camila (huella `7b248080…`); `ajustar()` sin `sin_registro` (NaN en `pasajeros`); `mase_12m`; anómalos de train sí en la pérdida;
  el arnés exige `modelo.fin` (núcleo §5.3 regla 6, v0.8); regla 0.9 = conocible en el origen (declararlo en el blog).»
- Avisos: «M1 (Andrés → Camila): CA-5 ya se puede cerrar con `metricas_desde_archivo`; propuesta por hablar: 48 orígenes de prueba (primero 2023-01-06).»
  «AN-3: cada red en `FABRICAS` de `test_fuga_m1.py`.» «Las dos `pinball` tienen orden opuesto de argumentos.»
- Pendientes: Andrés: confirmar los candidatos de AN-1/AN-2; `TODO(cita)` de MASE, pinball, Poisson y binomial negativa; blog (A7).
- Cacería: candidatos de M1: AN-1 (Código, menor: docstring sobre la prueba de perturbación); AN-2 (Código: gradiente de la binomial negativa en k = 1e4);
  3 menores en docstrings (Matemáticas). Evidencia en `alucinaciones/evidencias/AN-1/` y `AN-2/`.
- Bitácora, línea nueva arriba: «2026-11-29 · Andrés · AN-1 y AN-2 ✅ (suite 2055 en verde); núcleo v0.8 (`modelo.fin`); candidatos en el registro.»
No uses comandos que esperen entrada por teclado. Informe: líneas finales y qué líneas uniste.

(La edición del `documentador` no se usó: reajustó casi todo el archivo y perdió detalles de la bitácora. El orquestador rehízo el cambio mínimo, con una
comprobación de que no se perdió ninguna palabra anterior salvo «v0.7».)
