# JO-8 — prompt de la sesión principal a `revisor-calidad` (Haiku), 2026-11-30

Revisa la calidad del código de JO-8 (M2, política de alertas), ya aprobado por revisor-spec y auditor-fugas, y la corrección
de JO-7 D1 (criterio del mejor modelo por validación). Rama `dev/jose`, cambios sin commit. No modifiques archivos.

Archivos: `src/m2_conduccion/alertas.py`, `configs/m2/alertas.yaml`, `tests/test_alertas_m2.py`, y el `git diff` de
`src/m2_conduccion/{experimento.py,interpretabilidad.py}`, `configs/m2/interpretabilidad.yaml`, `src/viz/figs_m2.py`,
`tests/test_interpretabilidad_m2.py`. Contexto: `CLAUDE.md` y `docs/spec/partes/jose.md` §3.4 (D1, D8–D12).

Criterios: legibilidad, nombres, funciones cortas y explicables en vivo en la sustentación (José debe poder cambiar el umbral o
c y predecir el efecto), pruebas que prueban comportamiento, duplicación, eficiencia. Ya conocido y no bloqueante: `alertas.py`
usa privados de otros módulos (`entrenamiento._cargar_split`, `interpretabilidad._cargar_modelo`), como `semillas.py`.
Veredicto: APROBADO o hallazgos (bloqueantes / no bloqueantes) con archivo:línea. Puedes correr
`.venv/bin/python -m pytest tests/test_alertas_m2.py tests/test_interpretabilidad_m2.py -q`.
