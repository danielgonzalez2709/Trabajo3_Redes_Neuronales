# JO-8 — prompts literales, 2026-11-30

## Mensajes de José a la sesión principal (Opus 5.5)
1. «Continuemos con JO-8. En que consiste? explicalo de manera practica y sencilla. Elabora el plan de implementación y
   explicalo de igual manera»
2. «Yo pondría turning sin alerta. Que opinas?» (la sesión principal coincide, citando la definición de la fuente)
3. «Dale, 5 como principal y arrancá con el plan» (aprueba c = 5 y sensibilidad 1, 2, 10; D8–D11 de `jose.md` §3.4)

## Prompt de la sesión principal a `analista-experimentos` (Sonnet)

Tarea JO-8 del Trabajo 3 (módulo M2, conducción distractiva; responsable José; rama `dev/jose`, ya en ella). Idioma del
proyecto: español neutro y profesional en código, comentarios, docstrings y textos (sin regionalismos). No hagas commits ni
push: la sesión principal los hace.

### Lee SOLO esto antes de empezar
- `CLAUDE.md` (reglas del proyecto) y `docs/MEMORIA.md` (avisos de M2).
- `docs/spec/partes/jose.md`: §3.0, §3.3 D13–D15 (salidas de JO-6), **§3.4 completo, en especial D8–D11 de JO-8** (y D1, D7
  de JO-7), §4 (fila JO-8) y §5.
- `docs/spec/SPEC.md`: §0, §3, §4.1, §5.5, §5.6, §5.9, §5.10 y del Anexo: «Módulo 2» → intro, «Preguntas de negocio» 1–3 y
  «Figuras mínimas del módulo».
- Código a reutilizar (no reescribir): `src/m2_conduccion/{experimento.py,interpretabilidad.py,semillas.py,redes.py,datos.py}`
  (despacho `ETAPAS`, carga del modelo final y verificación de SHA-256 que ya hace JO-7, predicción por lotes),
  `configs/m2/interpretabilidad.yaml` (patrón de config), `src/viz/figs_m2.py`, `src/viz/{paleta,estilo}.py`,
  `src/comun/seeds.py`.
- Insumos: `models/m2/ajuste_fino.pt`, `configs/m2/semillas_ajuste_fino.yaml`,
  `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv` (id, clase, prediccion, p_<clase>),
  `results/data/m2/semillas/ajuste_fino_seed0.json`, `data/processed/m2/indice.csv` (`split`), imágenes en
  `data/processed/m2/imagenes/`.

### Decisiones ya tomadas (no las cambies; si alguna no se puede cumplir, detente y repórtalo)
- D8 «sin alerta» = safe_driving, turning; «con alerta» = texting_phone, talking_phone, other_activities.
- D9 P(con alerta) = suma de las probabilidades de las clases «con alerta»; alerta si P ≥ umbral; unidad = imagen.
- D10 mejor modelo = ajuste fino semilla 0, sin reentrenar. Umbral elegido SOLO con predicciones de validación (calcúlalas en
  CPU con el mismo preprocesado y la misma carga que JO-7). Prueba: CSV oficial de JO-6, evaluada una vez con el umbral ya
  elegido, más la curva completa para la tabla.
- D11 costo = FA + c·ND por 1.000 imágenes, c = 5 principal; sensibilidad c ∈ {1, 2, 10}.

### Qué construir (prueba primero, luego código)
1. `tests/test_alertas_m2.py` primero, con casos a mano: agrupación (todas las clases cubiertas, ninguna en ambos grupos,
   leída de la config), puntaje (suma de probabilidades), conteos FA/ND/VP/VN y su escala por 1.000 imágenes, umbral de
   costo mínimo en una rejilla pequeña calculado a mano (incluido el desempate), y una guarda de que la elección del umbral no
   lee ninguna fila de `split == test` (por ejemplo, alterando las predicciones de prueba y comprobando que el umbral no cambia).
2. `src/m2_conduccion/alertas.py` + etapa `alertas` en `ETAPAS` de `experimento.py` + `configs/m2/alertas.yaml` (todo
   parámetro ahí: agrupación, rejilla de umbrales 0,01…0,99 paso 0,01, c principal y de sensibilidad, regla de desempate
   — ante empate de costo, el umbral MAYOR, que da menos alertas —, umbrales de la tabla para el blog: 0,1 … 0,9, rutas).
   Comando: `.venv/bin/python run.py m2 --config configs/m2/alertas.yaml` (CPU). No toques `run.py` (es compartido).
3. Salidas en `results/data/m2/alertas/`: `predicciones_validacion.csv` (mismo formato que el de prueba), `curva_validacion.csv`
   y `curva_prueba.csv` (por umbral: VP, FP, VN, FN, FA y ND por 1.000 imágenes, sensibilidad y especificidad de «con alerta»,
   costo para cada c), `resumen.json` (agrupación, umbral elegido por cada c, sus cifras en validación y en prueba, tasa de
   «con alerta» en validación y en prueba, SHA-256 de los insumos, tiempo y dispositivo).
4. Figura mínima en `src/viz/figs_m2.py` (vía `run.py figures`): FA y ND por 1.000 imágenes frente al umbral (prueba), con
   el umbral elegido marcado y, si se lee bien, la curva de validación en trazo tenue. Destino `blog/docs/figures/m2/`.
   Si `run.py figures` reescribe PNG ajenos (M1/M3 u otras de M2), restáuralos con `git checkout -- <archivo>`.
5. Borrador de apoyo para el blog en `docs/investigacion/JO-8_negocio.md`: (a) tabla por 1.000 imágenes de prueba en los
   umbrales 0,1…0,9 y el elegido; (b) qué errores de clase se vuelven ND y FA con la agrupación (cruce de la matriz de
   confusión de prueba con D8, con conteos); (c) puntos de generalización y medidas preventivas SOLO como hechos medidos en
   el repo (clases más frecuentes, errores dominantes, fuga residual por conductor de `results/data/m2/particion/resumen.json`)
   con preguntas abiertas para José. Nada de cifras, normas o estudios externos: si hace falta uno, `TODO(cita)`.

### Prohibido
- Elegir o ajustar nada con la prueba. Inventar datos, normas o referencias. Cambiar la spec. Tocar archivos fuera de M2
  (salvo restaurar los que reescriba `run.py figures`). Pisar `results/data/m2/` fuera de `alertas/`.

### Aceptación
- `pytest tests/test_alertas_m2.py` en verde y el resto de pruebas de M2 sin romper (`pytest tests -k m2`).
- El comando corre en CPU y escribe las salidas; tabla por 1.000 imágenes y umbral justificado por costo con c = 5.

### Entrega (respuesta final, breve)
Archivos creados o cambiados; comando y tiempo; umbral elegido por cada c con FA y ND por 1.000 imágenes en validación y en
prueba; resultado de las pruebas; todo lo que te pareció sospechoso; cualquier [PROPUESTO] que necesite decisión de José.
