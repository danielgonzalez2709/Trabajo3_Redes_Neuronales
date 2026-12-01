# AN-7d — prompts literales del orquestador (Opus 5.5), 2026-12-01

## Al `revisor-calidad` (2.ª vuelta)
Mismas reglas de AN-7b (copia `t3-an7`, solo lectura, **no abras `m1_valor_curva_costo.png`**: su lectura fue denegada; tampoco la copies). Comprueba que tu bloqueante (`main`) y tus recomendados 2, 3, 5–8 quedaron resueltos o justificados en el último commit y que el refactor no introdujo problemas. Tu recomendado 9 era incorrecto: `src/comun/cli.py:_figures` recorre
todos los `figs_*.py`. Ejecuta `pytest tests/test_valor_pronostico_m1.py`. Entrega: APROBADO o RECHAZADO con archivo:línea.

## Al `documentador`
En la copia `/home/andy/Documentos/Estudio/Universidad/SeptimoSemestre/RedesNeuronales/Trabajo_3/t3-an7` (rutas absolutas a ella), actualiza **solo** `docs/MEMORIA.md` (≤ 150 líneas) para cerrar **AN-7** (M1). Sin commits. Fuente: `docs/spec/partes/andres.md` §3.5; no inventes ni redondees distinto. (1) Estado «M1 (Andrés, AN-7 ✅, 1-dic)»:
`python -m src.m1_demanda.valor_pronostico --config configs/m1/valor_pronostico.yaml` (≈ 7 min) → `results/data/m1/valor_pronostico/`; por plan: GRU puntual 15 820 sin atender (B) y 242 vehículos-día sobrantes, GRU P90 863 y 1 666, regresión puntual 20 845 y 245, regresión P90 3 789 y 1 041; r* 0,095 (GRU) y 0,047 (regresión); con su mejor opción la GRU cuesta menos en 30 de 30 semillas en r = 0,047, 0,1 y 1 pero en 22 de 30 en r ≈ 0,16;
texto en `docs/aportes/valor_pronostico_m1.md` para AN-9. (2) Decisiones: G1–G12 (`andres.md` §3.5), con B = exceso sobre la ocupación planeada y A = sin silla. (3) Avisos: «AN-7 usa `operacion.yaml`: si Camila lo cambia, volver a correr `valor_pronostico`»; las cifras de punto vs. P90 están ahí (CA-6 no las duplica). (4) Pendientes de Andrés: AN-6, AN-9, AN-10; `perdida.cuantil`. (5) Cacería: AN-7 (Conceptos, 2; Código, 1 menor), sin número. (6) Bitácora arriba.
Si `main` ya trae una línea que lo contradiga, déjala y dilo.
