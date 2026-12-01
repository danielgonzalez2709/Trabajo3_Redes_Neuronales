# Prompt literal — JJ-8/JJ-9 cierre, documentador (Sonnet), 2026-12-01

Actualiza `docs/MEMORIA.md` (Trabajo 3) por el cierre de JJ-8 y JJ-9 de Juan José. Reglas: ≤ 150 líneas en total (hoy está
cerca del tope: condensa SOLO entradas de M3/Juan José si hace falta; NO borres ni reescribas lo de otros integrantes); español;
no decides nada ni agregas contenido técnico nuevo más allá de lo que aquí se dice. Solo puedes editar `docs/MEMORIA.md`.

Hechos a registrar (todo verificado en la sesión):
- **Estado**, nueva viñeta «Fundamentación común y bibliografía (JJ-8, JJ-9; 1-dic; `dev/juanjose`, sin PR)»: sección 02 del blog
  escrita a partir del inventario medido en el código (`alucinaciones/evidencias/JJ-8/inventario_F1.md`; M1 desde
  `origin/dev/andres` `d4e4ab9`, sin fusionar): ReLU, sigmoide/tanh (GRU de M1), softplus (salida de M1), softmax (M2, explícita en
  prueba y app), identidad; SGD con momento 0,9 + L2 (M1 MLP), Adam + L2 acoplado (M1 GRU, M3), AdamW (M2); dropout, dropout de id
  (M3), parada temprana, BN y aumento (M2), recorte de gradiente c = 1 (M1); ejemplo de backprop (−14, −7) con autograd.
  `blog/references.bib`: 42 entradas, todas citadas y verificadas (evidencia `docs/investigacion/JJ-9_verificacion_bibliografia.md`
  y `_parteB.md`; R2 en `alucinaciones/evidencias/JJ-9/`). Revisado por verificador-matematico (2 pasadas, APROBADO),
  cazador-alucinaciones (2 pasadas, APROBADO) y revisor-spec (APROBADO CON CAMBIOS, aplicados salvo M-3/M-4).
- **Avisos para el equipo** (una viñeta corta cada uno):
  - Daniel: el hook `blog/hooks/reporte.py` reemplaza todas las apariciones de `\bibliografia`, incluidas las dos en código de
    `11-uso-ia.md` (l. 110 y 192): la lista de referencias sale 3 veces en `index.html`. Arreglar en PR (reemplazar solo la línea
    exacta de la marca + prueba de una sola lista). Además `apa.csl` (locale es) imprime los rangos de páginas con guion, no raya.
  - Camila: reemplazos hechos en tus secciones (solo marcas por claves): 03 l. 369 (se quitó el TODO del año de Hyndman, ya 2021),
    03 l. 485 (`[@presidencia2015b]`, Decreto 1075 de 2015); 05 l. 216 (`[@mintrabajo2023; @mintrabajo2026]`). Pendiente tuyo: 05
    l. 388 dice que la fecha de la Res. 264 de 2020 no es legible; JJ-9 la verificó (11-feb-2020, en `references.bib`). Con
    `presidencia2015b` el Decreto 1079 se imprime «2015b» y el 1075 «2015a» (APA ordena por título). `mineducacion2021` ahora año 2024
    y título literal «Calendario académico 2021»; `dane2024` ahora año 2025 (clave igual).
  - José: reemplazos en 06: l. 22 `[@afridi2024; @afridi2025]` (en lugar del TODO), l. 191 `[@tomczak2014]` tras ε² = H/(n−1); queda
    el TODO de Brown-Forsythe, V de Cramér, Fisher y κ de Cohen. En la sección 02 queda `revisar: José` (softmax explícita en prueba
    y app; λ de AdamW sobre BN y sesgos).
  - Andrés: la sección 02 describe M1 con la rama `dev/andres` (`d4e4ab9`); si AN-4/AN-5 cambian, repetir
    `alucinaciones/evidencias/JJ-8/r1_verificar_tablas.py`. Quedan `revisar: Andrés` (momento 0,9 fijo; filas de M1). La sección 02
    remite a «M1 — Redes neuronales para series de tiempo» (04, aún vacía) para la GRU y las pérdidas.
- **Pendientes** de Juan José (reemplaza los ítems de JJ-9 que ya se cerraron: la lista de referencias por verificar de JJ-9 se
  cumple): decidir si quedan sin cita Gini/HHI y Recall@K (TODO en 07); actualizar los `[VERIFICAR en JJ-9]` del código de M3
  (`red.py`, `referencias.py`, `eda_estadistica.py`) por las referencias ya verificadas; quitar «rama de AN-4 y AN-5, aún no en
  `main`» de las fuentes de las tablas de la sección 02 cuando se fusione AN-5; PR de JJ-8/JJ-9.
- **Cacería**: candidatos nuevos registrados por el cazador (sin número): «el 0,147 es el δ de Cliff de d = 0,20» (M3,
  Matemáticas; investigador-fuentes + orquestador; el valor es la U1 de Cohen, δ exacto 0,112); título inexistente de
  `mineducacion2021` (M1, Bibliografía, menor; CA-10c); año 2024 de `dane2024` (M1, Bibliografía, menor y discutible; DA-2a); el
  candidato condicionado de JJ-2 («no son umbrales de la literatura») queda confirmado. Del verificador-matematico (R1) 4 menores
  en la sección 02 del redactor (E1 «tres redes» con Adam; E2 AdamW «mismo factor para todos»; E3 softmax de M2 «solo implícita»;
  E4 softplus de la dispersión en ambas redes de M1). M3 sigue sin candidato de Bibliografía (Bergsma, DOI de Hu y Rendle eran
  correctos).
- **Bitácora** (línea nueva arriba): «2026-12-01 · Juan José · JJ-8 ✅ y JJ-9 ✅: fundamentación común (sección 02) desde el
  inventario del código y bibliografía APA 7 verificada (42 entradas, todas citadas); reemplazos en 03, 05, 06 y 07; 3 candidatos
  de Bibliografía/Matemáticas + 4 menores de R1.»
