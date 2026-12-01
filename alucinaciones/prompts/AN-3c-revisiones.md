# AN-3c — prompts literales de la segunda vuelta, 2026-11-29

## Al `auditor-fugas` (mismo agente)
Segunda vuelta de AN-3, corta: revisa `git diff c769bf4 -- src configs tests` (correcciones de `alucinaciones/prompts/AN-3b.md`). (1) Tus hallazgos 12, 14,
15, 17 y la observación de la semilla de lotes: ¿cerrados? Repite los `--set` hostiles y la tabla de hilos (1, 4 y 8, puestos por fuera) con
MLP, GRU y LSTM de 2 capas. (2) `hilos_fijos` restaura el número anterior: ¿queda algún camino de entrenamiento o pronóstico fuera de él? (3) El
implementador cambió `lr` de 0,03 a 0,01 en `CFG_RED_CURVA` porque con el nuevo orden de lotes la tramposa elegía la misma época: ¿la prueba sigue
siendo evidencia válida de R9? ¿qué tan frágil es? (prueba 5 semillas; si es frágil, propón una versión robusta, no la edites). (4) Repite las
mutaciones 12, 21, 33 y 36. Solo lectura, salvo scripts y salidas en `alucinaciones/evidencias/AN-3/` con prefijo `auditor_6`. Sin commits, sin suite
completa, sin comandos que esperen teclado, y termina sin procesos en segundo plano.

## Al `revisor-calidad` (nuevo)
Segunda vuelta de AN-3, solo lectura: lee `alucinaciones/prompts/AN-3-revisor-calidad.md` (lista de chequeo) y `alucinaciones/prompts/AN-3b.md` (lo pedido) y
revisa `git diff c769bf4 -- src configs tests`. ¿Los puntos 4, 5, 6 y 7 de AN-3b quedaron hechos? ¿Quedó algún bloqueante? `_sha256` solo la usa
`main` y no es hallazgo. Mide con `ast` funciones > 40 líneas, tipos en las firmas de `src/` y docstrings. Prohibido `cat > archivo`, escribir en /tmp o
usar comandos que esperen teclado; no corras pruebas. Salida breve: hallazgos (bloqueante / menor) con archivo:línea; APROBADO o RECHAZADO.
