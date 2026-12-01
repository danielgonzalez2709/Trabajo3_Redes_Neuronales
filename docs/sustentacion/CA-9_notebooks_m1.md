# Ficha de sustentación — CA-9: notebooks de M1 (`01_m1_datos`, `03_m1_operacion`)

Verificado el 2026-11-29 ejecutando las celdas de cada notebook con `SET` cambiado, con salida a carpetas temporales
(`correr_eda` y `correr_operacion` escriben en `tempfile`; no se tocó `results/`). Tiempos medidos en CPU:
nb 03 = 1,5 s; nb 01 (secciones 3–7) = 17 s; `pytest tests/test_notebooks_m1.py` = 18 pruebas ok en 15 s.

## 1. Explicación en 5 líneas (para quien no lo programó)
1. Los notebooks no calculan nada: cada celda llama a `src/m1_demanda/notebooks_m1.py`, que corre `eda.main` u `operacion.main` en una carpeta temporal.
2. La primera celda de código (`CONFIG`, `SET`) es la única que se toca; `SET` usa las mismas claves que `--set` (`src/comun/notebooks.py::config_notebook`; clave inexistente = error).
3. Nb 03: la demanda es un EJEMPLO (dic-2022 de train, no pronóstico); `dimensionar` en `src/m1_demanda/operacion.py` la convierte en despachos, vehículos y conductores, y el notebook compara con `results/data/m1/operacion/resumen.json` (`cambio_resumen_operacion`, `notebooks_m1.py`).
4. Nb 01: re-ejecuta `eda.main` con los datos ya procesados y comprueba que reproduce `results/data/m1/eda/` archivo por archivo (`comparar_carpetas`); las hipótesis salen con veredicto `pendiente` hasta modelar (núcleo §5.12).
5. Las secciones 1–2 de nb 01 dicen «pendiente: Daniel (DA-11)»; son de Daniel, no de Camila.

## 2. Predicciones y verificación (cambio → espero → resultado)

### Notebook 03 (cambiar `SET` en la primera celda)
| # | Cambio en `SET` | Predicción y porqué | Resultado ejecutado |
|---|---|---|---|
| 1 | `operacion.ocupacion_objetivo` 0,61 → 0,8 | Cada despacho va más lleno: bajan despachos, vehículos y conductores en los tres corredores; `m` por ruta no cambia (se calibra con train, independiente de ρ). Bajaría ~ ρ_ref/ρ = 24 %, menos en Pasto–Ipiales por el tope ρ_r = min(1, ρ·m) | CUMPLIDA. Vehículos 123→94 (−23,6 %), 112→86 (−23,2 %), 41→34 (−17,1 %); conductores en servicio −23 %/−23 %/−18 %; `m` idéntico (0 %); `ocupacion_usada` +31,1 %. Pasto–Ipiales cae menos por el tope |
| 2 | `operacion.ocupacion_objetivo` → 0,9 | Pasto–Ipiales ya está topada en 1: no baja más que con 0,8; los otros dos corredores sí | CUMPLIDA. Pasto–Ipiales 34 / 86 / 111, igual que con 0,8; Bogotá–Sogamoso 83 veh, Bogotá–Cali 76 veh |
| 3 | `operacion.cuantil` 0,9 → 0,5 | Cambio nulo: la demanda es de ejemplo observada, no pronóstico; el cuantil no se aplica (lo avisa la corrida) | CUMPLIDA. Las 19 filas con cambio 0,0 %. Trampa: el profesor esperará que baje la flota |
| 4 | `operacion.cuantil` → 0,8 | Error: debe ser 0,5; 0,75; 0,9 o 0,95 (núcleo §5.3) | CUMPLIDA. `ValueError: cuantil = 0.8 no es un cuantil del arnés` |
| 5 | `operacion.ausentismo` 0,09 → 0,18 | Vehículos y conductores en servicio no cambian; solo la nómina (conductores y N\*) sube por el factor (1−0,09)/(1−0,18) ≈ +11 % | CUMPLIDA. Nómina 629→698 (+11,0 %), 467→518, 135→150; vehículos y en servicio 0 % |
| 6 | `por_ruta.11001-76001.tiempo_recorrido_h` 10 → 7 | Si solo se cambia un sentido: error, porque el corredor comparte vehículos y el ciclo/recorrido deben coincidir | CUMPLIDA. `ValueError ... deben ser iguales en los dos sentidos`. Hay que cambiar también `76001-11001` |
| 7 | Ambos sentidos Bogotá–Cali `tiempo_recorrido_h` 10 → 7 | Con t ≤ 8 h la Res. 315/2013 ya no exige segundo conductor (k = 1): conductores se reducen a la mitad; vehículos no cambian (depende del ciclo, no del recorrido) | CUMPLIDA. Conductores en servicio 364→182, nómina 467→234, N\* 400→200; vehículos 112 sin cambio |

