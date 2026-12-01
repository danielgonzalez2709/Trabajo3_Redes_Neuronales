# JO-10 — prompt de la sesión principal a `revisor-calidad`, parte 3 (figuras comunes), 2026-12-01

## Prompt

Revisa la calidad del código de la parte 3 de JO-10 (figuras comunes de M2) en `dev/jose` (cambios sin commit). Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. No modifiques
archivos.

Archivos: `src/viz/figs_m2.py` (funciones nuevas `agrupar_capas`, `figura_arquitectura`, `figura_curvas`, `figura_busqueda`,
`f1_por_semilla`, `figura_cajas`, `generar_modelos`, cambios en `generar()` y `__main__`) y `tests/test_figuras_modelos_m2.py`.
Compara con el patrón de `src/viz/figs_m3.py`.

Evalúa legibilidad, nombres, duplicación (con figs_m3 y dentro de figs_m2), pruebas (¿pueden fallar?, casos borde, tiempo),
que `generar()` no cambie el comportamiento de las llamadas existentes, y que nada reescriba PNG versionadas de otros módulos.

Reporte: APROBADO o CAMBIOS, hallazgos numerados (bloqueante / no bloqueante) con archivo:línea y corrección propuesta.
