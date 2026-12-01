# AN-5e — prompt literal del orquestador (Opus 5.5) al `revisor-calidad` (2.ª vuelta), 2026-11-30

Segunda vuelta de calidad de **AN-5**, rama `dev/andres`, último commit. Mismas «Reglas comunes» de `alucinaciones/prompts/AN-5c-revisiones.md` (solo lectura, nunca la prueba real, ejecutar antes de afirmar). Lee `alucinaciones/prompts/AN-5d.md`: qué se corrigió y qué decidió el orquestador
no aplicar, con motivo (no lo repitas salvo evidencia nueva de que causa un error). Comprueba las 11 correcciones punto por punto y busca problemas NUEVOS en el código cambiado: borrado en `limpiar_demo` con enlaces, comparación de la config oficial, huellas comunes, mensajes, notas de `summary.json`
(que ninguna frase afirme algo que el código no mide), pruebas que no pueden fallar. Ejecuta `pytest tests/test_experimento_m1.py`. Entrega: APROBADO o RECHAZADO; bloqueantes y menores con archivo:línea y la salida que los demuestra.
