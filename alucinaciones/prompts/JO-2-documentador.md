# Cierre JO-2 — documentador

Eres `documentador`. Tareas mecánicas de cierre de JO-2 (descriptivo de M2, José, terminado el 28-nov-2026 en `dev/jose`).
No decides nada ni redactas contenido técnico nuevo: usa solo lo que está aquí y en los archivos citados. Sin commits.
Artefactos en español neutro.

## 1. `docs/spec/PLAN.md`
Fila del Mié 25, columna de José: `⬜ JO-2 descriptivo` → `✅ **JO-2** descriptivo (28-nov)`.

## 2. `docs/spec/partes/jose.md`
- Tabla de tareas §4, fila JO-2: estado `✅ 28-nov`.
- Al final de §3.1 agrega un bloque **[DECIDIDO, José, 28-nov] (JO-2).** con:
  - D6. Ángulo y tipo de vehículo (la fuente no los etiqueta, F-42): muestra de 100 imágenes, 20 por clase, una por
    `grupo_duplicado` y sin grupos compartidos entre clases, semilla 2026 (`configs/m2/eda.yaml`, `muestra`).
  - D7. Libro de códigos (`results/data/m2/eda/anotacion/libro_codigos.json`): `vehiculo` ∈ {bus, automovil, no_determinable};
    `angulo` ∈ {lateral, diagonal, frontal, no_determinable}, con los criterios del archivo.
  - D8. Pre-anotación por IA (a ciegas respecto a la clase) revisada por José; la revisión no fue ciega a la clase (hojas
    agrupadas por clase). Las columnas `*_humano` de `muestra.csv` son la verdad del análisis; acuerdo y κ en `acuerdo.json`.
    Limitaciones declaradas en el blog: anclaje, sin segundo anotador, marginales no representativos, n = 100 exploratorio.
  - D9. Partir `src/m2_conduccion/eda.py` (1 042 líneas) como M3 queda pospuesto (observación 1 de revisor-calidad).
  - Línea aparte **[PROPUESTO por el analista, pendiente de José]**: chi² por permutación (20 000, semilla 2026 + run_id 2),
    V de Cramér sin corrección, Fisher para contrastes 2×2 (uno de ellos, `safe_driving` × bus, post hoc y declarado), Brown-
    Forsythe para la dispersión del brillo, luminancia BT.601; `TODO(cita)` para ε² de Kruskal-Wallis y para las pruebas.
- Comando y salidas: `python run.py m2-eda --config configs/m2/eda.yaml` → `results/data/m2/eda/` (balance, resolución,
  brillo, duplicados, `hipotesis.json` con H-M2-1…7, `anotacion/`) y figuras `blog/docs/figures/m2/{balance_clases,
  brillo_por_clase,ejemplos_por_clase,cruces_clase_angulo_vehiculo}.png`.

## 3. `alucinaciones/registro.md` (candidatos, sin número, como los de JO-1/JO-3) + evidencia en `alucinaciones/evidencias/JO-2/`
Sigue el formato de los candidatos ya existentes en el registro. Crea `alucinaciones/evidencias/JO-2/README.md` con los hechos
de cada candidato (qué se afirmó, quién, prompt literal, cómo se verificó, archivos).
- **C1 (Matemáticas o Código, menor; `analista-experimentos` Sonnet, fase A).** El reporte afirmó «74 automóviles y 26 buses» y
  ángulos «36 lateral, 36 diagonal, 13 frontal, 15 no determinable», pero `results/data/m2/eda/anotacion/pre_anotacion_ia.csv`
  (commit `c3765c4`) tiene 70 automóviles / 30 buses y 37 diagonal / 34 lateral / 17 frontal / 12 no_determinable; su propia
  tabla por clase del mismo reporte sí suma 70/30. Prompt: `alucinaciones/prompts/JO-2-analista-experimentos.md`. Lo detectó
  la sesión principal (Opus) recalculando desde el CSV.
