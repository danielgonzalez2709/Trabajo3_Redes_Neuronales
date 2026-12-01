# Ficha de sustentación de Camila — M1 (CA-1 a CA-10)

Preparada el 2026-12-01 (tutor-sustentacion, CA-9d). Lee antes `CA-9_notebooks_m1.md` (notebooks 01 y 03) y el blog 05.
Fuentes: `src/m1_demanda/{calendario,operacion,negocio,referencia,veredictos,exportar}.py`, `configs/m1/{operacion,negocio,veredictos}.yaml`,
`results/data/m1/{negocio,operacion,eda}/`, `results/data/m1/summary.json`, `blog/secciones/05-m1-operacion.md`.

Cómo se verificó la sección 3: se corrió solo `.venv/bin/python -m src.m1_demanda.negocio --config configs/m1/negocio.yaml --set salida.carpeta=<scratchpad>/x ...`
(0,3 s por corrida, nada escrito en `results/`). La corrida base (sin cambios) reproduce `results/data/m1/negocio/resumen.json` JSON a JSON (igual).
Lo que NO se verificó queda marcado «predicción no verificada».

Cifras base (variante q0,9, origen 2023-12-01, GRU semilla 0): 284 vehículos y 1 255 conductores (nómina diaria; suma de máximos de los 3 corredores);
con pronóstico puntual 214 y 940. Adicionales de temporada alta frente a semana normal: 47 vehículos, 217 conductores (nómina diaria), 157 (N\* semanal) con q0,9;
34 / 153 / 129 con el punto (`results/data/m1/negocio/resumen.json`, `adicionales`).

---

## 1. Fichas por bloque

### CA-1 Calendario (`src/m1_demanda/calendario.py`, `construir_calendario` línea 137)
- **Qué hace.** Escribe `data/processed/m1/calendario.parquet`, una fila por fecha 2021-01-01..2024-12-31 con `festivo`, `puente`, `semana_santa`, `jueves_viernes_santo`,
  `vacaciones_escolares_<DIVIPOLA>` (5 ciudades), `fin_de_anio` y, por cada columna de vacaciones, `<col>_conocible_desde`.
- **Por qué así.** Regla 0.9: todo debe ser conocible 30 días antes. Festivos por Ley 51 de 1983 (anterior al periodo, siempre conocibles); vacaciones con la fecha de expedición del acto que las fija
  (`_conocible_desde`); un modelo anula la variable si origen < conocible_desde (`referencia.py`, regla 0.9).
- **Qué supone.** `puente` es supuesto del equipo (sábado, domingo y lunes festivo, o viernes a domingo si el festivo cae en viernes). `fin_de_anio` = 10-dic a 15-ene (Res. 264/2020, art. 8; cambió el 27-nov desde 15-dic).
  Los desfases de Corpus Christi (Pascua+60) y Sagrado Corazón (Pascua+68) tienen `TODO(cita)` (docstring del módulo).
- **Qué no hace.** No imputa vacaciones donde ningún acto cubre (queda nulo); no usa internet; no incluye eventos locales (ferias, partidos).

### CA-2 Normativa y `configs/m1/operacion.yaml`
- **Qué hace.** Fija cada parámetro operativo con `{unidad, fuente | supuesto: true, nota}`. Verificado en `docs/investigacion/CA-2_verificacion.md` (consulta del 26-nov).
- **Por qué así.** Solo lo oficial lleva fuente: jornada 8 h/día y 42 h/semana (Ley 2466/2025 art. 11; Ley 2101/2021 art. 3), segundo conductor si el recorrido > 8 h (Res. 315/2013 art. 6),
  grupos de capacidad (Decreto 1079/2015, arts. 2.2.1.4.7.3–4), días de descanso 5 a 6 días de trabajo (Ley 2466).
- **Qué supone (sin fuente oficial, `supuesto: true`).** Ocupación objetivo 0,61 (calibrada, no norma), horas de operación 18 h, tiempos de ciclo 22 / 9 / 3,5 h y de recorrido 10 / 4 / 1,5 h
  (`TODO(dato-faltante)`), jornada efectiva 7 h, ausentismo 0,09 (orden de magnitud de un único dato no representativo, 9,18 %), costos 1,0 y 1,0 (relativos).
