# AN-3 — prompt literal al `revisor-calidad` (Haiku), 2026-11-29

Revisa la calidad de AN-3. Solo lectura; Python: `.venv/bin/python`. Código: `src/m1_demanda/{ventanas,redes}.py`,
`configs/m1/{base,demo}.yaml`, `tests/test_{ventanas,redes}_m1.py` y lo agregado a `tests/test_fuga_m1.py` (sección 5). La lista de chequeo
es `alucinaciones/prompts/AN-3.md` §5, punto por punto: una función = un paso; `forward` <= 15 líneas y ninguna función > ~40 (mídelo con
`ast`, no a ojo); docstring en español con ecuación, formas de tensores, qué hace con los NaN, errores y referencia o `TODO(cita)`; nombres
explícitos; tipos en las firmas de `src/` (en las pruebas NO se exigen: decisión de Andrés en AN-1); constantes con nombre; sin lecturas
de disco fuera de `main`; todo parámetro en la config; errores que digan qué pasó y cómo arreglarlo; pruebas legibles. Andrés es
principiante y debe explicarlo en vivo: señala lo que no se entienda y cada afirmación de un docstring que no puedas confirmar. El
README_redes.md se escribe al cierre (no es hallazgo). Prohibido usar comandos que esperen entrada por teclado o escribir en /tmp
(nada de `cat > archivo`); no corras la suite completa. Salida: hallazgos (bloqueante / menor) con archivo:línea y arreglo propuesto;
veredicto APROBADO o RECHAZADO.
