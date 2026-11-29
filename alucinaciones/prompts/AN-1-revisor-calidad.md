# AN-1 — prompt literal al `revisor-calidad` (Haiku), 2026-11-28

Revisa la calidad de AN-1 (ya aprobada por revisor-spec). Solo lectura; Python: `.venv/bin/python`. Código: `src/m1_demanda/evaluacion.py`,
`configs/m1/evaluacion.yaml`, `tests/test_evaluacion_m1.py`, `tests/test_fuga_m1.py`. La lista de chequeo es `alucinaciones/prompts/AN-1.md`
§5, punto por punto: una función = una fórmula o un paso; ninguna función > ~40 líneas (mídelo con `ast`, no a ojo); docstring en español
con ecuación, símbolos, unidades, qué hace con los NaN, errores y referencia o `TODO(cita)`; nombres explícitos; tipos en TODAS las
firmas (compruébalo con `ast`); constantes con nombre; funciones puras (lectura de archivos solo en `main` y `metricas_desde_archivo`);
todo parámetro en la config; errores que digan qué pasó y cómo arreglarlo; pruebas legibles con el cálculo a mano. Andrés es principiante y
debe explicarlo en vivo: señala lo que no se entienda. El README_evaluacion.md se escribe al cierre (no es hallazgo). Salida: hallazgos
(bloqueante / menor) con archivo:línea y arreglo propuesto; veredicto APROBADO o RECHAZADO.