- **Qué no hace.** No hay norma de horas de conducción (no se halló; el tope de 10 h del Decreto 1393/1970 no se usa porque su vigencia no se verificó). Una ausencia buscada no es prueba de inexistencia.

### CA-3 `dimensionar()` y conductores (`src/m1_demanda/operacion.py`)
- **Qué hace.** Convierte demanda diaria por ruta en despachos, vehículos y conductores, ecuaciones (1)–(5b) (encabezado del módulo, líneas 1–46; `dimensionar` línea 261).
  - (1) cap_ef = Σ π·cap por clase, línea 84. (2) despachos = ⌈f·D/(cap_ef·ρ_r)⌉ con ρ_r = min(1, ρ·m_r), líneas 92 y 97.
  - (3) v = H/T_ciclo (sin piso), línea 102. (4) vehículos = ⌈max(desp_ida, desp_regreso)/v⌉, línea 107.
  - (5a) k = max(k_norma, ⌈t/J_ef⌉) línea 118; P = 2·max(desp) línea 123; L = ⌊J_ef/(t/k)⌋ línea 128; C_serv = ⌈k·P/L⌉ línea 138.
  - (5b) nómina diaria = ⌈C_serv/(1−a)·7/(7−s)⌉ línea 143; N\* semanal línea 148 (McNaughton: max entre el pico diario y la suma de la semana dividida entre 7−s).
- **Por qué así.** Un vehículo que sale vuelve como despacho del regreso: la flota del corredor es el sentido más cargado, no la suma. Los pasajeros de tránsito no generan despacho de origen: f(r).
  El ρ·m_r corrige que las rutas viajan más o menos llenas que el promedio ponderado ρ\* = 0,6063; m_r va de 0,46 (11001-15759) a 1,35 (52001-52356) (`results/data/m1/operacion/resumen.json`, `calibracion`).
- **Qué supone.** Todo se calibra solo con train (ventana nov-dic 2022); el relevo a bordo no consume jornada; la hora de pausa (8 h − 7 h) no es tiempo a disposición; ciclo y recorrido iguales en los dos sentidos.
- **Qué no hace.** No optimiza costos; no modela turnos reales ni rotación de conductores; la demanda no entra con incertidumbre (la incertidumbre entra solo por el cuantil que se escoge).

### CA-4 y CA-10 Descriptivo e hipótesis (`results/data/m1/eda/{hipotesis,veredictos}.json`; regla en `src/m1_demanda/veredictos.py` líneas 1–40)
- **Qué hace.** 10 hipótesis H-M1-1..10 con (a) evidencia descriptiva y (b) evidencia de modelado (signo del coeficiente en `regresion_calendario` ajustada solo con train).
  Veredicto: (a) cumple y (b) apoya o no aplica = confirmada; (a) cumple y (b) mixta = no concluyente; (a) mixta = no concluyente; (a) no cumple y (b) no apoya = refutada.
- **Veredictos actuales:** confirmadas H-M1-3, 5, 7, 8, 9, 10; no concluyentes H-M1-1, 2, 4; refutada H-M1-6.
  - H-M1-1 (día de la semana): no concluyente, razón máx/mín por ruta de 1,16 a 1,52; dos rutas (Bogotá–Cali y su regreso) quedan bajo el umbral 1,2.
  - H-M1-2 (festivos y puentes): no concluyente; el coeficiente de `festivo` contradice el signo esperado en las 6 rutas (negativo), `puente` lo apoya en las 6.
  - H-M1-3 (vacaciones): confirmada; razones 1,05 a 1,27, coeficientes positivos en las 6.
  - H-M1-6 (crece todos los años en todas las rutas): refutada; falla en 3 rutas en 2023 (11001-76001 −11,2 %, 52001-52356 −0,5 %, 76001-11001 −4,7 %). Es universal: basta que falle una.
  - H-M1-8 (cambio de régimen del tránsito de Bogotá→Sogamoso): tránsito/día 1 352 a 2 735 (razón 2,02), origen 1 020 a 1 048 (1,03).