### Notebook 01 (secciones 3–7) — 2.ª vuelta, 2026-11-29
Verificado ejecutando una copia del `.py` con `SET` reemplazado (en la carpeta temporal del tutor, `PYTHONPATH` = repo, `MPLBACKEND=Agg`).
| # | Cambio en `SET` | Predicción y porqué | Resultado ejecutado |
|---|---|---|---|
| 8 | `{}` | Reproduce lo versionado: 14 archivos iguales, veredicto `pendiente` | CUMPLIDA. 14/14 `igual=True` |
| 9 | `eda.ventana_calendario_dias` 42 → 21 (el ejemplo que trae la celda) | Cambian solo `efectos_calendario.csv` e `hipotesis.json` (el calendario entra en el efecto); el resto igual | CUMPLIDA en archivos: 12 True, 2 False (exactamente esos dos). MATIZ: cambian `mismo_resultado` de H-M1-2, H-M1-3 y H-M1-4 (tres hipótesis, no una); `eda_hipotesis.py:378` dice que las tres dependen del calendario. Veredicto sigue `pendiente` en las 10 |
| 10 | `eda.ventana_calendario_dias` → 14 y `eda.min_vecinos_calendario` → 4 | Mismo patrón: solo cambian los dos archivos de calendario | CUMPLIDA: 12 True, 2 False (mismos archivos) |
| 11 | `eda.inicio_analisis` → "2022-01-01" | Error claro: quedan 730 días < 731 y MSTL descartaría el periodo anual | CUMPLIDA. `ValueError: ... 730 observaciones desde 2022-01-01 (eda.inicio_analisis); MSTL ... exige al menos 731 ...; adelante eda.inicio_analisis` (antes era un `KeyError` críptico) |
| 12 | `anomalos.caida_robusta.umbral_mad` 10 → 5 (ya no es el ejemplo) | Aceptado pero inerte: `m1-eda` lee las marcas ya hechas | CUMPLIDA: 14/14 iguales. Es la trampa que hay que saber explicar |
| 13 | Nb 03 con `cuantil` 0,5 y `ausentismo` 0,18 | Cuantil sin efecto; nómina sube; la celda ya no imprime los 300 líneas de YAML | CUMPLIDA: corre sin error, solo se imprime el bloque `operacion` (hallazgo C resuelto) |
Pruebas: `pytest tests/test_notebooks_m1.py tests/test_eda_m1.py` = 66 pasaron en 57 s.

## 3. Estado de los hallazgos de la 1.ª vuelta
- A (alto): RESUELTO. `datos.yaml` tiene bloque `eda:` y el ejemplo de `SET` es `eda.ventana_calendario_dias`; cambia lo que la «Predicción» promete.
- B (medio): RESUELTO. La guardia de `eda.py` falla con mensaje que nombra `eda.inicio_analisis` y el mínimo (731).
- C: RESUELTO (nb 03 imprime solo `operacion`).
- D (info): los `.ipynb` pesan 0,9 MB (nb 01) y 0,4 MB (nb 03), ejecutados; diff ilegible si se versionan (decisión del equipo).
- E (info): quedan las secciones 1–2 de nb 01 como «pendiente: Daniel (DA-11)». Sugerencia menor: la «Predicción» dice «la hipótesis de calendario» en singular; son H-M1-2, 3 y 4.

## 4. Preguntas probables con respuesta corta
1. ¿Por qué el notebook no tiene lógica? Núcleo §5.10: los notebooks son capa delgada sobre `src/`; así lo que se muestra es exactamente lo que corre `python run.py m1-operacion`/`m1-eda`.
2. ¿La flota de nb 03 es un pronóstico? No. Es demanda de EJEMPLO (dic-2022 observado en train) para mostrar el dimensionamiento; los pronósticos con cuantiles llegan con AN-5, y entonces `cuantil` sí actúa. Por eso cuantil 0,9→0,5 no cambia nada hoy.
3. ¿Por qué subir la ocupación a 0,8 no baja los vehículos exactamente 0,61/0,8? Por el tope ρ_r = min(1, ρ·m): en Pasto–Ipiales (m ≈ 1,3) se activa; además hay redondeo hacia arriba y el máximo diario.
4. ¿Qué es N\*? Nómina semanal máxima de conductores con semanas completas: nómina diaria con descanso, divisor (7 − `dias_descanso_semana`); sube con el ausentismo (factor 1/(1−a)).
5. ¿Por qué hay segundo conductor en Bogotá–Cali? `tiempo_recorrido_h` = 10 > 8 h: Res. 315/2013 art. 6 (norma citada en `configs/m1/operacion.yaml`, verificada en CA-2 §3). Ojo: los 10 h son un supuesto sin fuente (TODO(dato-faltante)).
6. Negocio: ¿qué costó sobrar vs quedarse corto? `costo_pasajero_sin_atender` y `costo_vehiculo_dia_sobrante` son supuestos relativos; solo importa su razón (CA-6, aún no incluido en estos notebooks).
7. ¿Qué dice el nb 01 de las hipótesis? Diez hipótesis H-M1-1..10 con resultado numérico y veredicto `pendiente`; se cierra tras modelar (§5.12). No afirmar que se confirmaron.

## 5. Trampas típicas
- Decir que bajar el cuantil reduce la flota en nb 03: hoy no actúa (demanda de ejemplo).
- Decir que `umbral_mad` en nb 01 cambia los anómalos: solo en `m1-datos`, no en `m1-eda` (SET lo acepta pero es inerte).
- Decir que `ventana_calendario_dias` cambia solo H-M1-2: cambian H-M1-2, 3 y 4.
- Poner `eda.inicio_analisis` posterior a ~2021-06: falla con mensaje claro si quedan < 731 días.
- Confundir «vehículos» (depende de ciclo y despachos), «conductores en servicio» (piernas y tripulación k) y «conductores/nómina» (añade ausentismo y descanso).
- `m` por ruta no depende de ρ; lo que sube con ρ es `ocupacion_usada`.
- La demanda observada está censurada por la oferta; ρ* mide carga media de los despachos que salieron (limitación en `operacion.yaml`, nota de `ocupacion_objetivo`).
- Cambiar un solo sentido del corredor da error (parámetros iguales por corredor).

## 6. Veredicto para la sustentación
- Nb 03: APROBADO.
- Nb 01: APROBADO. El cambio en vivo (`eda.ventana_calendario_dias`) altera exactamente los dos archivos de calendario y la predicción se cumple; los parámetros inertes (`anomalos.*`) quedan documentados como trampa. Reservas menores: texto «hipótesis de calendario» en singular y secciones 1–2 pendientes de Daniel.
