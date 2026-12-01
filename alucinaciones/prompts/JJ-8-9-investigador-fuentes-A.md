# Prompt literal — JJ-9 B2 (parte A: métodos), investigador-fuentes (Sonnet), 2026-11-30

Tarea JJ-9, paso B2, parte A (Trabajo 3; te dirige Juan José). Verifica referencias bibliográficas contra fuente primaria o
registro bibliográfico confiable. NO edites ningún archivo del repositorio salvo el que se te pide escribir; sin commits.

## Reglas (núcleo §0 y enunciado)
- El enunciado exige bibliografía APA 7 en la que «todas las referencias deben existir, ser verificables y estar citadas en el
  texto. Una referencia inexistente se penaliza». Prohibido inventar autores, años, títulos, volúmenes, páginas o DOI: un dato
  inventado es peor que uno faltante. Lo que no confirmes en la fuente queda `NO VERIFICADO` y no se propone.
- Fuentes válidas: página del editor, DOI que resuelve (`https://doi.org/<doi>`), Crossref (`https://api.crossref.org/works/<doi>`),
  BibTeX oficial del DOI (`curl -sL -H "Accept: application/x-bibtex" https://doi.org/<doi>`), dblp, arXiv, actas oficiales
  (PMLR, JMLR, NeurIPS proceedings, ACM DL, IEEE Xplore, JSTOR). Una búsqueda web sola no basta: abre la página del registro.
- Spec de Juan José §3.4: «`references.bib` solo con BibTeX oficial del DOI contrastado con Crossref». Para lo que no tiene DOI
  (ICLR, JMLR antiguo, UAI), usa la página oficial de las actas o dblp + arXiv.
- Los datos que te doy abajo vienen de memoria de una IA y pueden estar MAL (año, páginas, DOI, autores): compruébalos todos y
  anota cada discrepancia (son candidatos a la cacería de alucinaciones, categoría Bibliografía).

## Referencias a verificar (parte A)
Para M3 (sección de Juan José; marcas `TODO(cita)` / `[VERIFICAR]`):
1. Hu, Koren y Volinsky (2008), «Collaborative filtering for implicit feedback datasets», ICDM 2008; DOI que dio un verificador
   anterior: 10.1109/ICDM.2008.22. Páginas.
2. Rendle, Freudenthaler, Gantner y Schmidt-Thieme (2009), «BPR: Bayesian personalized ranking from implicit feedback», UAI 2009
   (actas de AUAI Press; también arXiv 1205.2618). Páginas.
3. Romano, Kromrey, Coraggio y Skowronek (2006): umbrales de δ de Cliff 0,147 / 0,33 / 0,474 («Appropriate statistics for
   ordinal level data…», reunión de la Florida Association of Institutional Research). Probablemente sin DOI: busca una URL
   estable y confiable del documento y confirma que el umbral 0,147 aparece en él. Si no hay fuente confiable, NO VERIFICADO.
4. Bergsma (2013), corrección de sesgo de la V de Cramér, Journal of the Korean Statistical Society; DOI dado:
   10.1016/j.jkss.2012.10.002.
5. van der Maaten y Hinton (2008), «Visualizing data using t-SNE», JMLR 9.
6. Wilson (1927), intervalo de Wilson, Journal of the American Statistical Association 22.
7. Akiba, Sano, Yanase, Ohta y Koyama (2019), Optuna, KDD 2019.
8. Bergstra, Bardenet, Bengio y Kégl (2011), «Algorithms for hyper-parameter optimization» (TPE), NeurIPS/NIPS 24.
9. Holm (1979), «A simple sequentially rejective multiple test procedure», Scandinavian Journal of Statistics 6(2) (JSTOR).
10. Järvelin y Kekäläinen (2002), «Cumulated gain-based evaluation of IR techniques», ACM TOIS 20(4) (NDCG).
11. Para Recall@K / acierto@K y cobertura del catálogo en recomendación (marca «NDCG, el acierto/recall@K y la cobertura del
    catálogo necesitan referencia verificada»): propone como máximo dos referencias verificables y canónicas (p. ej. Cremonesi,
    Koren y Turrin, 2010, RecSys, para top-N y recall; Ge, Delgado-Battenfeld y Jannach, 2010, RecSys, para cobertura),
    verificando que el artículo realmente define esa métrica (cita la sección o página).
