# Revisión JO-2 — revisor-calidad

Eres `revisor-calidad`. JO-2 (descriptivo de M2) ya fue aprobado por `revisor-spec` (con observaciones, aplicadas). Revisa la
calidad del código: legibilidad, estructura, pruebas, eficiencia y facilidad para explicarlo y modificarlo en vivo en la
sustentación. No edites nada: entrega hallazgos.

Rama `dev/jose`; cambios de JO-2 = `git diff 0cd0477..HEAD -- src/ configs/ tests/`:
- `src/m2_conduccion/eda.py` (comando `.venv/bin/python run.py m2-eda --config configs/m2/eda.yaml`)
- `configs/m2/eda.yaml`
- `tests/test_eda_m2.py`

Contexto: `docs/spec/SPEC.md` §0 y §5.12; `docs/spec/partes/jose.md` §3.1. Referencia de estilo del proyecto:
`src/m2_conduccion/particion.py` y `src/m3_recomendacion/` (descriptivo de M3). Funciones comunes: `src/comun/eda.py`,
`src/comun/seeds.py`, `src/viz/estilo.py`.

Mira en particular: tamaño y cohesión de `eda.py` (¿conviene partirlo?), funciones largas, duplicación (p. ej. la carga del libro
de códigos repetida), que la construcción de `hipotesis.json` sea entendible y no frágil, que las pruebas prueben comportamiento
(no implementación) y cubran los casos borde (revisión humana incompleta, etiquetas fuera del libro, no pisar la revisión humana),
determinismo de semillas, y si un integrante podría cambiar en vivo un parámetro (p. ej. `muestra.por_clase` o `alfa`) y predecir
qué pasa.

Corre `.venv/bin/python -m pytest tests/test_eda_m2.py -q`.

Reporte: veredicto (APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO), bloqueantes y no bloqueantes con archivo:línea. Corto.
