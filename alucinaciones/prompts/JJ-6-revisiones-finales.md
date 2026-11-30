# JJ-6 — prompts literales del orquestador (Opus 5.5) para las revisiones finales, 2026-11-29

## A revisor-calidad (Haiku), 3.ª pasada
El orquestador corrigió tu punto 1 (alta) y tu punto 3 (baja) de la 2.ª pasada: `src/m3_recomendacion/experimento.py::main` ahora
llama a `negocio.validar_config(cfg)` ANTES de `_correr_experimento` cuando `negocio.ejecutar` es verdadero, y
`negocio._lineas_resumen` toma la fracción de `negocio.concentracion.fracciones_top[0]`. Pruebas nuevas en `tests/test_negocio_m3.py`:
`test_experimento_main_valida_el_negocio_antes_de_correr_el_arnes` (parametrizada) y
`test_el_resumen_usa_la_primera_fraccion_de_la_config_no_el_orden_del_json` (rojo antes del cambio, verde después; la suite de
negocio y fuga: 187 pasadas). Tu punto 2 (`intervalo_predictivo` solo lo usan las pruebas) se deja: es la referencia exacta de la
beta-binomial que usan las pruebas. Solo lectura; puedes correr
`.venv\Scripts\python -m pytest -q tests/test_negocio_m3.py -k "valida_el_negocio_antes or primera_fraccion"`. ¿Quedó bien? ¿Algún
defecto nuevo? Veredicto y lista corta.

## A verificador-matematico (Opus), 3.ª pasada
Última vuelta del redactor sobre `blog/secciones/07-m3-recomendacion.md` (subsección «### Evaluación y preguntas de negocio» y
l. ≈ 967 y ≈ 1295) y del analista (predictivo anidado, `por_construccion`, IC de observado − esperado y texto de H-M3-8 en
`results/data/m3/eda/hipotesis.json`). Mismas reglas (no edites, sin torch ni pytest). Verifica que tus puntos 1–4 de la 2.ª pasada
quedaron bien, que las cifras nuevas coinciden con los JSON, y dictamina una discrepancia del redactor: para el error de la media de
las 30 repeticiones de usuarios nuevos, tú diste «entre 0,0018 (si fueran independientes) y 0,0040»; el redactor escribió «de 0,0016
a 0,0024» (desviación entre repeticiones / √30 de cada estrategia) — ¿cuál va y cómo debe quedar la frase? Revisa también la frase
cambiada fuera de la lista en «Red neuronal de dos torres» («Esto es coherente… que se midió después (top-3 con 1,16 lugares
distintos…)») y el «200·200/999 ≈ 40». Veredicto y lista (archivo y línea) de lo que quede mal.

## A revisor-spec (Sonnet), 2.ª pasada
Tus 5 hallazgos menores de la 1.ª pasada se atendieron (blog: frases de H-M3-7..9 en el descriptivo, tiempos de `summary.json`,
respuesta directa en la primera frase de usuarios nuevos y campaña, «contenido + popularidad» marcado [PROPUESTO]; spec: lista
[PROPUESTO] de lo que no fijan D26–D30 en `docs/spec/partes/juanjose.md` §3.3). Después hubo correcciones del verificador y del
revisor-calidad (predictivo anidado, holgura 1,0 «por construcción», IC del acierto por lugar condicionado, validación temprana de la
config, cifras desde los datos en los textos). Mismas reglas de tu primer encargo (`alucinaciones/prompts/JJ-6-revisor-spec.md`):
solo lectura, sin pytest ni run.py. Revisa de nuevo el cumplimiento de la tarea 6, las 3 preguntas de negocio, las figuras mínimas y
D26–D30 (más las aclaraciones de D26/D28 de auditor-fugas H2/H3 en la spec) en el estado actual, muestreando cifras del blog contra
los JSON. Veredicto y lista.

## A verificador-matematico (Opus), 4.ª pasada (cambios del orquestador)
El orquestador aplicó tu redacción propuesta para la l. ≈ 1462 de `blog/secciones/07-m3-recomendacion.md` (cotas ≈ 0,002 y ≈ 0,004
del error de la media; detectable ≈ 0,018 o ≈ 0,014) y el punto (3) del comentario de ≈ l. 1468; y, tras la corrida final de
`run.py m3 --config configs/m3/base.yaml` (solo cambiaron los tiempos), actualizó los tiempos del blog con `summary.json` y
`negocio/*.json` (popularidad 4,70; MF 16,01 + 13,05 = 29,06; aleatorio 4,53; red 38,47 + 61,62 = 100,08 y «unas 3,4 veces»;
usuarios nuevos 38,1 s; las demás piezas < 2,5 s, máximo 2,44 s). Comprueba solo esas líneas (≈ 841-843, 982-983, 1218-1221,
1243-1247, 1304-1306, 1462, 1468) contra los JSON. Veredicto breve.