- **Qué supone.** Umbrales de `configs/m1/veredictos.yaml` [DECIDIDO, Camila, 1-dic]: «claramente mayor que 1» = 1,2; «cercana a 1» = ±0,10; «MICROBUS = 0» = < 0,05 %. El resto de la regla fue [PROPUESTO por la orquestadora] y revisado por Camila.
- **Qué no hace.** Los coeficientes son efectos parciales sobre log1p sin error estándar válido; los datos de prueba solo entran como contexto rotulado, no cambian el veredicto. `run.py m1-eda` devuelve todo a «pendiente» y hay que volver a correr `veredictos`.

### CA-5 Referencias (`src/m1_demanda/referencia.py`; `results/data/m1/summary.json`)
- **Qué hace.** Dos pronosticadores: ingenuo estacional (valor del mismo día de la semana en la última semana con dato; cuantiles de sus errores de train por ruta y tramo de horizonte) y
  `regresion_calendario` (Ridge por ruta, log1p, alpha fijo, h como variable; cuantiles con residuos de train).
- **Cifras (MASE de prueba, media de 30 semillas para las redes).** Ingenuo 1,357; regresión 1,099; GRU 1,057 ± 0,045; MLP 1,056 (cálculo propio sobre `summary.json`, `TODAS.mase.media`).
  Mejor red elegida por la MASE de validación: GRU 1,065 frente a MLP 1,104 (`results/data/m1/mejor_red.json`).
- **Qué supone / limita.** Los residuos de train son «de ajuste», así que los cuantiles de la regresión son algo estrechos. El ingenuo tiene el mismo problema con el cambio de régimen de 11001-15759.
  MASE = MAE / media |y_t − y_{t−7}| de train; la referencia bibliográfica sigue como `TODO(cita)` (`evaluacion.py` línea 251).

### CA-6 Negocio 1, 2 y 4 (`src/m1_demanda/negocio.py`; `results/data/m1/negocio/resumen.json`; blog 05)
- **Qué hace.** Origen 2023-12-01, h = 1..30, con la GRU semilla 0 (`mejor_red.json`), variante principal q0,9. Flota y conductores por día (preguntas 1 y 2), sensibilidad ±10 % de la demanda y de cada parámetro,
  y temporada alta (10 a 31 dic.) frente a semana normal (20 a 26 nov., pronosticada desde su propio origen 2023-11-17). Adicional = máximo diario en alta − máximo diario en normal; TOTAL = suma de corredores.
- **Por qué así.** El horizonte de diciembre no contiene ninguna semana normal (4 al 9 hay vacaciones y festivo), por eso la normal viene de noviembre.
- **Qué supone.** «Flota con q0,9 de cada día» no es una flota con 90 % de confianza (los cuantiles de días distintos no se suman). Costos relativos 1,0/1,0. Recomendación de flota cualitativa (propia / arrendada / convenio), sin pesos.
- **Qué no hace.** No optimiza costos; no cuantifica pasajeros que suben en la vía ni la demanda perdida por falta de oferta; no mide la incertidumbre de la flota.

### CA-7 Figuras (`blog/docs/figures/m1/`, generadas por `src/viz/figs_m1_operacion.py` y EDA)
- 18 PNG: series, perfiles semanal y mensual, tendencia, tránsito, descomposición por ruta, clases, flota del ejemplo, flota a 30 días (`m1_flota_conductores_30d.png`), sensibilidad (`m1_sensibilidad_flota.png`) y las dos del valor del pronóstico.
- Cada figura sale del CSV/JSON citado en su pie. Si el profesor pide cambiar algo, el cambio se hace en el módulo y no en la imagen.

### CA-8 Exportación (`src/m1_demanda/exportar.py`; `app/public/model/m1/operacion.json`)
- **Qué hace.** Escribe `operacion.json` con parámetros (valor, unidad, fuente|supuesto), controles de la demo (obligatorios `globales.ocupacion_objetivo`, rango 0,3 a 1,0, y `globales.cuantil`, opciones 0,5/0,75/0,9/0,95)
  y 18 casos de paridad entrada→salida de `dimensionar()` (`casos_paridad`, línea 156 de `exportar.py`).
