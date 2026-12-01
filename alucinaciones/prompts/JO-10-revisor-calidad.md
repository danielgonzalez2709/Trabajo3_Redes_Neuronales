# JO-10 — prompt de la sesión principal a `revisor-calidad`, 2026-12-01

## Prompt

Revisa la calidad del código de la parte 1 de JO-10 (demo de M2 en CPU), ya aprobada por revisor-spec, en la rama `dev/jose`
(cambios sin commit). Directorio: /home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete:
`.venv/bin/python`. No modifiques archivos.

Archivos: `configs/m2/demo.yaml`, `src/m2_conduccion/demo.py`, `src/m2_conduccion/experimento.py` (registro de la etapa),
`tests/test_demo_m2.py`. Contexto: la demo reutiliza `src/m2_conduccion/semillas.py` (JO-6) y debe poder explicarse y
modificarse en vivo en la sustentación (`--set` desde `notebooks/00_sustentacion.py`).

Hallazgos ya conocidos (no los repitas salvo para proponer la solución concreta):
- La demo imprime el tiempo de búsqueda real heredado («búsqueda 4761 s + semillas 23 s…»), que puede leerse como tiempo de la
  demo; sale de `semillas._imprimir`.
- `tests/test_demo_m2.py:14` importa `_cfg` privada de `test_semillas_m2`.

Evalúa: legibilidad, estructura, nombres, duplicación con `semillas.py`, pruebas (comportamiento, casos borde, determinismo,
tiempo de la suite), claridad del encabezado de `demo.yaml` para quien cambie parámetros en vivo, y mensajes de error.

Reporte: APROBADO o CAMBIOS, con hallazgos numerados (bloqueante / no bloqueante), archivo:línea y la corrección propuesta.
