# JJ-6 — prompt literal del orquestador (Opus 5.5) al revisor-spec (Sonnet), 2026-11-29

Eres el revisor-spec (verificador) de la tarea JJ-6 (M3: evaluación, 5 usuarios, preguntas de negocio y figuras mínimas). Rama
`dev/juanjose`. Español. Solo lectura: NO edites archivos, NO hagas commits. NO corras `pytest` ni `run.py` (otra sesión usa torch y
la máquina tiene poca memoria; la suite ya está en verde: 1210 pasadas). Puedes leer JSON con `.venv/Scripts/python` (con
`export PYTHONIOENCODING=utf-8`) y correr `git diff`.

## Contra qué revisar (exactamente, ni más ni menos)
- Anexo de `docs/spec/SPEC.md`, «Módulo 3»: Tarea 6 (P, R, NDCG@K, cobertura, pocas/muchas, «al menos 5 usuarios con perfiles
  distintos, junto con su historial, y expliquen por qué tienen o no sentido»), las 3 «Preguntas de negocio» (usuarios nuevos con
  ≥ 2 estrategias simuladas en prueba; concentración medida y su implicación para la capacidad; campaña: a qué grupo, cuántas
  conversiones, supuestos explícitos) y «Figuras mínimas del módulo» (P/R/NDCG vs K por modelo; cobertura y concentración vs
  popularidad; proyección 2D de embeddings con interpretación de grupos). «Entregables → 1»: figuras y tablas numeradas, con título
  y fuente y citadas en el texto.
- Núcleo §0 (no inventar; cifras desde `results/`), §4.1 (un comando; `--set`; la demo < 2 min), §5.9, §5.12 (contrato de
  `hipotesis.json`), §6.
- `docs/spec/partes/juanjose.md` §3.3: D12, la «Estructura», D26, D26c, D27, D28, D29 y D30 [DECIDIDO, 29-nov]. Cada decisión, punto
  por punto.
- CLAUDE.md del repo: archivos compartidos no tocados (`run.py`, `src/comun/`, `requirements.txt`, `SPEC.md`, archivos de otros).

## Qué revisar
Código y configs: `src/m3_recomendacion/negocio.py`, `experimento.py` (`main`), `configs/m3/{base,demo,negocio}.yaml`,
`src/viz/figs_m3.py`, `tests/test_negocio_m3.py`. Salidas: `results/data/m3/negocio/*.json`, `results/data/m3/eda/hipotesis.json`
(H-M3-7..9 cerradas; H-M3-1..6 sin cambios: compruébalo con `git diff`), figuras nuevas en `blog/docs/figures/m3/`
(`metricas_k_m3`, `concentracion_m3`, `embeddings_2d_m3`, `usuarios_nuevos_m3`, `campana_m3`; míralas). Blog:
`blog/secciones/07-m3-recomendacion.md`, subsección «### Evaluación y preguntas de negocio» y la tabla `m3-veredictos` del
descriptivo (actualizada). Comprueba que: cada pregunta de negocio tiene la respuesta directa en la primera frase, cifras, supuestos y
limitaciones; las cifras del blog coinciden con los JSON (muestrea al menos 15); no hay rutas de archivos en las frases (solo en
«Fuente:»); no hay discusión de fondo de JJ-10; la proyección 2D usa EXACTAMENTE las coordenadas de `embeddings_2d.json`; los cinco
usuarios cumplen D29; la estructura de la etapa cumple lo decidido (demo sin negocio, `negocio.yaml` solo negocio, comprobación de
huella); lo que el analista decidió fuera de D26–D30 está marcado y no contradice nada.

## Entrega
Veredicto APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO; lista de hallazgos (bloqueante / menor), cada uno con archivo y línea,
qué dice la spec y qué hay. No propongas trabajo fuera de JJ-6.
