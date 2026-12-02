# PLAN — tablero global (Spec v0.1)

> Una línea por tarea. El detalle (aceptación, agente, verificador) está en la spec de cada persona (`docs/spec/partes/`).
> Pipeline por tarea: **implementador → revisor-spec → revisor-calidad → (+ verificador) → PR → Daniel fusiona**.
> Estado: ⬜ pendiente · 🟨 en curso · ✅ hecho · ⛔ bloqueado. 🧠 = tarea para `implementador-experto` (Opus).
> Entrega: **mar 1-dic, 11:59 p. m.**

**Ruta crítica:** DA-1 (mar 24, 12 m.) → DA-3 series reales de M1 (mié 25, 2 p. m.) → AN-4/AN-5 búsqueda y 30 semillas
(jue 26–sáb 28, 12 m.) → CA-6 negocio y DA-6 app M1 (sáb 28) → blog (lun 30).
**Nadie espera:** antes de cada entrega se trabaja con la serie sintética o con los JSON de juguete (núcleo §5.11).

| Día | Daniel | Camila | Andrés | José | Juan José |
|---|---|---|---|---|---|
| **Lun 23** | ✅ DA-0 spec, repo, ruleset, ramas | Lee núcleo + su spec | Lee núcleo + su spec | Lee núcleo + su spec | Lee núcleo + su spec |
| **Mar 24** | ✅ **DA-1** infraestructura (PR #1) · ✅ DA-2 crudo M1 + DIVIPOLA · ✅ **DA-3** series reales (adelantado; PR #2) · ✅ DA-4 ficha, calidad y diccionario de M1 | ✅ **CA-1** calendario (26-nov) · ✅ **CA-2** normativa y `operacion.yaml` (26-nov) | ✅ **AN-1** 🧠 partición, origen rodante, métricas (29-nov) | ✅ **JO-1** descarga, ficha, artículo (27-nov) | ✅ **JJ-1** descarga, ficha, ¿real o sintético? (25-nov) |
| **Mié 25** | (DA-3 y DA-4 entregados el mar 24) · revisión de PR · adelantar DA-5 | ✅ **CA-3** 🧠 `dimensionar()` (27-nov) · ✅ **CA-4** descriptivo M1 (26-nov) | ✅ **AN-2** 🧠 pérdidas (29-nov) · AN-1 entregado a Camila (29-nov) | ✅ **JO-2** descriptivo (28-nov) · ✅ **JO-3** 🧠 partición sin fuga (28-nov) | ✅ **JJ-2** descriptivo + caso de uso (26-nov) · ✅ **JJ-3** 🧠 partición (26-nov) · inicia JJ-8 |
| **Jue 26** | ✅ DA-5 app en Vercel (mar 24) · ✅ guion del video (mar 24) · revisión de PR | ✅ CA-4 cierre · ✅ **CA-5** modelos de referencia (29-nov) | ✅ AN-3 MLP + secuencial (29-nov) · ✅ AN-4 búsqueda (30-nov) | ✅ **JO-4** logística (29-nov) · ✅ **JO-5** CNN + ajuste fino + búsqueda (29-nov) | ✅ **JJ-4** popularidad + FC + métricas @K (27-nov) · ✅ **JJ-5** 🧠 red de dos torres (27-nov) |
| **Vie 27** | Revisión de PR · app con contratos de juguete | Apoyo a AN-5 (referencias en el mismo arnés) · hipótesis | ✅ AN-5 30 semillas (30-nov) | ✅ JO-5 búsqueda (29-nov) · ✅ JO-6 30 semillas (30-nov) | ✅ JJ-5 búsqueda y 30 semillas (27-nov) · lista de activaciones de todos |
| **Sáb 28** | ✅ DA-6 app M1 (1-dic: pronóstico real de AN-8 y `dimensionar` real con paridad) · ✅ DA-7 🧠 app M2 (1-dic: ONNX real de JO-9, CAM y umbral) · **grabación del video** | ✅ **CA-6** negocio 1, 2, 4 (1-dic) · ✅ CA-7 figuras (1-dic) · ✅ CA-8 export (1-dic, con AN-8) | ✅ AN-5 entregado (30-nov) · ✅ AN-6 figuras (1-dic) · ✅ AN-7 negocio 3 (1-dic) · ✅ AN-8 export (1-dic) | ✅ JO-7 🧠 Grad-CAM (30-nov) · ✅ JO-8 alertas (30-nov) · ✅ JO-9 ONNX (1-dic) | ✅ JJ-6 negocio (29-nov) · ✅ JJ-7 export (28-nov) |
| **Dom 29** | ✅ DA-7 app M2 · ✅ DA-8 app M3 (29-nov) · ✅ DA-11 notebook 00 (1-dic: M1, M2 y M3 en vivo; 51 s, 73 s y 15 s) · ✅ DA-12 uso de IA (29-nov) | ✅ **CA-9** notebooks (29-nov) · ✅ **CA-10** blog + ética (1-dic) | ✅ AN-9 blog (1-dic) · ✅ AN-10 cacería (1-dic) | ✅ JO-10 demo (1-dic) · ✅ JO-11 blog (1-dic) | ✅ JJ-8 fundamentación (1-dic) · ✅ JJ-9 APA (1-dic) · ✅ JJ-10 (30-nov) |
| **Lun 30** | 🟨 DA-9 blog (00 con M1, 01, 08, 09, 11 y 13 listos; anexos A–C con el detalle; 09 «Discusión» 1-dic) · app final · 🟨 DA-10 video (Remotion listo, faltan clips) | Video individual · fichas | AN-10 cierre · video individual | Video individual · fichas | ⬜ **JJ-11 clon limpio** · video individual |
| **Mar 1** | **Entrega** | | | | |

**Hasta el dom 29 a las 8 p. m., todos:** ≥ 1 hallazgo (o verificación documentada) en `alucinaciones/registro.md`, ética de su
módulo a Camila, secciones del blog a Daniel.

## Cierre (todos)
| ID | Tarea | Fecha | Responsable | Estado |
|---|---|---|---|---|
| T.1 | Cacería: ≥ 5 hallazgos, ≥ 3 categorías, ≥ 1 por módulo | dom 29 | Andrés + cazador-alucinaciones | ⬜ |
| T.2 | Auditoría de entregables contra el Anexo | lun 30 | Daniel + auditor-entregables | ⬜ |
| T.3 | Clon limpio en otra máquina | lun 30 | Juan José + auditor-reproducibilidad | ⬜ |
| T.4 | Videos individuales (2–3 min con evidencia) | lun 30 | cada uno | ⬜ |
| T.5 | Fichas de estudio + predicciones verificadas | lun 30 | tutor-sustentacion + todos | ⬜ |
| T.6 | **Entrega** | **mar 1-dic** | todos | ⬜ |
| T.7 | Simulacro de sustentación | antes de la sustentación | todos | ⬜ |
