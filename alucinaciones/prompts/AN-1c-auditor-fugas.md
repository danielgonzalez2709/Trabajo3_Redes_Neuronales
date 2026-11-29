# AN-1c — prompt literal al `auditor-fugas` (Opus), 2026-11-29

Reauditoría CORTA del cambio `modelo.fin` (tu fila 8; núcleo §5.3 regla 6) en `src/m1_demanda/evaluacion.py` y `tests/`. Sin editar nada del
repositorio salvo `alucinaciones/evidencias/AN-1/` (agrega `ataque_7_fin.py` y `salida_7.txt`, que digan el commit con el que corren).
1. Repite tu caso: regresión con fin = 2023-12-31 sobre los 40 orígenes → ¿error? 2. Intenta saltarte la regla (tipos raros, zona horaria, `fin`
como propiedad que cambia, subclase de date, fases mezcladas, lista vacía, `fin` mentiroso, cambio durante `pronosticar`). 3. Mutación que faltó:
«`fin` ausente aceptado». 4. ¿`metricas` sigue cerrando tus filas 6 y 7? 5. Di qué queda abierto para AN-3/AN-4 y si algo BLOQUEA. No corras
las mutaciones pesadas otra vez. Tabla breve; CANDIDATO A HALLAZGO solo con evidencia.
