# AN-6g — F12: declarar las combinaciones de calendario no vistas en train (2026-12-01; implementador)

El orquestador comprobó (`alucinaciones/evidencias/AN-6/combinaciones_calendario{.py,_salida.txt}`) que apagar UNA entrada crea días con combinaciones de
calendario que no existen en train: con «sin vacaciones», 22 de 28 días (5 de 21 en Cali→Bogotá): fin de año sin vacaciones. Hay que declararlo.
Archivos: `src/m1_demanda/sensibilidad_red.py`, `tests/test_sensibilidad_red_m1.py`, `results/data/m1/sensibilidad_red.json`, `src/viz/figs_m1_redes.py` (solo F12),
`tests/test_figs_m1_redes.py`, `docs/aportes/figuras_m1_redes.md` (bloque F12) y su PNG. Prueba primero.
1. JSON: en cada escenario, `dias_fuera_de_train: {ruta: int}` = días del horizonte CAMBIADOS por el escenario (la entrada valía 1 en la base) cuya combinación de
   las seis binarias que recibe la red (las de `COLUMNAS_CALENDARIO` + vacaciones del municipio, sin el día de la semana) no aparece ningún día de
   `inicio_entrenamiento … fin_entrenamiento` (de la partición) para ese municipio. Nulos de vacaciones = 0, como en `ventanas.py`. Todo lo demás del JSON queda igual (compruébalo). Pruebas
   con datos falsos (0, alguno y mutación: usar todo el calendario como «train» debe fallar) y con los reales (los números de la evidencia).
2. Figura: el pie dice, para los escenarios activos con algún día fuera de train, «en X de Y días (mínimo y máximo entre rutas) la combinación no existe en el entrenamiento: ahí la
   red extrapola». Leído del JSON. Prueba.
3. Pies (docs/aportes): la frase de lectura de F12 no puede apoyarse solo en «sin vacaciones»: di la cifra CON la advertencia, y usa además «sin fin de año» (que no extrapola).
Regenera el JSON y SOLO la figura F12 y las dos de arquitectura (el pie cambió) con `generar()`; mira esas tres PNG con Read. Corre las dos suites. Sin commit; sin `pgrep` ni shells en
segundo plano. Informa con las cifras reales.
