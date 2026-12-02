# AN-6c — correcciones del orquestador al implementador de AN-6a (2026-12-01)

Revisé las 13 figuras y los pies. Corrige (prueba primero cuando se pueda comprobar); mismos archivos y reglas de AN-6a.

1. **Orden de rutas:** F1 decidido «en el orden de `ruta_id`»: usa `sorted(ruta_id)` en todas las figuras con un panel o caja por ruta
   (F1, F1b, F7, F12; leyenda de F11). Prueba.
2. **F1, texto alternativo (F10) FALSO:** «el P95 queda por encima de lo observado»: en Bogotá→Sogamoso la demanda real supera el P95 varios días. Reescríbelo con lo que de verdad se ve.
3. **F1, pie:** la figura es de la semilla 0, pero el pie da la cobertura media de 30 semillas. Di la de la semilla 0 (`semillas/<modelo>_seed0.json`:
   `metricas.TODAS.cobertura_q0.9/q0.95`), luego la media de 30, y la ruta con menor cobertura del P90 en la semilla 0 con su valor (leído de `por_ruta`;
   hoy Bogotá→Sogamoso ≈ 0,723): «en conjunto altos y anchos, pero…». Igual en la frase de lectura. Prueba que falla si se cambia cada cifra en el falso.
4. **F2:** todos los orígenes caen en el mismo día de la semana (calcúlalo de `particion.json`; si no fuera así, no lo digas): el pie dice que h y día de la
   semana van juntos y que por eso la oscilación de periodo 7 no es efecto del horizonte por sí solo. También en la frase de lectura.
5. **F3 no es un diagrama:** el Anexo exige «Diagrama de la arquitectura». Dibuja el flujo con flechas, agrupando las capas del JSON por prefijo:
   `pasado` → `codificador.*` → contexto; `ruta` → `embedding`; [contexto, embedding, `escala` (log estandarizado), `calendario`, h/30] → `decodificador.*` → `mu` y
   `cuantiles`; `ruta` → `theta_ruta` → `k`. Las conexiones salen del docstring y de `RedDemanda._entradas_decodificador` de `src/m1_demanda/redes.py` (cítalo en un
   comentario; no lo importes); capas, formas, activaciones, parámetros y total, del JSON. Cada capa conserva tipo, forma de salida y parámetros; si aparece
   una capa con prefijo desconocido, ValueError (que no desaparezca). Quita «no es un diagrama de conexiones». Sin espacios vacíos grandes.
   En la capa recurrente, di el número de capas (`config_modelo.capas`).
6. **F6, título del panel 2:** las cifras son medias de las semillas y no todas las semillas de la MLP quedan por encima: di «media» explícitamente y cuántas de las 30 semillas
   de cada red quedan por encima de la regresión (contadas de los datos; si la media de una red quedara por debajo, el texto debe cambiar: pruébalo).
7. **F12:** signo menos «−», no guion; diferencia redondeada al entero más cercano igual en figura y pies.
8. **F13:** miles con espacio («1 228,6»), como en los pies.
9. **F1b:** quita del pie «summary.json trae los totales de 30 semillas».
10. **F7:** la marca de la regresión pisa su texto en la leyenda; el pie explica caja, bigotes y puntos sueltos.
11. **Huecos:** en F1, F1b, F4, F5, F12 y F13 hay mucho espacio vacío entre el título/leyenda y los paneles: redúcelo sin solapar.
12. **Artículos:** «de la GRU» / «de la MLP» (un mapa por modelo con respaldo genérico), no «de GRU»; en los pies «la MLP», no «el MLP».
13. **F5:** títulos «Familia MLP» / «Familia secuencial (GRU y LSTM)» sin escribir a mano cuál ganó; separa el rótulo del eje x de la leyenda; haz visible
    el cuadrado bajo la estrella (p. ej. estrella más pequeña o corrida de capa).
14. **Pies (docs/aportes):** la cabecera dice «no de run.py figures»: `run.py figures` SÍ llama a `generar()` de todo `src/viz/figs_*.py` (`src/comun/cli.py:_figures`); la
    razón de no usarlo es que reescribe las figuras de otros. Corrige la cabecera. Quita «fijar un número de épocas para todas no tendría sentido» (opinión sin
    prueba): di solo el rango.
15. **Prueba débil:** la mutación «ensayo fallido borrado» no estaba bien probada (F5): refuérzala contando los puntos dibujados (todos los ensayos, también los no
    completados) y comprueba que la mutación la hace fallar. Además, la versión de `semillas` incompleta (29 de 30) debe dar ValueError.

Regenera solo con `generar()`, mira CADA PNG de nuevo con Read, corre `tests/test_figs_m1_redes.py` y `tests/test_figs_m1_{datos,operacion}.py`, sin commit. Informa punto por punto.
