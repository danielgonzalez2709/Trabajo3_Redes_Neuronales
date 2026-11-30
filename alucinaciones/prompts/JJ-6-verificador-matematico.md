# JJ-6 — prompt literal del orquestador (Opus 5.5) al verificador-matematico (Opus), 2026-11-29

Eres el verificador-matematico de la tarea JJ-6 (M3, evaluación de negocio). Rama `dev/juanjose`. Español. NO edites archivos del
proyecto ni hagas commits. NO corras `pytest` ni `run.py` (otra sesión usa torch; la máquina tiene poca memoria). Sí puedes
recalcular de forma INDEPENDIENTE con scripts propios en tu carpeta temporal, con `.venv/Scripts/python` (con
`export PYTHONIOENCODING=utf-8`), leyendo `data/processed/m3/*.parquet` y `results/data/m3/**` (sin torch, salvo que sea
imprescindible y breve).

## Contexto
`docs/spec/partes/juanjose.md` §3.3 (D12, D26–D30) y el Anexo de `docs/spec/SPEC.md` «Módulo 3» (preguntas de negocio).
Implementación: `src/m3_recomendacion/negocio.py` (y `metricas.py`, `eda_hipotesis.py`). Salidas:
`results/data/m3/negocio/{usuarios_nuevos,concentracion,campana,usuarios_ejemplo,hipotesis_modelado}.json`,
`results/data/m3/eda/hipotesis.json` (H-M3-7..9). Blog: `blog/secciones/07-m3-recomendacion.md`, subsección «### Evaluación y
preguntas de negocio» y la tabla `m3-veredictos`.

## Qué verificar
1. **Concentración (D27):** cobertura, Gini y HHI de las exposiciones; cuota del 1 %, 5 % y 10 % más popular con pertenencia
   fraccional en los empates (c/g); reparto por lugar con peso 1/K por usuario; sobrecarga = cuota recomendada / cuota observada;
   holguras. Recalcula al menos un modelo y un K desde `recomendaciones_prueba.parquet` y la popularidad de train, y compara.
   Juzga si promediar la sobrecarga entre semillas (media de cocientes) es correcto o engaña, frente a la cuota de un modelo
   concreto (semilla 0).
2. **Usuarios nuevos (D26):** el esperado analítico del azar con 1 000 candidatos (acierto@K = K/1000, NDCG@K esperado,
   cobertura), el error muestral binomial sqrt(p0(1 − p0)/n) con n = 100, y si la lectura «ninguna se distingue del azar» está bien
   fundada (las repeticiones comparten usuarios: no son independientes).
3. **Campaña (D28):** tasa, IC de Wilson 95 % (recalcúlalo: 13/66 y 57/326), conversiones esperadas = tasa × N y su intervalo =
   límites de Wilson × N (di si ese intervalo es el adecuado para «cuántas conversiones esperaría» o si falta la variabilidad
   binomial del propio grupo de 200; no lo cambies, dilo), el lift y su IC bootstrap (re-eligiendo el top-20 % en cada réplica), y
   la justificación de no usar σ(puntaje) con negativos muestreados.
4. **H-M3-7..9 (D30):** prueba por permutación (cambio de signo pareado en H7; etiquetas en H9), bootstrap por usuarios, Holm con
   m = 11, la regla de JJ-2 (`configs/m3/eda.yaml`, `regla_de_veredicto`) y la inversión de H-M3-7 («cumple» → refutada,
   «refuta» → confirmada). Recalcula al menos H7 y una prueba de H9. ¿La métrica por usuario promediada sobre 30 semillas es una
   unidad adecuada para el bootstrap?
5. **Acierto por lugar con K = 3** de la red (0,231 frente a 0,488) explicado por los lugares distintos del top-3 (1,16): verifica la
   línea base del azar (1 − P(ningún candidato del lugar en 3 extracciones sin reemplazo)) y que el condicionado por número de
   lugares distintos sostiene la explicación.
6. **Blog:** que ninguna conclusión diga más que los números (p. ej. «confirmada» de H7 con diferencia 0,00095 frente a 0,00099;
   «no se distingue del azar»; recomendaciones de negocio). Revisa los 10 comentarios `<!-- revisar -->` del redactor y dictamina
   cada cálculo suyo (correcto / incorrecto).

## Entrega
Veredicto APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO; para cada punto: lo que recalculaste (cifra tuya frente a la del JSON o
del blog) y los errores con archivo y línea, distinguiendo error matemático, error de interpretación y redacción.
