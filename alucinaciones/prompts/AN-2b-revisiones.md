# AN-2b — prompt literal al `verificador-matematico` (Opus) y al `revisor-calidad` (Haiku), 2026-11-29

Segunda vuelta de AN-2, solo lectura. Lee `alucinaciones/prompts/AN-2b.md` y el diff `git diff 6808a94 HEAD -- src tests`.
- verificador-matematico: ¿el gradiente en k es correcto en todo el dominio de prueba, incluida la frontera exacta (float32 y float64)? ¿Los docstrings
  corregidos son ciertos (1,4e-11 medido, pérdida de cifras, −850,7, tendencia no lineal)? ¿Aparece un problema nuevo? No repitas lo que ya aprobaste.
- revisor-calidad: puntos 3–5 de AN-2b y tus tres bloqueantes, uno por uno: hecha / no hecha, con archivo:línea. Sin gustos nuevos. Las pruebas no
  exigen tipos ni docstrings. PROHIBIDO cualquier comando que lea del teclado (`cat > archivo` sin `<<`): ya colgó dos veces.
APROBADO o RECHAZADO.

## Mensaje adicional al verificador-matematico (literal)
Añade a tu segunda vuelta de AN-2 una comprobación: en `tests/test_perdidas_m1.py:235-236`, ¿son correctas la cota `1.01·|y − (y−μ)²|/(2k)` más el redondeo y el orden no estricto de las distancias (NB → Poisson)? Di si la prueba fallaría con una NB mal convergida. Solo lectura.
