# JO-5 — prompt literal de la sesión principal (Opus 5.5) al documentador, 2026-11-29

Cierre documental de JO-5 (M2: CNN propia + ajuste fino + búsqueda Optuna). Rama `dev/jose`, repo en el directorio actual.
Español neutro. Tarea mecánica: no decidas ni redactes contenido técnico nuevo; usa solo los datos de abajo. Commit
convencional `docs(m2): JO-5 closed; MEMORIA and PLAN` sin atribución; sin push.

1. `docs/spec/PLAN.md`: en la fila «Jue 26», columna de José, `⬜ JO-5 CNN + ajuste fino` → `✅ **JO-5** CNN + ajuste fino +
   búsqueda (29-nov)`; en la fila «Vie 27», `⬜ JO-5 búsqueda` → `✅ JO-5 búsqueda (29-nov)`. No toques otras columnas.
2. `docs/spec/partes/jose.md` §4, fila JO-5: estado `⬜` → `✅ 29-nov`.
3. `docs/MEMORIA.md` (≤ 150 líneas; hoy ~96):
   - Estado: debajo de la línea «M2 (José, PR #14)», añade una línea: «**M2 (José, `dev/jose`, pendiente de PR):** JO-5
     (`run.py m2 --config configs/m2/cnn_propia.yaml` y `configs/m2/ajuste_fino.yaml`, etapa `busqueda`; Optuna TPE semilla 2026,
     F1 macro de validación; RTX 3050 Ti): ajuste fino ResNet-18 0,826 (10 ensayos, sin bordes; todo descongelado, aumento
     fuerte, AdamW); CNN propia 0,554 (ronda 2, sin bordes; ronda 1 0,520 con lr en el borde → D10 amplió el espacio;
     presupuesto declarado 30 = 15 + 15). Salidas: `results/data/m2/hpo_ensayos.json` (+ `_cnn_propia_ronda1.json`),
     `arquitectura/`, `curvas/`; hiperparámetros elegidos en las configs. Prueba no se tocó.»
   - Decisiones vigentes: tras la línea de JO-4 («M2 [DECIDIDO por la sesión principal por delegación de José, 29-nov …] JO-4»
     o su equivalente), añade: «M2 [DECIDIDO, José, 29-nov; `jose.md` §3.3, D1–D10] JO-5: 224 px con normalización de ImageNet;
     CNN propia conv–BN–ReLU–pool con cabeza GAP + dropout + lineal; ajuste fino ResNet-18 local (descongelar ∈ {layer4,
     layer3+layer4, todo}); aumento ∈ {ninguno, suave, fuerte} con volteo, solo en train; optimizador ∈ {AdamW, SGD} con lr
     condicionado; factor del lr de la cabeza log [1, 10]; 15/10 ensayos (+15 de la CNN en la ronda 2, D10); parada temprana
     por F1 macro de validación; AMP; prueba intacta.»
   - Avisos para el equipo, en la línea de M2 añade al final: «JO-5: con `ancho_base` 64 un ensayo tardó ~33 min (la VRAM de
     4 GB se desborda a memoria del sistema). La demo de JO-5 debe redirigir `salida.carpeta` y `salida.config_destino` (si no,
     pisa las configs versionadas); `entrada.max_por_clase` solo para la demo en CPU.»
   - Pendientes, ítem de José: quita «siguiente JO-5 (CNN propia + ajuste fino)» y añade «PR de JO-5; siguiente JO-6 (30
     semillas: `entrenar` ya devuelve `estado_mejor`; en `summary.json` la CNN declara `n_configuraciones_busqueda` = 30 aunque
     `hpo_ensayos.json` diga 15 por ronda; vigilar la varianza: el mejor ensayo de la CNN paró en la época 3); PR dedicado a
     `src/comun` para hacer pública `results._escribir_atomico` (la usa `busqueda.py`)».
   - Cacería: en la línea «Candidatos de M2 (8, …)» cambia 8 → 10 y añade «; JO-5 ×2 (orquestador, Conceptos: rango de lr común
     para AdamW y SGD; «la CNN está limitada por capacidad»)».
   - Bitácora (arriba): «2026-11-29 · José · JO-5 ✅: búsqueda de la CNN propia (2 rondas, 0,554) y del ajuste fino (0,826) en
     la GPU local; D1–D10; 2 candidatos. Merge de `main` en `dev/jose` (conflicto de MEMORIA resuelto); `.venv` con torch cu132.»
