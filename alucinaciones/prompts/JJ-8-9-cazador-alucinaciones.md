# Prompt literal — JJ-9 B4 + R2, cazador-alucinaciones (Opus), 2026-11-30

Tareas JJ-9 (paso B4, cacería de Bibliografía) y revisión R2 de JJ-8 y JJ-9 (Trabajo 3; te dirige Juan José; rama
dev/juanjose). Verificador ADVERSARIAL e independiente. Puedes escribir SOLO en: `alucinaciones/registro.md` (agregar
candidatos al final de «Hallazgos» y actualizar la fila de Bibliografía de la tabla «Cobertura»; no borres ni cambies lo de
otros, salvo el estado del candidato condicionado de JJ-2 descrito abajo), `alucinaciones/evidencias/JJ-9/` (guiones, salidas,
capturas de texto) y tu informe `alucinaciones/evidencias/JJ-9/r2_cazador.md`. NO edites el blog, `references.bib` ni el código:
propone las correcciones en tu informe. Sin commits. Python: `.venv\Scripts\python`.

## Reglas del enunciado
- Bibliografía: «Todas las referencias deben existir, ser verificables y estar citadas en el texto. Una referencia inexistente
  se penaliza.»
- Cacería, categoría **Bibliografía**: «referencias inexistentes, autores o años equivocados, DOI que no resuelven». Para cada
  hallazgo, los 6 puntos: 1. prompt literal; 2. parte relevante de la respuesta de la IA; 3. cómo se sospechó; 4. evidencia
  (derivación, experimento o fuente primaria); 5. corrección; 6. lección aprendida. «Un hallazgo inventado o sin evidencia se
  penaliza más que un hallazgo faltante.» Solo cuenta si hay prompt literal guardado en `alucinaciones/prompts/` y la salida de la
  IA guardada (prompt, evidencia o commit). Si no hay prompt literal, dilo y no lo registres como hallazgo (a lo sumo como nota).
- Formato del registro: copia el de las entradas existentes (`### H-?? (JJ-9) — «…»` con módulo / categoría / quién lo
  encontró, los puntos 1–6 y estado «candidato»).

## R2.a — cada referencia del `.bib` contra la evidencia
`blog/references.bib` tiene 41 entradas, todas citadas (lo comprobé con el hook). Evidencia de verificación:
`docs/investigacion/JJ-9_verificacion_bibliografia.md` (parte A, métodos) y `..._parteB.md` (parte B). Para CADA entrada:
- resuelve tú mismo cada DOI (`curl -sIL https://doi.org/<doi>` y Crossref/DataCite `api.crossref.org/works/<doi>`) y compara
  autores (orden), año, título, revista/actas, volumen, número, páginas con la entrada; para las que solo tienen URL, comprueba
  que responde y que la página corresponde (guarda la salida en `alucinaciones/evidencias/JJ-9/`);
- revisa en particular los puntos que el investigador dejó parciales o corregidos: `holm1979` (JSTOR no abrió; intenta JSTOR,
  la página de Wiley/Scandinavian Journal of Statistics o un registro bibliográfico confiable), `rendle2009` (páginas 460–469 en
  PMLR R7 frente a 452–461 de las actas de AUAI), `romano2006` (copia del Internet Archive; el original da 404), `bergsma2013`
  (título con V y T), `afridi2024`/`afridi2025` (orden y forma de los nombres), `dane2024` (año corregido a 2025),
  `mineducacion2021` (año 2024 y título), `mintransporte2020` (fecha 11-feb-2020), `mintrabajo2023` (solo año),
  `tomczak2014` (que la fórmula equivalga a H/(n−1)), `goodfellow2016` (2016 frente a 2017);
- comprueba que cada cita del texto respalda lo que se le atribuye: en `blog/secciones/07-m3-recomendacion.md`, la frase nueva
  «El 0,147 es el δ de Cliff que corresponde a un d de Cohen de 0,20 entre dos distribuciones normales [@romano2006]; la V de
  Cramér se corrige por sesgo como propone @bergsma2013» (contrasta la fórmula de `src/m3_recomendacion/eda_estadistica.py`,
  `v_corregida_por_lotes`, con la de Bergsma si logras ver la fuente; si no, dilo), Holm, NDCG (Järvelin y Kekäläinen),
  cobertura (Ge et al.), Hu et al., Rendle et al., Optuna, TPE, t-SNE, Wilson y las licencias; en
  `blog/secciones/06-m2-conduccion.md`, Tomczak y Tomczak para ε² y los dos de Afridi; en `05-m1-operacion.md`, los dos del
  Ministerio del Trabajo; en `02-fundamentos-comunes.md`, cada clave (Rumelhart et al. para retropropagación, Goodfellow et al.,
  Paszke et al. para autograd, Sutskever et al. para momento, Kingma y Ba, Loshchilov y Hutter, Srivastava et al., Prechelt,
  Ioffe y Szegedy, Pascanu et al. para recorte por norma);
