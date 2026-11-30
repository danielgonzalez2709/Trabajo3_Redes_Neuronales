# JJ-6 — 3.er prompt literal del orquestador (Opus 5.5) al redactor-tecnico (Sonnet), 2026-11-29

Última vuelta del blog de JJ-6 (2.ª pasada del verificador-matematico: APROBADO CON OBSERVACIONES). Mismas reglas (solo
`blog/secciones/07-m3-recomendacion.md`, CRLF; sin commits, sin pytest ni run.py; cifras de los JSON, que se regeneraron: relee
`results/data/m3/negocio/{campana,concentracion}.json` y `results/data/m3/eda/hipotesis.json`). Solo esto:

1. **Error matemático (holgura 1,0).** Con holgura 1,0, «algún lugar supera la demanda» es una IDENTIDAD: las cuotas recomendadas y
   las observadas suman 1, así que el mayor cociente es ≥ 1 siempre (= 1 solo si los repartos son idénticos). Corrige el titular
   «siempre queda algún lugar por encima de la demanda observada» (≈ l. 1472), «en 100 % de las semillas algún lugar supera 1,0»
   dicho de la factorización y la frase del aleatorio «algún lugar queda unas décimas por encima de su demanda, por azar» (≈ l. 1505);
   en la tabla `m3-holguras`, marca la columna 1,0 de la fila «Algún lugar» como «1,00 por construcción» (o quítala) y apoya el
   titular solo en 1,2 y 1,5 (`concentracion.json` trae ahora `por_construccion`). El exceso de Goa en el aleatorio (1,12 en todas
   las semillas) es sistemático: su demanda de prueba es 0,178 < 0,2 y el aleatorio reparte ≈ 0,2; no es azar del muestreo. Corrige
   el punto (5) del comentario `revisar` de ≈ l. 1509.
2. **Usuarios nuevos (≈ l. 1462 y comentario de ≈ l. 1468, punto 3):** «solo se detectaría un acierto@10 de ≈ 0,018 o más (una
   diferencia de ≈ 0,008, unos 2 errores estándar con la cota conservadora 0,004), casi el doble del azar»; aclara que 0,004 es la
   cota conservadora (el error real de la media de las 30 repeticiones está entre 0,0018 y 0,0040). Y en ≈ l. 1434, «ninguna
   estrategia se distingue del azar» → «… en exactitud (acierto@K y NDCG@K)», porque en acierto por lugar con K = 3 la red (0,224) y
   el contenido (0,376) sí quedan por debajo de 0,488.
3. **Campaña:** el predictivo de las incrementales ahora modela los grupos ANIDADOS (los 66 dentro de los 326): incrementales
   media 5,04, sd 11,63, IC 95 % [−17; +29]; valor esperado de la diferencia N·(p₁ − p₀) [−10,9; +22,9]; grupo al azar [23; 49]
   (media 35,35); grupo objetivo sin cambio [20; 64]. Actualiza texto, tabla y fórmula (quita «dos posteriores independientes»),
   menciona el efecto de segundo orden no modelado (un grupo al azar real de 200 de los 999 compartiría ≈ 40 usuarios con el
   objetivo; está en la `nota`) y revisa el pie de `campana_m3.png` (cambió el panel b).
4. **Acierto por lugar:** cita el IC 95 % bootstrap de observado − esperado bajo independencia de
   `acierto_por_lugar_k3_esperado_total_independencia` (red −0,0005 [−0,0098; +0,0093]; MF, aleatorio y popularidad del JSON) para
   respaldar «sin habilidad ni desventaja por lugar» con resolución de ±0,01, y quita el `revisar` correspondiente si ya no hace falta.
5. **Menores:** ≈ l. 969, «H-M3-9 se cerró … con todos los modelos» → con popularidad y red (la factorización y el aleatorio son
   complementarias); ≈ l. 1295, punto (4) del comentario `revisar` (los lugares distintos ya se midieron en JJ-6: actualízalo).

Construcción estricta `.venv\Scripts\python -m mkdocs build --strict -f blog/mkdocs.yml` (salida real) y lista corta de cambios.