12. Para el índice de Gini y el HHI aplicados a la concentración de recomendaciones: propone como máximo una referencia
    verificable que defina el Gini para la concentración/diversidad de recomendaciones (p. ej. Fleder y Hosanagar, 2009,
    Management Science), confirmando en la fuente que lo usa. Si no la confirmas, NO VERIFICADO.
13. Licencias citadas en la sección de M3: texto oficial de la licencia MIT (Open Source Initiative) y de CC0 1.0 Universal
    (Creative Commons): URL oficial, título exacto y autor institucional; año solo si la página lo declara (si no, `n.d.`).

Para la fundamentación común (JJ-8):
14. Kingma y Ba (2015), Adam, ICLR 2015 (arXiv 1412.6980).
15. Loshchilov y Hutter (2019), «Decoupled weight decay regularization», ICLR 2019 (arXiv 1711.05101).
16. Srivastava, Hinton, Krizhevsky, Sutskever y Salakhutdinov (2014), Dropout, JMLR 15.
17. Ioffe y Szegedy (2015), Batch normalization, ICML 2015 (PMLR 37).
18. Rumelhart, Hinton y Williams (1986), «Learning representations by back-propagating errors», Nature 323.
19. Paszke et al. (2019), «PyTorch: An imperative style, high-performance deep learning library», NeurIPS 32.
20. Goodfellow, Bengio y Courville (2016), Deep Learning, MIT Press (y URL oficial deeplearningbook.org).
21. Pascanu, Mikolov y Bengio (2013), recorte de gradiente, ICML 2013 (PMLR 28) — solo por si alguna red lo usa.
22. Prechelt (1998), «Early stopping — but when?», en Neural Networks: Tricks of the Trade (Springer, LNCS 1524) — por si se cita
    la parada temprana. Verifica DOI del capítulo.
23. Polyak (1964) o Sutskever, Martens, Dahl y Hinton (2013) para SGD con momento (ICML 2013, PMLR 28) — por si alguna red usa
    SGD con momento; prefiere la de Sutskever et al. si es verificable.

## Qué entregar
Escribe `docs/investigacion/JJ-9_verificacion_bibliografia.md` (en español), con encabezado «Parte A — métodos» y, por cada
referencia: clave propuesta (apellido del primer autor en minúsculas sin tildes ni espacios + año, p. ej. `vandermaaten2008`,
`jarvelin2002`; debe cumplir la expresión `[a-z]+\d{4}[a-z]?`), estado (VERIFICADA / CORREGIDA: qué cambió respecto a lo
que te di / NO VERIFICADA: por qué), campos verificados (autores completos en orden, año, título exacto, revista o actas,
volumen, número, páginas, editorial, DOI), URL(s) consultadas con fecha de consulta (2026-11-30) y el BibTeX propuesto en
formato BibLaTeX para pandoc-citeproc con estilo APA 7: `@article` (author, year, title, journal, volume, number, pages, doi),
`@inproceedings` (author, year, title, booktitle, pages, publisher, doi o url), `@book` (author, year, title, publisher, url),
`@misc` (author, year, title, url, urldate). Cada entrada DEBE tener `doi` o `url`. Protege con llaves siglas y nombres
propios del título ({BPR}, {t-SNE}, {PyTorch}, {Adam}). Termina con una lista de discrepancias halladas entre los datos que te
di y la fuente (candidatos a la cacería). En tu mensaje final da el resumen: tabla clave → estado → DOI/URL, y discrepancias.