- mira la lista renderizada (APA 7): construye el blog con
  `.venv\Scripts\python -m mkdocs build --strict -f blog/mkdocs.yml -d <carpeta temporal fuera del repo>` y revisa la sección
  «Referencias» de `index.html` (formato APA 7: autores, año, título en mayúscula de oración, cursivas, DOI como URL).

## R2.b — afirmaciones técnicas de la sección 02
Cada cifra o afirmación técnica de `blog/secciones/02-fundamentos-comunes.md` contra el código y las fuentes (inventario en
`alucinaciones/evidencias/JJ-8/inventario_F1.md`; M1 está en `origin/dev/andres`, léelo con `git show origin/dev/andres:<ruta>`).
El verificador-matematico está revisando en paralelo las ecuaciones; tú céntrate en afirmaciones sobre el código, PyTorch y la
literatura (p. ej. «PyTorch toma 0 como derivada de ReLU en 0», «v₁ = g₁ en SGD», «AdamW: θ(1 − ηλ)», «nn.Dropout invertido»,
«el regularizador de BN es secundario», «Loshchilov y Hutter: en Adam con L2 los pesos con gradiente grande se regularizan
menos»). Si algo no se sostiene, propone el texto corregido.

## R2.c — Decreto 1075 de 2015 (marca de M1)
`blog/secciones/03-m1-datos-descriptivo.md` línea ~485 tiene `TODO(cita): título, fecha y URL oficial del Decreto 1075 de 2015`.
Verifica en fuente oficial (Función Pública, Secretaría del Senado o Ministerio de Educación) título exacto, fecha de
expedición, Diario Oficial y URL, y que contenga el art. 2.4.3.4.1 (calendario académico). Entrega el BibTeX propuesto
(`@misc`, autor `{{Presidencia de la República de Colombia}}`, clave `presidencia2015b`, con `url` y `urldate`). Si no lo
verificas, dilo.

## B4 — cacería de Bibliografía
M3 aún no tiene ningún candidato de Bibliografía. Búscalo activamente, sin inventarlo:
- en `alucinaciones/prompts/JJ-*.md` y `alucinaciones/evidencias/JJ-*` (JJ-2: Bergsma con volumen/número/páginas/DOI dados por
  el orquestador como «atribución» de paquetes de R; Romano et al.; JJ-4: Hu et al. con DOI «según el verificador»; JJ-5: Rendle
  et al.), compara lo que la IA afirmó con lo verificado en JJ-9. Si lo afirmado era correcto, documéntalo como VERIFICACIÓN
  (no como hallazgo) en tu informe;
- el candidato existente `H-?? (JJ-2) — «Los efectos mínimos … no son umbrales de la literatura» (CONDICIONADO: falta fuente
  primaria)` en `alucinaciones/registro.md`: con la fuente primaria de Romano et al. (2006) ya abierta (parte A, §3), resuelve el
  condicionamiento (confirmado o descartado) y actualiza SOLO su estado y su punto 4 con la evidencia;
- en el resto del proyecto (M1 y M2 también): entradas del `.bib` que una IA escribió con datos que la verificación de JJ-9
  corrigió (p. ej. el título inexistente de `mineducacion2021`, el año de `dane2024`, el `TODO(cita)` del año de Hyndman),
  identificando el commit (`git log -S '<texto>' -- blog/references.bib`) y el prompt literal que lo produjo;
- las discrepancias de los datos que el orquestador de JJ-9 dio «de memoria» al investigador en
  `alucinaciones/prompts/JJ-8-9-investigador-fuentes-A.md` y `-B.md` frente a lo verificado (lista de discrepancias al final de
  cada documento de evidencia).
Registra cada candidato genuino como `H-?? (JJ-9)` con los 6 puntos y su evidencia.

## Informe
`alucinaciones/evidencias/JJ-9/r2_cazador.md`: veredicto APROBADO / APROBADO CON CAMBIOS / RECHAZADO para la bibliografía y
para la sección 02; tabla por entrada del `.bib` (clave → DOI/URL resuelve → campos coinciden → la cita respalda lo afirmado);
lista de correcciones exactas propuestas (archivo, texto actual → texto propuesto); BibTeX del Decreto 1075; candidatos
registrados (título, módulo, quién lo produjo). En tu mensaje final: veredictos, correcciones y candidatos.
