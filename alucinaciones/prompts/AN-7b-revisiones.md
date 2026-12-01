# AN-7b — prompts literales del orquestador (Opus 5.5), 2026-12-01

Reglas comunes: **AN-7** de M1. Trabaja SOLO en la copia `/home/andy/Documentos/Estudio/Universidad/SeptimoSemestre/RedesNeuronales/Trabajo_3/t3-an7` (rama `dev/andres-an7`, último commit): `cd` a ella en cada comando y rutas absolutas a ella. Python: `/home/andy/Documentos/Estudio/Universidad/SeptimoSemestre/RedesNeuronales/Trabajo_3/Trabajo3_Redes_Neuronales/.venv/bin/python`
(la otra carpeta no se toca). Solo lectura: no edites, no hagas commits, checkout, stash, reset ni merge; no corras `run.py figures` ni la suite completa. Temporales con `mktemp -d`. No afirmes nada sin ejecutarlo y pegar la salida. Fuentes: `alucinaciones/prompts/AN-7.md` (§0b, §1, §2, respuestas), `AN-7a.md`, `docs/spec/SPEC.md` §5.3, §5.4, §5.9 y Anexo M1 (pregunta de negocio 3 y limitaciones),
`docs/spec/partes/andres.md` §3.1, §3.4b, §3.5, `src/m1_demanda/operacion.py`. Cambios: `git diff origin/main HEAD` (archivos de AN-7) y `docs/aportes/valor_pronostico_m1.md`.

## Al `revisor-spec`
¿Responde la pregunta de negocio 3 completa (punto o cuantil, sin atender y sobrantes con mejor red y mejor referencia, cómo cambia con el costo relativo, justifica la red su complejidad) y §3.5? ¿G1, G4, G7, G8 y las respuestas (G2, G3, G5, G6, G9–G12) se cumplen, una por una: archivo:línea? ¿Nada prohibido cambió (`git diff origin/main HEAD --stat`)? ¿Cada cifra y cada frase de
`docs/aportes/valor_pronostico_m1.md` es verdadera y sale de los archivos (verifica TODAS las cifras con código)? ¿El texto dice qué es B y que los costos no tienen fuente? Entrega: APROBADO o RECHAZADO, bloqueantes y menores.

## Al `revisor-calidad`
Claridad para explicarlo y modificarlo en la sustentación (Andrés es principiante), una función = un paso (¿`main` es demasiado larga?), duplicación, docstrings ciertos, errores útiles, pruebas frágiles o que no pueden fallar, determinismo, tiempo. Figuras: `m1_valor_frontera.png` y `m1_valor_curva_costo.png` léelas como imagen: ¿algo se corta, se tapa o se lee mal? No propongas cambiar decisiones [DECIDIDO].
Ejecuta `pytest tests/test_valor_pronostico_m1.py`. Entrega: APROBADO o RECHAZADO, bloqueantes y menores con archivo:línea y el cambio mínimo.

## Al `verificador-matematico`
Recalcula de forma INDEPENDIENTE, con un script propio que no importe `valor_pronostico.py` ni `dimensionar` (puedes importar `calibrar`/`parametros_desde_config` para los parámetros), sin atender A y B, sobrantes y faltantes para al menos 2 orígenes y 2 modelos (la mejor red, varias semillas, y la regresión) y los totales; r* exactos (y por semilla), la envolvente completa y la interpolación de la frontera;
monotonía de la curva en r y que con r → 0 gana la opción con menos sobrantes; unidades (f·y, vehículos-día por corredor). ¿La definición del costo es coherente? ¿`docs/aportes/valor_pronostico_m1.md` usa en algún punto q* = c_c/(c_c + c_s) como resultado (no debe)? ¿Las frases sobre la comparación con la regresión y sobre semillas son correctas dadas las limitaciones (sd entre semillas, optimismo de elegir la opción)? ¿El
promedio de las 30 semillas de puntos no lineales se usa bien? Guarda tu script y su salida en `alucinaciones/evidencias/AN-7/` (solo ahí puedes escribir). Entrega: CORRECTO o INCORRECTO, con los errores numéricos, de definición y de interpretación.

## Corrección al `revisor-calidad` (enviada tras el lanzamiento)
No abrir `m1_valor_curva_costo.png`: su lectura fue denegada por Andrés en la sesión principal y el encargo no debió pedirla. Revisarla solo por su código; `m1_valor_frontera.png` sí.