- **Por qué así.** La app calcula con TypeScript y debe dar lo mismo que Python; los casos de paridad lo prueban. El regreso va en `parametros` con prefijo `regreso.` (convención no declarada en el contrato).
- **Qué supone.** El archivo versionado tiene `juguete: false`. `app/lib/dimensionar.ts` fue la fórmula de juguete; confirmar con Daniel que ya se sirve el real (predicción no verificada: no se ejecutó la app).
- **Qué no hace.** No reentrena nada; el contrato `CasoOperacion` no define `regreso.`.

### CA-9 Notebooks 01 y 03
Ver `docs/sustentacion/CA-9_notebooks_m1.md`. Resumen: capa delgada sobre `src/` (`notebooks_m1.py`); el nb 03 usa demanda de EJEMPLO (dic-2022 observado), no pronóstico, así que `cuantil` no actúa ahí.

---

## 2. Veinticinco preguntas probables

Formato: pregunta; respuesta corta; cifra y archivo.

1. **¿Cuántos vehículos adicionales se requieren en temporada alta y por qué?** 47 con q0,9 (284 frente a 237 de la semana normal; +19,8 %) y 34 con el punto. Casi todo en los corredores largos
   (Bogotá–Sogamoso 22, Bogotá–Cali 24, Pasto–Ipiales 1) porque la demanda de fin de año sube más ahí y se dimensiona con el día pico. `negocio/resumen.json`, `adicionales`; blog 05, tabla `m1-adicionales`.
2. **¿Cuántos conductores adicionales?** 217 de nómina diaria (157 de nómina semanal N\*) con q0,9; 153 y 129 con el punto. La nómina diaria supone que el día pico se repite los 7 días; N\* es la mínima factible en la semana. Mismo archivo.
3. **¿Propia, arrendada o convenio?** Cualitativo, sin pesos: base de 237 vehículos con flota propia o vinculada (hasta la capacidad máxima fijada a la empresa, dato que no se tiene); refuerzo de 22 días en los corredores largos con
   arrendada (servicio especial en alta demanda, art. 2.2.1.6.3.5 Decreto 1079); convenio solo para un patrón estable en ruta completa (hasta 2 años). Pasto–Ipiales sin refuerzo. Blog 05, «Recomendación».
4. **¿Por qué no dan costos en pesos?** No hay fuente oficial de costo de vehículo-día, alquiler o convenio (CA-6 no la halló). Se dejaron costos relativos 1,0/1,0 (`operacion.yaml`, `costo_*`, `supuesto: true`).
5. **¿Qué tan firme es el 47?** La sensibilidad ±10 % en demanda u ocupación mueve la flota 9 a 11 %, comparable al 19,8 % de refuerzo. La dirección no cambia, el tamaño del contrato sí. `negocio/resumen.json`, `sensibilidad`.
6. **¿Por qué usan el cuantil 0,9?** Es una decisión de negocio (supuesto); un pasajero sin atender cuesta más que un vehículo sobrante. En la pregunta 3 (Andrés), el P90 de la GRU cuesta menos que el punto si r > 0,095 (blog 05).
   Matiz verificado en `valor_pronostico/resumen.json`: con r = 1 la opción de menor costo por semilla es q0,95, no q0,9. Elegir q0,9 es coherente, no óptimo ni demostrado.
