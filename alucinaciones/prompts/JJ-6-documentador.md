# JJ-6 — prompt literal del orquestador (Opus 5.5) al documentador (Haiku), 2026-11-29

Eres el documentador del cierre de JJ-6 (M3). Rama `dev/juanjose`. Sin commits ni push. Solo tocas `docs/MEMORIA.md`,
`docs/spec/PLAN.md` y la tabla de tareas de `docs/spec/partes/juanjose.md` (§4). No decides nada ni inventas: todo lo que escribes
está abajo o ya está en esos archivos.

## 1. Estado de JJ-6
- `docs/spec/PLAN.md`: en la línea del sáb 28 cambia «⬜ JJ-6 negocio» por «✅ JJ-6 negocio (29-nov)»; si hay otra línea o tabla con
  JJ-6, márcala igual. No toques las tareas de otros.
- `docs/spec/partes/juanjose.md` §4, fila JJ-6: estado «✅ 29-nov».

## 2. `docs/MEMORIA.md` ≤ 150 líneas (hoy 204)
Condensa SIN perder ninguna decisión vigente ni pendiente de ningún compañero y sin borrar lo de otros (si hay que resumir líneas de
otros, resume, no elimines). Estrategia: (a) la bitácora pasa a una línea por entrada, máximo ~12 entradas (fusiona las de un mismo
día y persona); (b) las entradas largas de «Estado» de M3 (JJ-1 a JJ-7) se resumen en pocas líneas que remitan a `juanjose.md` §3 para
el detalle (las cifras clave pueden quedar); (c) en «Decisiones vigentes» de M3, junta D1–D30 en líneas cortas que remitan a
`juanjose.md` §3.1–§3.3 (sin perder el sentido de cada una); (d) en «Cacería», los candidatos por tarea en una línea cada tarea; (e)
quita lo que ya está hecho de «Pendientes» de Juan José (el PR de JJ-7 sigue abierto: no lo quites). Haz lo mismo, con cuidado, con
las líneas largas de otros (Daniel, Camila, Andrés, José) solo si hace falta para llegar a ≤ 150: resumir, no eliminar.

Agrega lo de JJ-6:
- **Estado:** JJ-6 (evaluación de negocio de M3) en `dev/juanjose`, pendiente de PR: etapa de `run.py m3` (bloque `negocio` en
  `base.yaml`; `configs/m3/negocio.yaml` corre solo el negocio sobre lo guardado; la demo no lo corre) → `src/m3_recomendacion/negocio.py`,
  salidas en `results/data/m3/negocio/` (usuarios_nuevos, concentracion, campana, usuarios_ejemplo, hipotesis_modelado) y
  H-M3-7..9 cerradas en `eda/hipotesis.json`; 5 figuras nuevas en `blog/docs/figures/m3/`; blog 07 «Evaluación y preguntas de
  negocio». `base.yaml` 144,5 s (arnés 86,1 + negocio 52,9); demo 22,6 s.
  Cifras: usuarios nuevos (30 × 100): acierto@10 popularidad 0,0103, red 0,0123, contenido 0,0120, aleatorio 0,0067 (azar 0,0100,
  error 0,0099): ninguna se distingue del azar. Concentración (K = 5): cobertura red 0,016 / MF 0,068 / popularidad 0,018; la red de la
  app pone 49,9 % del top-5 en Taj Mahal (2,61 × su demanda de prueba). Campaña: Jaipur City, 200 de 999 usuarios, 39,4 conversiones
  esperadas [IC 23,8–61,7; predictivo 20–64] frente a 35,0 al azar; lift 0,022 con IC que incluye 0. H-M3-7 confirmada (depende del
  mínimo 0,003), H-M3-8 confirmada (por construcción), H-M3-9 refutada. Revisado por revisor-spec, auditor-fugas (SIN FUGA, 11 de 12
  mutantes), verificador-matematico (3 pasadas) y revisor-calidad (3 pasadas).
- **Decisiones vigentes:** M3 [DECIDIDO, Juan José, 29-nov; `juanjose.md` §3.3, D26–D30]: etapa de negocio en `run.py m3`; D26
  usuarios nuevos = 100 de prueba × 30 repeticiones sin su train ni validación, 4 estrategias (popularidad, red sin id, contenido,
  aleatorio); D26c emparejamiento léxico preferencia→tipo DECIDIDO; D27 concentración con pertenencia fraccional en empates y
  holguras paramétricas; D28 campaña de un LUGAR (el menos recomendado frente a su demanda de train), top-20 %, tasa de validación con
  Wilson; D29 cinco usuarios por roles; D30 regla de JJ-2 con efecto mínimo 0,003 para H-M3-7..9.
- **Avisos:** volver a correr `run.py m3-eda` devuelve H-M3-7..9 a «pendiente» hasta correr `run.py m3 --config configs/m3/negocio.yaml`.
- **Pendientes de Juan José:** PR de JJ-6 (con `negocio.py`, `tests/test_negocio_m3.py`, la sección `test_jj6_*` de `test_fuga_m3.py`,
  configs, `results/data/m3/negocio/*`, `eda/hipotesis.json`, `summary.json` y `semillas/*` (solo tiempos), las 5 figuras, el blog y
  `alucinaciones/{prompts,evidencias}/JJ-6*`); decidir lo [PROPUESTO] de JJ-6 (`juanjose.md` §3.3: regla de contenido, comprobación de
  la campaña en prueba, «contenido + popularidad» como recomendación para nuevos, etc.); revisar los comentarios `revisar` del blog 07;
  `tolerancia_limite` 0,005 de `eda.yaml` es mayor que el mínimo 0,003 de D30 (la marca `en_el_limite` no discrimina); refactores no
  bloqueantes de revisor-calidad (partir `negocio.py`, firmas largas, `PreferenciasPopularidad`, acoplamiento experimento↔negocio).
- **Cacería:** candidatos de JJ-6 (5): «la red es algo menos concentrada que la MF» (Matemáticas; redactor Sonnet); «“confirmada”
  significa que no se refuta» (Conceptos; redactor); «la popularidad es la única por debajo del esperado» (Matemáticas, menor;
  redactor); «algún lugar supera su demanda por azar» con holgura 1,0, que es una identidad (Matemáticas; redactor); «la red (semilla
  0) pone el 5 % en Jaipur» (era la media de 30 semillas; orquestador Opus, menor). Evidencia en `alucinaciones/evidencias/JJ-6/`.
- **Bitácora (arriba):** «2026-11-29 · Juan José · JJ-6 ✅: evaluación de negocio de M3 (usuarios nuevos, concentración, campaña,
  5 usuarios, H-M3-7..9), etapa de `run.py m3`, 5 figuras y blog 07; D26–D30; 5 candidatos.»

## Entrega
`wc -l docs/MEMORIA.md` (≤ 150) y la lista de lo que resumiste de otros compañeros (para que Juan José lo revise).
