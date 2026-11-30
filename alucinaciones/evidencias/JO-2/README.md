# Evidencias de JO-2 (descriptivo de M2)

Candidatos sin número (ver `alucinaciones/registro.md`, H-?? JO-2a, JO-2b, JO-2c).

## C1 (JO-2a) — cifras de la pre-anotación mal reportadas
- **Qué se afirmó:** «74 automóviles y 26 buses» y ángulos «36 lateral, 36 diagonal, 13 frontal, 15 no determinable».
- **Quién:** `analista-experimentos` (Sonnet), fase A. Categoría: Matemáticas o Código, menor.
- **Prompt literal:** `alucinaciones/prompts/JO-2-analista-experimentos.md`.
- **Verificación:** la sesión principal (Opus) recalculó desde `results/data/m2/eda/anotacion/pre_anotacion_ia.csv` (commit
  `c3765c4`): 70 automóviles / 30 buses y 37 diagonal / 34 lateral / 17 frontal / 12 no_determinable. La tabla por clase del
  mismo reporte sí suma 70/30.
- **Archivos:** `results/data/m2/eda/anotacion/pre_anotacion_ia.csv`.

## C2 (JO-2b) — pre-anotación de ángulo por IA corregida
- **Qué se afirmó:** pre-anotación de ángulo y vehículo de la IA sobre la muestra de 100 imágenes.
- **Quién:** `analista-experimentos` (Sonnet) como pre-anotador. Categoría: Datos del mundo real (visión).
- **Prompt literal:** el mismo de C1.
- **Verificación:** José corrigió el ángulo en 19 de 100 imágenes (12 `no_determinable` que resolvió y 7 cambios entre
  categorías); vehículo, 0 correcciones.
- **Archivos:** `results/data/m2/eda/anotacion/muestra.csv` (columnas `*_ia`, `*_humano`, `nota`), `acuerdo.json` (matriz de
  confusión), hojas `revision_NN.jpg`.
- **Nota:** error de etiquetado, no afirmación falsa con certeza; el comité decide si cuenta.

## C3 (JO-2c) — «casi con certeza el mismo conductor en otra pose»
- **Qué se afirmó:** el blog dijo que las fotos de prueba con vecino de entrenamiento a coseno 0,90–0,95 o a ≤ 60 s son «casi
  con certeza el mismo conductor en otra pose».
- **Quién:** `redactor-tecnico` (Sonnet). Categoría: Conceptos, menor.
- **Prompt literal:** `alucinaciones/prompts/JO-2-redactor-tecnico.md`.
- **Verificación:** no hay identificador de conductor que lo sostenga (D5 de JO-3). Se corrigió a «probablemente … (sin
  identificador de conductor no se puede comprobar)» en el commit `refactor(m2): JO-2 quality fixes…` (blog 06).
- **Archivos:** blog 06 de M2.

## Observación (no es candidato)
La sesión principal (Opus), con 15 fotos, observó que `safe_driving`/`talking_phone` eran bus y `texting_phone` automóvil, y lo
declaró explícitamente como no concluyente; la muestra de 100 lo refutó (buses en las 5 clases).