7. **¿Q0,9 significa que la flota cubre el 90 % de los casos?** No. Es el cuantil de cada día por separado; el máximo de 30 días tiene otra probabilidad de excedencia (blog 05).
8. **Dé la fórmula de despachos y explique ρ_r.** desp = ⌈f·D/(cap_ef·ρ_r)⌉, ρ_r = min(1, ρ·m_r) (`operacion.py` líneas 92 y 97). ρ = 0,61 es un escalar; m_r corrige cada ruta; el tope 1 evita planear sobre la capacidad.
9. **¿De dónde sale 0,61?** ρ\* = ΣA/ΣO = 0,6063 con train en nov-dic 2022 (con todo el train sería 0,5396). Incluye el pico de diciembre, así que describe más la temporada alta que una semana normal. `operacion/resumen.json`, `calibracion`.
10. **¿Por qué los vehículos del corredor son el máximo y no la suma de los dos sentidos?** El vehículo que sale vuelve y atiende el regreso; comparten flota (ec. (4), línea 107).
11. **¿Por qué v = 18/22 = 0,82 y no 1?** Un ciclo ida-regreso-alistamiento dura 22 h y el vehículo opera 18 h: no completa un ciclo cada día. Redondear a 1 reduciría esa flota ~18 %. Los 22 h son supuesto (`TODO(dato-faltante)`).
12. **¿Cuándo hay segundo conductor?** k_norma = 2 si el recorrido de un sentido es mayor que 8 h (Res. 315/2013 art. 6); k = max(k_norma, ⌈t/J_ef⌉). Con t = 10 h en Bogotá–Cali: k = 2, h = 5 h, L = 1, es decir 4 conductores en servicio por despacho del sentido mayor
    (2·P/L con P = 2·desp). Pero los 10 h son supuesto. Con t = 7 h baja a la mitad (verificado, sección 3, cambio 5).
13. **¿Qué es N\* y por qué es menor que la nómina diaria máxima?** N\* es la nómina semanal mínima que cubre cada día con s días libres por conductor; la diaria asume que el pico se repite 7 días. Q0,9: Bogotá–Sogamoso N\* 520 y nómina diaria 590
    (`resumen.json`, `totales`).
14. **¿Por qué ausentismo 0,09?** Supuesto: único dato hallado (9,18 %, Secretaría Distrital de la Mujer 2025), no representativo para conductores. Sube la nómina por 1/(1−a) pero no los vehículos (verificado).
15. **¿Hay norma de horas de conducción?** No se halló (Res. 315, Resolución Única de Tránsito 2022, Decreto 1079, Ley 769/2002, Res. 40595/2022). Rige la jornada general más el segundo conductor. Las 7 h son supuesto. `CA-2_verificacion.md` §5.
16. **¿El relevo a bordo cuenta como jornada?** No, es supuesto. Si contara, Bogotá–Cali sería 10 h al día y 60 h a la semana, muy por encima de 8 h y 42 h. Y si la pausa contara: 8·6 = 48 h > 42 h. Decisión de Camila del 29-nov. `operacion.yaml`, nota de `jornada_efectiva_h`.
17. **¿Qué validación tiene la calibración?** Se recalibra con datos hasta 2022-10-31 y se mide en nov-dic 2022. Total de despachos 115,8 % del observado con m por ruta (108,0 % con ρ global; 112,6 % con m por corredor); Bogotá–Sogamoso 171,4 %. Ninguna variante domina.
    Dentro de la ventana es un ajuste (100,3 a 100,9 %), no una prueba.
18. **¿Cuál es la limitación más seria de Bogotá–Sogamoso?** Cambio de régimen del tránsito desde el 8-nov-2022: la flota queda sobredimensionada si el régimen reciente no se mantiene, pero el pronóstico de diciembre de 2023 se queda corto (115 vehículos con q0,9 frente a 139 observados).
    Atribuirlo al cambio de régimen es interpretación nuestra (blog 05, tabla `m1-contraste`).
19. **¿Qué cobertura tiene el P90 en Bogotá→Sogamoso?** 0,723 con la semilla 0 (la que usa el negocio) y 0,887 en la media de 30 semillas, ambos por debajo de 0,90. Verificado: la semilla 0 es la de menor cobertura de las 30 en esa ruta (0,7233; la siguiente 0,8033).
    `pred_test_red_gru.parquet`, `summary.json` (`red_gru.por_ruta`).
20. **¿Qué dicen los datos de las tres limitaciones del enunciado?** (i) Pasajeros en la vía: la serie suma origen y tránsito pero no a quien sube fuera de terminal; flota = cota inferior. (ii) Regreso: se trata con el sentido más cargado (asimetría real, 4 106 de ida frente a 3 632 de regreso en Bogotá–Sogamoso en dic-2022).
    (iii) Demanda censurada por oferta: lo observado es cota inferior de la demanda latente; ρ\* mide la carga de los despachos que salieron. Ninguna se puede cuantificar con estos datos.