- **C2 (Datos del mundo real, visión; `analista-experimentos` Sonnet como pre-anotador).** La pre-anotación de ángulo de la IA
  fue corregida por José en 19 de 100 imágenes (12 `no_determinable` que José resolvió y 7 cambios entre categorías); vehículo
  0 correcciones. Evidencia: `muestra.csv` (columnas `*_ia`, `*_humano`, `nota`), `acuerdo.json` (matriz de confusión),
  hojas `revision_NN.jpg`. Prompt: el mismo de C1. Nota: es error de etiquetado, no afirmación falsa con certeza; el comité
  decide si cuenta.
- **C3 (Conceptos, menor; `redactor-tecnico` Sonnet).** El blog afirmó que las fotos de prueba con vecino de entrenamiento a
  coseno 0,90–0,95 o a ≤ 60 s son «casi con certeza el mismo conductor en otra pose», sin identificador de conductor que lo
  sostenga (D5 de JO-3); se corrigió a «probablemente … (sin identificador de conductor no se puede comprobar)». Prompt:
  `alucinaciones/prompts/JO-2-redactor-tecnico.md`; corrección en el commit `refactor(m2): JO-2 quality fixes…` (blog 06).
- **Observación, no candidato:** la sesión principal (Opus), con 15 fotos, observó que `safe_driving`/`talking_phone` eran
  bus y `texting_phone` automóvil, y lo declaró explícitamente como no concluyente; la muestra de 100 lo refutó (buses en las 5
  clases). Regístralo como nota, no como alucinación.

## 4. `docs/MEMORIA.md` (≤ 150 líneas; sigue el estilo existente)
- **Estado:** nuevo ítem JO-2 terminado en `dev/jose` el sáb 28, pendiente de PR (junto con JO-1 y JO-3): comando, salidas,
  cifras clave: balance 16,3–23,1 % (razón 1,42); brillo Kruskal-Wallis p = 3,0e-39 con todas las imágenes pero p = 0,081 con
  una por (grupo, clase); muestra anotada de 100 (pre-anotación IA + revisión de José): acuerdo vehículo 1,00, ángulo 0,81
  (κ 0,72, 19 correcciones); vehículo × ángulo asociado (V 0,43, p 0,0001), clase × vehículo y clase × ángulo no significativos;
  7 hipótesis H-M2-1…7 en `pendiente` (par más difícil `talking_phone`–`texting_phone`, 5 895 de 17 952 pares casi duplicados
  entre clases). Revisado por revisor-spec (aprobado con observaciones, aplicadas) y revisor-calidad (aprobado con observaciones;
  2 y 3 aplicadas, partición del archivo pospuesta). Blog 06: «Análisis descriptivo» y «Partición».
- **Decisiones vigentes:** línea M2 [DECIDIDO, José, 28-nov; `jose.md` §3.1] JO-2 D6–D9 (resumen de una línea). Además, quita
  el bloque duplicado «M2 [DECIDIDO, José, 27–28-nov; `jose.md` §3.2] JO-3 (D1–D9)…» que hoy aparece dos veces (deja uno).
- **Avisos:** el PR de JO-2 debe incluir `configs/m2/eda.yaml` y `results/data/m2/eda/` (con `anotacion/`), que las pruebas leen.
  Las citas de Afridi (conjunto y artículo) no están en `blog/references.bib` (`TODO(cita)` en el blog 06); el `.bib` es
  compartido → PR o coordinar con Juan José.
- **Pendientes (José):** quitar «JO-2 como siguiente tarea»; agregar: resolver los 5 comentarios `<!-- revisar: José -->` del blog
  06; decidir lo [PROPUESTO] del análisis; partir `eda.py` si sobra tiempo; siguiente tarea JO-4.
- **Cacería:** agrega los 3 candidatos de JO-2 (C1–C3, una línea cada uno) y la evidencia en `alucinaciones/evidencias/JO-2/`.
- **Bitácora:** línea nueva arriba: `2026-11-28 · José · JO-2 ✅: descriptivo de M2 (balance, brillo con y sin duplicados, muestra
  de 100 pre-anotada por IA y revisada, 7 hipótesis), blog 06 descriptivo + partición; D6–D9; 3 candidatos a la cacería.`

Reporte: archivos tocados y número de líneas final de MEMORIA.
