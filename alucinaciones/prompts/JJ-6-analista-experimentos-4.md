# JJ-6 — 4.º prompt literal del orquestador (Opus 5.5) al analista-experimentos (Sonnet), 2026-11-29

Últimas correcciones de JJ-6 (2.ª pasada del verificador-matematico: APROBADO CON OBSERVACIONES). Mismas reglas de siempre (sin
commits; `.venv\Scripts\python`; un solo proceso con torch y nada en paralelo; prueba primero; sin tocar `run.py`, `src/comun/`,
`app/`, `exportar.py`, el blog ni `docs/`). Solo esto:

1. **Predictivo de las conversiones incrementales (campaña).** Hoy supone dos posteriores independientes, pero los 66 usuarios del
   grupo objetivo están DENTRO de los 326 de la tasa base (sus 13 aciertos están entre los 57). Modela el anidamiento: p₁ ~ Beta de
   Jeffreys con (13, 66) y p_resto ~ Beta de Jeffreys con (57 − 13, 326 − 66), independientes; p₀ = (66·p₁ + 260·p_resto)/326;
   conversiones del grupo objetivo ~ Bin(200, p₁) y del grupo al azar ~ Bin(200, p₀), y la diferencia (genera los números desde
   los conteos, no a mano). El verificador obtuvo ≈ [−17; +29] (sd 11,6) para las incrementales y ≈ [−11; +23] para el valor
   esperado de la diferencia: compáralo. Los predictivos del grupo objetivo y del grupo al azar por separado no cambian (o
   explícalo si cambian). Declara en la `nota` que los grupos están anidados y que un grupo al azar real de 200 de los 999
   compartiría unos 40 usuarios con el objetivo (efecto de segundo orden no modelado). Actualiza la figura si muestra el predictivo
   de las incrementales.
2. **Holgura 1,0 en «algún lugar sobre la holgura».** Como las cuotas recomendadas y las observadas suman 1, el mayor cociente es ≥ 1
   siempre (= 1 solo si los repartos son idénticos): `fraccion_semillas_algun_lugar_sobre_la_holgura` con holgura 1,0 vale 1 por
   construcción. Decláralo en la `nota` de `concentracion.json` (y donde se escriba esa fracción, p. ej. un campo
   `por_construccion` para la holgura 1,0) para que nadie lo lea como hallazgo. No cambies las cifras.
3. **Acierto por lugar condicionado, ICs.** En `acierto_por_lugar_k3_esperado_total_independencia`, agrega por modelo un IC 95 %
   bootstrap por usuarios (semilla declarada en la config) de observado − esperado (el verificador obtuvo para la red
   [−0,0098; +0,0091], MF [−0,010; +0,015], aleatorio [−0,007; +0,007]). Y en `_explicar_k3` (texto `resultado` de H-M3-8 que se
   copia a `eda/hipotesis.json`), compara cada celda con `esperado_condicional_independencia` además de con la línea base
   incondicional (0,488).

Luego, en serie: pruebas en rojo → código → verde; `run.py m3 --config configs/m3/negocio.yaml` (las cifras ya existentes no deben
cambiar salvo el predictivo de las incrementales y los textos de nota/resultado: compara con una copia previa y lista cada clave
que cambie); `run.py figures` (revierte las figuras ajenas que cambien solo por el entorno);
`pytest -q tests/test_negocio_m3.py tests/test_fuga_m3.py -m "not lento"`; la prueba lenta de determinismo de
`test_negocio_m3.py`. Informe corto: cambios, salidas reales y las cifras nuevas.
