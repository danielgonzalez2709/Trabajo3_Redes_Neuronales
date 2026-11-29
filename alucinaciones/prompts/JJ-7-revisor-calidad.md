# JJ-7 — prompt del orquestador (Opus 5.5) al revisor-calidad (Haiku), 2026-11-28

Revisa la calidad del código de la tarea JJ-7 del Trabajo 3 (M3, Juan José; repositorio
`C:\Repositorios\Trabajo3_Redes_Neuronales`), ya revisada contra el Spec. Solo lees y ejecutas; NO edites nada. Usa
`.venv\Scripts\python`.

Archivos: `src/m3_recomendacion/exportar.py` (exporta el recomendador de dos torres ya entrenado a
`app/public/model/m3/*.json` y `results/data/m3/embeddings_2d.json`; lo llama `run.py export` con `main(None)`),
`tests/test_export_m3.py` y la sección de exportación de `src/m3_recomendacion/README.md`.

Criterios: legibilidad y estructura (funciones cortas con un propósito, nombres en español coherentes con `red.py` y
`contenido.py`), que se pueda explicar y modificar en la sustentación (docstring con el flujo), pruebas (¿prueban lo que dicen?,
¿algún assert débil o tautológico?, ¿la réplica de los validadores de `app/lib/contratos.ts` es fiel?, ¿fixtures que exportan
una sola vez?, ¿tiempos razonables con `-m "not lento"`?), eficiencia (nada cuadrático innecesario sobre 999 × 1 000),
determinismo (dos exportaciones → mismos bytes; sin tocar el azar global de forma persistente), manejo de errores (mensajes
claros si falta `red.pt` o si el modelo no corresponde a la partición), duplicación con `red.py` o con
`scripts/generar_juguetes_app.py` que convenga señalar. Corre `.venv\Scripts\python -m pytest -q tests/test_export_m3.py` y
reporta el tiempo.

Formato: veredicto APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO; hallazgos numerados con archivo:línea, gravedad
(bloqueante / recomendado / menor) y la corrección sugerida en una línea.

Contexto adicional del orquestador (antes de enviar): (1) el revisor-spec aprobó con observaciones y el orquestador corrigió el
bloque `if __name__ == "__main__"` de `exportar.py` (ahora `main(sys.argv[1:])`; `main(None)` sigue sin leer `sys.argv`); (2) el
auditor-fugas agregó 14 pruebas `test_fuga_*` al final de `tests/test_export_m3.py` (SIN FUGA) y el orquestador marcó `lento`
dos de ellas que exigen igualdad exacta con artefactos producidos en Windows (bytes de lo versionado y `torch.equal` al
reentrenar la semilla 0), porque la CI corre en ubuntu-latest con `-m "not lento"`. Revisa también esas pruebas nuevas
(incluido el `sys.addaudithook` que no se puede quitar) y si queda alguna otra prueba del conjunto rápido que pueda fallar en
Linux por depender de bits exactos de Windows.

---

## 2.ª vuelta (mensaje del orquestador al mismo revisor-calidad, 2026-11-28)

El orquestador aplicó 3 de tus hallazgos; revisa SOLO esto, sin editar nada: (1) n.º 1: `exportar.torre` y `exportar.puntuar`
lanzan `ValueError` si la dimensión no coincide, con la prueba nueva `test_torre_y_puntuar_rechazan_dimensiones_que_no_coinciden`
(escrita primero; falló y luego pasó); (2) n.º 6: `test_identidad_del_modelo_exportado_d20` marcada `lento` con comentario; (3)
n.º 8: `test_exportar_no_toca_el_estado_global_del_azar` compara el estado completo (incluida la posición, tras un sorteo) y
restaura el estado global en `finally`. La n.º 7 (tolerancia 1e-6) no se cambia: el umbral ≤ 1e-6 lo fijó Juan José y la
diferencia medida es 6,2e-8. El resto (2–5, 9–20) queda como pendiente no bloqueante para Juan José. Corre
`.venv\Scripts\python -m pytest -q tests/test_export_m3.py -m "not lento"` y da veredicto corto.