21. **¿Cuál modelo pronostica y por qué es la GRU?** Elegida por MASE de validación (1,065 frente a 1,104 del MLP), no por prueba. En prueba, GRU 1,057 y MLP 1,056 están empatados; ambas superan a la regresión (1,099) y al ingenuo (1,357). `mejor_red.json`, `summary.json`.
22. **¿Qué hipótesis refutaron y cuáles son no concluyentes?** Refutada: H-M1-6 (la demanda no crece todos los años en todas las rutas). No concluyentes: H-M1-1, H-M1-2, H-M1-4. No afirmar que `festivo` suba la demanda: el coeficiente es negativo en las 6 rutas. `eda/veredictos.json`.
23. **¿Cómo se evitó fuga en el calendario?** Solo variables conocibles en el origen: festivos por ley, `fin_de_anio` fijo desde 2020, vacaciones con `conocible_desde` (fecha del acto) que se anula si origen < esa fecha. Las marcas `anomalo` y `sin_registro` no entran como entradas. `calendario.py` encabezado.
24. **¿La app da lo mismo que Python?** 18 casos de paridad generados con `dimensionar()` de Python en `operacion.json` (`casos_paridad`), probados en `tests/test_export_m1.py`. Rango de ocupación de la demo: 0,3 a 1,0.
25. **¿Qué parte del modelo es dato y cuál es supuesto?** De datos (solo train): f(r), composición por clase, ρ\*, m_r, capacidad máxima observada. Normativa: umbral 8 h, jornada 8 h/42 h, grupos de capacidad, descanso. Supuesto del equipo: H, ciclo, recorrido, J_ef = 7 h, ausentismo, costos,
    cuantil, ρ de planeación. Tabla `m1-parametros` del blog 05.

---

## 3. Cambios de parámetros en vivo (predicción razonada y verificada)

Base: q0,9 = 284 vehículos y 1 255 conductores (nómina diaria). Comando:
`.venv/bin/python -m src.m1_demanda.negocio --config configs/m1/negocio.yaml --set salida.carpeta=<carpeta temporal> --set <clave>=<valor>`.
Las claves por ruta llevan `operacion.por_ruta.11001-76001.<clave>` y deben cambiarse en ambos sentidos (`76001-11001`).

