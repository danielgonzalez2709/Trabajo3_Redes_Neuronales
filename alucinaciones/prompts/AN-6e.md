# AN-6e — segunda ronda de correcciones al implementador (2026-12-01)

Archivos permitidos: `src/viz/figs_m1_redes.py`, `tests/test_figs_m1_redes.py`, `docs/aportes/figuras_m1_redes.md`, `src/m1_demanda/sensibilidad_red.py`,
`tests/test_sensibilidad_red_m1.py` y las PNG `m1_redes_*`. `results/data/m1/sensibilidad_red.json` debe quedar idéntico byte a byte. Prueba primero.

Bloqueantes
1. **F3, flechas:** dentro de cada grupo (`codificador.*`, `decodificador.*`) dibuja flechas entre capas consecutivas en el orden del JSON; la caja de entrada del
   decodificador entra por la PRIMERA capa del grupo; `mu` y `cuantiles` salen de la ÚLTIMA (`decodificador.salida`: z_0 → mu, z_1..z_4 → cuantiles,
   `redes.py` forward), no de `activacion`/`dropout`. En la flecha del codificador recurrente di «contexto: estado del último día» (solo si es recurrente;
   `CodificadorRecurrente.forward` usa `estados[:, -1]`). Pruebas: geometría de las flechas (extremos en la caja correcta) que fallen con la versión actual.
2. `_comprobar_parametros` está dos veces: deja una.
3. Docstring de `generar`: «No se llama desde `run.py figures`» es FALSO (`src/comun/cli.py:_figures` importa y llama a todos los `figs_*`). Corrige.
4. `test_sensibilidad_red_m1.py` l. 367-369: `match="no reproduce pred_test"` (o el texto real) y una aserción que compruebe algo.
5. `n_val` del pie de F4: prueba que lo cambie en el falso y vea cambiar el texto (hoy un 378 fijo sobrevive).

Recomendados que se aplican
6. Eje y de F4: sin búsqueda recursiva `_buscar`; el peso del pinball no está en los JSON oficiales: rótulo «+ pinball ponderada» directo; la familia, por ruta
   explícita de `hpo_ensayos.json`.
7. `fig_error_horizonte`: no uses `h` del bucle fuera de él; condición explícita en lugar de `cortes or …`.
8. `fig_arquitectura`: partir en disposición y dibujo; constantes con nombre; sin lambda con noqa.
9. Duplicación: un `_asa_real()`, una sola lectura de `semillas/<modelo>_seed0.json` en F1, un ayudante de rejilla de paneles.
10. Literales del pie en frases completas, no partidas a media palabra. `medias_pinball` fuera del bucle de métricas. Sin reasignar `pred, ref` en generador.
11. F5: ensayo no completado SIN valor: sin número inventado en el eje (p. ej. marca en el borde inferior con `transform` mezclado y constante nombrada, explicado en la
    leyenda); ejercítalo en la prueba.
12. Pruebas: quita el `skip` por falta de `sensibilidad_red.json`; `_real_listo` con motivo claro; valores 280 y «red_gru» derivados de la partición y de
    `mejor_red.json`; cierra las figuras (`plt.close("all")`) en la fixture; variable `l` → `linea`.
13. `sensibilidad_red.py`: diccionario explícito de huellas (l. 105); comprueba explícitamente que el orden de rutas del tensor es el de `pronosticar()`; el docstring
    aclara «determinista en la misma máquina y versión de torch (la versión queda en `evidencia`)»; la prueba `"tiempo" not in texto` compara claves, no
    subcadenas. `test_perturbar_el_pasado_si_cambia_el_pronostico`: refuérzala o quítala.
14. Líneas ≤ 130 caracteres (contadas en caracteres, no bytes) en los cuatro archivos de código.

No se aplica (decidido): partir el módulo en varios, cambiar `experimento.py`, mover `calendario_juguete`.

Regenera con `generar()`, mira con Read las PNG que cambien (al menos las dos de arquitectura), ejecuta `tests/test_figs_m1_*.py`, `tests/test_sensibilidad_red_m1.py`.
Sin commit. Informa punto por punto, con `git diff --stat`.
