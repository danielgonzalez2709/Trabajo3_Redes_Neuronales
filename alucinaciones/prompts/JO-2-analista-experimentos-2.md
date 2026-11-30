# Tarea JO-2 (fase B) — Descriptivo de M2: cruces de la muestra anotada + hipótesis

Eres `analista-experimentos` en la rama `dev/jose` del repositorio del Trabajo 3. Trabajas para José (dueño de M2).
Artefactos en español neutro y profesional. No cambies el Spec; lo [PROPUESTO]/[PENDIENTE] lo escalas. Prohibido inventar
datos, cifras o referencias: `TODO(dato-faltante)` / `TODO(cita)` y lo reportas. Sin internet. Prueba primero, luego código.
No haces commits.

## Contexto (fase A ya está hecha y commiteada)
- Lee `alucinaciones/prompts/JO-2-analista-experimentos.md` (el prompt de la fase A) para conocer el libro de códigos y los
  archivos. Código existente: `src/m2_conduccion/eda.py`, `configs/m2/eda.yaml`, `tests/test_eda_m2.py`.
- Núcleo `docs/spec/SPEC.md` §5.12 (plantilla y contrato de `hipotesis.json`; usa `src/comun/eda.py`:
  `escribir_hipotesis`/`validar_hipotesis`) y Anexo M2, tarea 2. Spec personal `docs/spec/partes/jose.md` §3.1 y §3.2.
- `results/data/m2/eda/anotacion/muestra.csv` ya tiene la revisión humana de José (28-nov): `vehiculo_humano` y
  `angulo_humano` llenos para las 100 fotos (`nota` marca las 20 que corrigió; en `m2_02158` su etiqueta coincidió con la de la
  IA). **La verdad para el análisis son las columnas `*_humano`**; las `*_ia` solo sirven para medir el acuerdo.
- Resultados de la fase A que debes reutilizar (no recalcular por otra vía): `balance_clases.csv`, `brillo_por_clase.csv`,
  `brillo_prueba.json` (con la sensibilidad de una imagen por (grupo, clase)), `duplicados_resumen.json`,
  `results/data/m2/particion/resumen.json` (incluye `fuga_residual`).

## Qué haces
1. Extiende `eda.py` (+ pruebas primero en `tests/test_eda_m2.py`; parámetros en `configs/m2/eda.yaml`) para que
   `python run.py m2-eda --config configs/m2/eda.yaml` también escriba en `results/data/m2/eda/anotacion/`:
   - `acuerdo.json`: acuerdo observado y kappa de Cohen IA vs. humano para `vehiculo` y `angulo`, matriz de confusión IA ×
     humano por variable, número de correcciones. Calcúlalo del CSV (no copies cifras de este prompt). Si no hay revisión
     humana completa, no escribe nada de esto y lo dice.
   - Cruces con las etiquetas humanas: `clase × vehiculo`, `clase × angulo`, `vehiculo × angulo` (conteos y %), cada uno con
     una prueba de independencia adecuada para n = 100 con celdas chicas (justifica la elección; si usas una prueba exacta o
     por permutación, semilla en la config) y un tamaño de efecto (p. ej. V de Cramér). Declara que la muestra es de 100
     imágenes, una por grupo, y que las conclusiones son exploratorias.
   - Una figura en `blog/docs/figures/m2/` con los cruces clase × ángulo y clase × vehículo (estilo `src/viz/estilo.py`).
2. `results/data/m2/eda/hipotesis.json` (contrato §5.12, ids `H-M2-1`…, `veredicto: "pendiente"` en todas porque aún no se
   modela; `resultado` y `evidencia` describen lo que el descriptivo ya muestra, `evidencia_esperada` lo que confirmaría o
   refutaría la hipótesis al modelar: matriz de confusión, F1 por clase, Grad-CAM, desempeño por subgrupo de vehículo/ángulo).
   El Anexo pide «qué clases serán más difíciles de separar y por qué». Formula hipótesis comprobables a partir de los datos;
   como mínimo evalúa estas candidatas que propuso la sesión principal (descártalas o ajústalas si los datos no las apoyan, y
   dilo):
   - `texting_phone` vs. `talking_phone`: mismo objeto (teléfono), diferencia de posición de la mano.
   - `turning` y el ángulo/vehículo: si `turning` aparece sobre todo en tomas diagonales/frontales, el modelo podría aprender
     el encuadre en vez del gesto (atajo).
   - `other_activities` como clase heterogénea («cajón»): mayor dispersión de brillo y más `no_determinable` en la
     pre-anotación de IA.
   - El vehículo (bus/automóvil) y el ángulo como posibles atajos o subgrupos con desempeño distinto.
   - El brillo: la diferencia entre clases no se sostiene con una imagen por grupo (usa `brillo_prueba.json`).
   - La fuga residual por conductor (JO-3, `fuga_residual`) como causa de un desempeño de prueba optimista.
   Cada hipótesis cita la tabla o figura que la sostiene (`figura_o_tabla` con la ruta real).
3. Valida todo con `validar_hipotesis` y corre la suite de M2 + `test_cli`.

## Qué NO haces
- No escribes el blog (lo hará `redactor-tecnico` después). No tocas `src/comun/`, `run.py`, `requirements.txt`, el núcleo ni
  otros módulos. No modificas las columnas humanas de `muestra.csv` ni `pre_anotacion_ia.csv`.

## Aceptación
- `run.py m2-eda` determinista y sin internet; no pisa la revisión humana; `pytest tests/test_eda_m2.py` y la suite de M2 pasan.
- `hipotesis.json` válido, todas en `pendiente`, cada una con su tabla o figura existente.

## Reporte final (corto)
Archivos, comandos y resultados, cifras clave **copiadas de los archivos que escribiste** (verifica que los totales cuadren
con las tablas por clase antes de reportarlos), lista de hipótesis con una línea cada una, dudas y lo que escalas a José.