| # | Cambio | Predicción razonada | Resultado verificado | Cumplida |
|---|---|---|---|---|
| 1 | `operacion.ocupacion_objetivo` 0,61 → 0,8 | Despachos ∝ 1/ρ_r: baja cerca de 0,61/0,8 = −23,8 %, algo menos por techos y porque en Pasto–Ipiales ρ_r = min(1, 0,8·1,346) = 1 (tope) | Vehículos 284 → 221 (−22,2 %), conductores 1 255 → 971 (−22,6 %); por corredor 115→88, 123→95, 46→38 (Pasto −17,4 %); adicionales 47 → 37 | Sí |
| 2 | `ocupacion_objetivo` → 0,9 | Pasto–Ipiales ya topado: igual que con 0,8; los otros dos bajan más | 200 vehículos, 873 conductores; Pasto–Ipiales 38 (igual que con 0,8); Bogotá–Sogamoso 78, Bogotá–Cali 84 | Sí |
| 3 | `operacion.ausentismo` 0,09 → 0,15 | Vehículos sin cambio; conductores × (1−0,09)/(1−0,15) = +7,1 % | Vehículos 284 (igual); conductores 1 344 (+7,1 %); N\* 520/477/144 → 556/511/154 | Sí |
| 4 | `operacion.cuantil` 0,9 → 0,75 | Menos demanda por día: baja flota y conductores; magnitud no predecible sin el pronóstico | 244 vehículos (−14,1 %), 1 079 conductores (−14,0 %); adicionales 46 / 213 | Sí en dirección; la magnitud solo se obtiene corriendo |
| 5 | `cuantil` → 0,95 | Sube la flota | 348 vehículos (+22,5 %), 1 540 conductores (+22,7 %); adicionales 49 / 228 | Sí |
| 6 | `cuantil` → 0,5 | Baja; se esperaría cerca del punto (214) | 211 vehículos, 930 conductores. Sorpresa: el total q0,5 (211) queda por debajo del punto (214), pero en Bogotá–Sogamoso q0,5 da 84 frente a 80 del punto. Punto y q0,5 son salidas distintas de la red | Dirección sí; igualdad con el punto no |
| 7 | `cuantil` → 0,8 | Error: debe ser 0,5; 0,75; 0,9 o 0,95 | `ValueError: cuantil = 0.8 no es un cuantil del arnés ...` (núcleo §5.3) | Sí |
| 8 | Bogotá–Cali `tiempo_recorrido_h` 10 → 7 (ambos sentidos) | Con t ≤ 8 h ya no hay segundo conductor: k = 1, conductores del corredor a la mitad; vehículos sin cambio (dependen del ciclo) | Conductores 1 255 → 999; Bogotá–Cali 513 → 257 (−50,0 %); N\* 477 → 239; vehículos 284 (igual) | Sí |
| 9 | `horas_operacion_h` 18 → 24 | Vueltas × 1,33: vehículos × 0,75; conductores sin cambio (el alistamiento es tiempo del vehículo) | Vehículos 284 → 214 (−24,6 %); conductores 1 255 (igual) | Sí |
| 10 | Bogotá–Cali `tiempo_ciclo_h` 22 → 26 (ambos sentidos) | Solo sube la flota de ese corredor, × 26/22 = +18 %; conductores igual | Bogotá–Cali 123 → 145 (+17,9 %); total 284 → 306; conductores 1 255 (igual) | Sí |
| 11 | `dias_descanso_semana` 1 → 2 | Factor 7/(7−s): 7/5 frente a 7/6 = +20 % en conductores; vehículos igual (7·5 = 35 h ≤ 42 h, válido) | Conductores 1 255 → 1 506 (+20,0 %); vehículos 284 (igual) | Sí |
| 12 | `jornada_efectiva_h` 7 → 6 | Predicción ingenua: más conductores. Razonada: L = ⌊J_ef/h⌋ sigue siendo 1, 1 y 4 (6/1,5 = 4) y k sigue siendo 2, 1 y 1: no cruza ningún escalón | Totales idénticos: 284 y 1 255 | Sí (es la trampa de los escalones; ver blog 05, «Hay ceros por escalones») |
| 13 | `ocupacion_objetivo` → 0,5 | × 0,61/0,5 = +22 % | 347 vehículos (+22,2 %), 1 532 conductores (+22,1 %) | Sí |

Pruebas relacionadas que ya estaban verificadas en `CA-9_notebooks_m1.md` (nb 03): ocupación 0,8 y 0,9 con demanda de ejemplo (sin cuantil), ausentismo 0,18 (+11,0 % en nómina), recorrido en un solo sentido da error.

Predicciones NO verificadas (no se corrieron): cambiar la fecha de origen (`negocio.origen`); cambiar `calibracion.meses_fraccion` o `calibracion.multiplicador: por_corredor` (cambiaría m_r y la flota de Bogotá–Sogamoso;
la dirección esperada es una flota menor allí porque m_c = 0,545 frente a 0,461 y 0,640, pero no se corrió); activar `capacidad_pasajeros` de BUS distinta.

---

## 4. Puntos débiles que el profesor puede explotar y cómo responder con honestidad

1. **Supuestos sin fuente oficial (ciclo, recorrido, horas de operación, J_ef = 7 h, ausentismo, costos).** Marcados `supuesto: true` y `TODO(dato-faltante)`. Responder: «son supuestos explícitos; por eso la sensibilidad».
   Hay que saber que los totales de conductores dependen de t_r: pasar Bogotá–Cali de 10 a 7 h baja la nómina del corredor a la mitad (verificado).
2. **`TODO(cita)` abiertos.** (a) Concepto 08SE20231203000000048585 y comunicado MinTrabajo del 15-jul-2026 (referencias.bib); (b) fecha y vigencia de la Res. 264/2020 (copia escaneada ilegible; vigencia inferida de que la cita el Decreto 1048/2026);
   (c) desfases de Corpus Christi y Sagrado Corazón en `calendario.py`; (d) MASE y pinball (`evaluacion.py`), a cargo de Andrés. No decir que están resueltos.
