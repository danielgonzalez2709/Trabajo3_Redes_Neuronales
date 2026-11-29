# AN-1 — prompt literal al `auditor-fugas` (Opus), 2026-11-28

Auditoría adversarial de AN-1 (rama `dev/andres`; sin commits; Python: `.venv/bin/python`; sin internet). Lee: `docs/spec/SPEC.md` §0.9,
§5.1–§5.3, `docs/spec/partes/andres.md` §3.0–§3.2, `docs/investigacion/DA-3_auditoria_fugas.md`, `src/m1_demanda/{evaluacion,referencia}.py`,
`configs/m1/evaluacion.yaml`, `tests/test_{evaluacion,fuga}_m1.py`. Intenta ROMPERLO, por tu cuenta:
1. ¿Algún camino hace que un dato > origen cambie un pronóstico, o que un dato evaluado cambie una escala o una métrica? (modelos de Camila con
   datos reales; origen = cada uno de los 40; `fin` = fin_busqueda y fin_entrenamiento; NaN, ceros, filas añadidas o reordenadas).
2. ¿Escapa algún modelo tramposo a `test_fuga_m1.py`? Escribe tramposos NUEVOS (p. ej. que use la forma, el máximo o la longitud de la serie,
   el NaN futuro, datos entre origen y fin_entrenamiento en validación, variables del calendario no conocibles, estado entre llamadas).
3. Partición: ¿algún objetivo de búsqueda/validación/prueba se cruza? ¿temporada alta (fin de año) en prueba? ¿A2 se puede saltar (validación
   evaluada con escala de prueba, prueba con escala de búsqueda)?
4. Regla 3 (`inicio_entrenamiento`) y regla 0.9 con `*_conocible_desde`: ¿qué queda a cargo de cada modelo y está probado?
5. ¿Las pruebas fallan de verdad si se introduce la fuga (mutación en copia temporal)?
Puedes AGREGAR pruebas solo a `tests/test_fuga_m1.py` (que queden en verde, rápidas); no edites nada más. Guarda scripts y salidas en
`alucinaciones/evidencias/AN-1/`. Salida: tabla riesgo | evidencia | veredicto | corrección; bloqueante o no; CANDIDATO A HALLAZGO solo con
evidencia; y una lista breve de lo que AN-3 debe cumplir.