3. **Cobertura 0,723 del P90 en Bogotá→Sogamoso con la semilla 0.** Es la semilla de menor cobertura de las 30 en esa ruta (verificado). El dimensionamiento que se presenta es el de la peor semilla en esa ruta: puede ser optimista en flota. Responder: se usa la semilla 0 por ser el modelo final fijado antes de ver resultados
   (el mismo de la app); la media de 30 semillas es 0,887, también bajo el 0,90. El faltante frente a lo observado (115 frente a 139) es consistente, no probado.
4. **Empate ocupación = capacidad en la sensibilidad.** `parametro_mas_influyente` es `ocupacion_objetivo` porque se muestra el primero del orden de la config; empata por identidad con `capacidad_pasajeros` (despachos dependen de cap_ef·ρ_r) y, en vehículos, `horas_operacion_h` coincide solo en los máximos. No decir «la ocupación es el parámetro más importante» sin el empate.
   Además, ocupación y capacidad no son independientes en la realidad: la capacidad se acota al máximo observado y a un rango.
5. **ρ\* y m_r incluyen el pico de diciembre.** Describen ocupación de temporada alta, y se usan para planear también diciembre. Y la demanda observada está censurada por oferta.
6. **Calibración fuera de ventana: ninguna variante domina.** m_r es 171,4 % en Bogotá–Sogamoso; ρ global da el mejor total (108,0 %). Se eligió m_r por ser mejor en las rutas estables. No presentarlo como validación fuerte.
7. **Semana normal de otro mes y pronosticada desde otro origen.** El «adicional» mezcla el efecto de temporada y la diferencia de origen/horizonte; el TOTAL suma picos de corredores que no coinciden exactamente (el pico simultáneo es 283 y no 284, cálculo propio del blog).
8. **Solo un plan (origen 2023-12-01).** No es evidencia estadística del valor del pronóstico; para eso están los 40 planes semanales de la pregunta 3 (Andrés). Con un solo plan, el P90 se quedó corto en Bogotá–Sogamoso.
9. **Hipótesis.** H-M1-2: el coeficiente de `festivo` es negativo en las 6 rutas; no hay que afirmar que los festivos suben la demanda. H-M1-5: «la tendencia no está separada» (2 años completos). El umbral 1,2 de H-M1-1 es decisión de Camila (1-dic), no de la literatura.
10. **Recomendación de flota.** Es cualitativa y depende de la lectura del marco legal (mapeo de Camila del 27-nov); no hay capacidad máxima fijada a la empresa (`TODO(dato-faltante)`), no se halló figura de arriendo simple en el Capítulo 4 (ausencia, no prohibición).
11. **Ejemplo frente a pronóstico.** El nb 03 usa demanda observada de diciembre de 2022: bajar el cuantil no cambia nada ahí (verificado en `CA-9_notebooks_m1.md`).
12. **Imágenes y datos de otros módulos.** No son de Camila; si preguntan por M2, remitir a José (ética de rostros) y a Daniel.

## 5. Trampas típicas (lo que suele explicarse mal)
- «Subir ρ de 0,61 a 0,8 baja la flota 24 %»: baja 22 %, no 24 %, por techos y por el tope en Pasto–Ipiales.
- «Más horas de operación, menos conductores»: las horas solo afectan los vehículos.
- «Más ausentismo, más vehículos»: solo sube la nómina.
- «El cuantil 0,5 es igual al pronóstico puntual»: no, por total 211 frente a 214.
- «Bajar la jornada efectiva sube los conductores»: depende de que cruce un escalón; de 7 a 6 h no cruza ninguno.
- «Flota q0,9 = cobertura 90 %»: no.
- «Los 47 vehículos adicionales son un pronóstico»: son diferencia de dos dimensionamientos de pronósticos, con semana normal de otro origen.
- «Se confirmó que los festivos aumentan la demanda»: no; H-M1-2 es no concluyente y el coeficiente de festivo es negativo.
- «La GRU es mejor que el MLP en prueba»: en prueba están empatadas (1,057 y 1,056); se eligió por validación.
