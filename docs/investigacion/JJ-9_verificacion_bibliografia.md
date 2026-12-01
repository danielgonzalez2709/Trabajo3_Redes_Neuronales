# JJ-9 — Verificación de bibliografía

Fecha de consulta de todas las fuentes: **2026-11-30**. Investigador de fuentes (Sonnet), prompt literal en
`alucinaciones/prompts/JJ-8-9-investigador-fuentes-A.md`.

## Parte A — métodos

Convenciones. Estados: VERIFICADA (todos los campos comprobados en la fuente), CORREGIDA (había datos distintos a los
entregados), VERIFICADA PARCIAL (metadatos comprobados, pero algo del contenido o de la fuente primaria no se pudo abrir) y
NO VERIFICADA. «Crossref» = `https://api.crossref.org/works/<doi>`; «BibTeX del DOI» = `curl -sL -H "Accept: application/x-bibtex" https://doi.org/<doi>`.
Donde el BibTeX oficial usa `url={http://dx.doi.org/...}` se dejó solo `doi` (equivalente). Las entradas sin año declarado
usan `n.d.` (se omite `year`).

Resumen:

| # | Clave | Estado | DOI / URL |
|---|---|---|---|
| 1 | `hu2008` | VERIFICADA (DOI correcto) | 10.1109/ICDM.2008.22 |
| 2 | `rendle2009` | CORREGIDA (páginas según la fuente usada) | https://proceedings.mlr.press/r7/rendle09a.html |
| 3 | `romano2006` | CORREGIDA (título completo, URL solo en archivo web) | https://web.archive.org/web/20120916044554/http://www.florida-air.org/romano06.pdf |
| 4 | `bergsma2013` | VERIFICADA (título: ver nota) | 10.1016/j.jkss.2012.10.002 |
| 5 | `vandermaaten2008` | VERIFICADA | https://jmlr.org/papers/v9/vandermaaten08a.html |
| 6 | `wilson1927` | CORREGIDA (número 158, páginas; DOI) | 10.1080/01621459.1927.10502953 |
| 7 | `akiba2019` | VERIFICADA | 10.1145/3292500.3330701 |
| 8 | `bergstra2011` | VERIFICADA (sin páginas oficiales) | https://proceedings.neurips.cc/paper/2011/hash/86e8f7ab32cfd12577bc2619bc635690-Abstract.html |
| 9 | `holm1979` | VERIFICADA PARCIAL (JSTOR no abrió) | https://www.jstor.org/stable/4615733 |
| 10 | `jarvelin2002` | VERIFICADA | 10.1145/582415.582418 |
| 11a | `ge2010` | VERIFICADA (cobertura del catálogo definida en §2) | 10.1145/1864708.1864761 |
| 11b | `cremonesi2010` | VERIFICADA PARCIAL (metadatos sí; la definición de recall@N no se pudo abrir) | 10.1145/1864708.1864721 |
| 12 | `fleder2009` | VERIFICADA PARCIAL (Gini comprobado en el documento de trabajo, no en la versión publicada) | 10.1287/mnsc.1080.0974 |
| 12b | HHI | NO VERIFICADA (sin referencia) | — |
| 13a | `osi0000` | VERIFICADA (sin año declarado) | https://opensource.org/license/mit |
| 13b | `creativecommons0000` | VERIFICADA (sin año declarado) | https://creativecommons.org/publicdomain/zero/1.0/legalcode |
| 14 | `kingma2015` | VERIFICADA | https://arxiv.org/abs/1412.6980 (10.48550/arXiv.1412.6980) |
| 15 | `loshchilov2019` | VERIFICADA | https://arxiv.org/abs/1711.05101 (10.48550/arXiv.1711.05101) |
| 16 | `srivastava2014` | VERIFICADA | https://jmlr.org/papers/v15/srivastava14a.html |
| 17 | `ioffe2015` | VERIFICADA | https://proceedings.mlr.press/v37/ioffe15.html |
| 18 | `rumelhart1986` | VERIFICADA | 10.1038/323533a0 |
| 19 | `paszke2019` | VERIFICADA (sin páginas oficiales) | https://proceedings.neurips.cc/paper_files/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html |
| 20 | `goodfellow2016` | VERIFICADA (año: ver nota) | https://www.deeplearningbook.org/ |
| 21 | `pascanu2013` | VERIFICADA | https://proceedings.mlr.press/v28/pascanu13.html |
| 22 | `prechelt1998` | VERIFICADA | 10.1007/3-540-49430-8_3 |
| 23 | `sutskever2013` | VERIFICADA | https://proceedings.mlr.press/v28/sutskever13.html |

---

### 1. Hu, Koren y Volinsky (2008) — `hu2008` — VERIFICADA

- Campos: Yifan Hu, Yehuda Koren, Chris Volinsky; 2008 (diciembre); «Collaborative Filtering for Implicit Feedback Datasets»;
  *2008 Eighth IEEE International Conference on Data Mining* (ICDM 2008); IEEE; pp. 263–272; DOI 10.1109/ICDM.2008.22.
- El DOI que dio el verificador anterior es correcto: resuelve (`https://doi.org/10.1109/ICDM.2008.22` redirige a
  `https://ieeexplore.ieee.org/document/4781121/`) y Crossref devuelve título, autores y páginas idénticos.
- Consultado: https://api.crossref.org/works/10.1109/ICDM.2008.22 ; BibTeX del DOI (2026-11-30).

```bibtex
@inproceedings{hu2008,
  author    = {Hu, Yifan and Koren, Yehuda and Volinsky, Chris},
  year      = {2008},
  title     = {Collaborative Filtering for Implicit Feedback Datasets},
  booktitle = {2008 Eighth {IEEE} International Conference on Data Mining},
  pages     = {263--272},
  publisher = {IEEE},
  doi       = {10.1109/ICDM.2008.22}
}
```

### 2. Rendle, Freudenthaler, Gantner y Schmidt-Thieme (2009) — `rendle2009` — CORREGIDA

- Campos verificados en la página oficial de PMLR (reedición R7 de las actas de UAI 2009): Steffen Rendle, Christoph
  Freudenthaler, Zeno Gantner, Lars Schmidt-Thieme; 2009; «BPR: Bayesian Personalized Ranking from Implicit Feedback»;
  *Proceedings of the 25th Conference on Uncertainty in Artificial Intelligence* (Montreal, 18–21 jun 2009); editores
  Jeff Bilmes y Andrew Y. Ng; PMLR, volumen R7; **pp. 460–469**. No tiene DOI en PMLR ni Crossref (el DOI de ACM 10.5555/1795114.1795167
  no figura en Crossref ni en OpenAlex). Existe además el preprint arXiv 1205.2618 (10.48550/arXiv.1205.2618; 2012-05-09) con el
  comentario «Appears in Proceedings of the Twenty-Fifth Conference on Uncertainty in Artificial Intelligence (UAI2009)».
- Nota de páginas: una búsqueda web (que cita dblp y mlanthology, sin que yo abriera esos registros: dblp bloqueó el acceso
  automático) da **452–461** para la paginación impresa de las actas de AUAI Press; PMLR da **460–469**. El PDF de AUAI
  (https://www.auai.org/uai2009/papers/UAI2009_0139_48141db02b9f0b02bc7158819ebfa2c7.pdf, 10 páginas) sí descargó, pero su texto
  extraído no trae numeración impresa. Se propone la paginación de PMLR, que es la que se pudo leer en la fuente oficial; si
  el profesor prefiere AUAI, 452–461 queda `NO VERIFICADO`.
- Consultado: https://proceedings.mlr.press/r7/rendle09a.html ; https://proceedings.mlr.press/r7/ ; https://arxiv.org/abs/1205.2618 ; https://export.arxiv.org/api/query?id_list=1205.2618.

```bibtex
@inproceedings{rendle2009,
  author    = {Rendle, Steffen and Freudenthaler, Christoph and Gantner, Zeno and Schmidt-Thieme, Lars},
  year      = {2009},
  title     = {{BPR}: {B}ayesian Personalized Ranking from Implicit Feedback},
  booktitle = {Proceedings of the 25th Conference on Uncertainty in Artificial Intelligence},
  editor    = {Bilmes, Jeff and Ng, Andrew Y.},
  series    = {Proceedings of Machine Learning Research},
  volume    = {R7},
  pages     = {460--469},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/r7/rendle09a.html}
}
```

### 3. Romano, Kromrey, Coraggio y Skowronek (2006) — `romano2006` — CORREGIDA

- Documento primario abierto (copia del Internet Archive del PDF que alojaba la Florida Association for Institutional
  Research; la URL original `http://www.florida-air.org/romano06.pdf` hoy da 404). Portada: «Appropriate statistics for ordinal
  level data: Should we really be using t-test and Cohen's d for evaluating group differences on the NSSE and other surveys?»;
  Jeanine Romano (University of Tampa), Jeffrey D. Kromrey (University of South Florida), Jesse Coraggio (University of South
  Florida), Jeff Skowronek (University of Tampa); «Paper presented at the annual meeting of the Florida Association of
  Institutional Research, February 1–3, 2006, Cocoa Beach, Florida». El número y el nombre de la asociación coinciden con la
  referencia que usa el paquete R `orddom` (https://rdrr.io/cran/orddom/man/orddom-package.html).
- **Fragmento literal** (PDF, pp. 14–15; el texto inicia al final de la p. 14 y la cifra aparece en la p. 15): «Because Cliff did not suggest the
  use of his delta statistic beyond hypothesis testing and confidence interval estimation, he did not suggest corresponding
  values to represent small, medium, and large effects. However, Cohen (1988) presents interpretations of the effect size index d
  in terms of the non-overlap between two normal distributions. This provides a direct bridge between d and delta. That is, with
  two normal distributions, a difference in means that represents a d effect size of 0.20 will have of delta value of 0.147, a d
  effect size of 0.50 corresponds to a delta value of 0.33, and a d effect size of 0.80 corresponds to a delta of 0.474.»
- Implicación para el blog: 0,147 / 0,33 / 0,474 **no son umbrales empíricos propios de Romano et al.**: son la equivalencia de
  los d de Cohen (0,20 / 0,50 / 0,80) bajo dos normales. Conviene redactarlo así.
- Ojo: existe otro trabajo distinto, Romano, Kromrey, Coraggio, Skowronek y Levine (2006), «Exploring methods for evaluating group
  differences on the NSSE and other surveys: Are the t-test and Cohen's d indices the most appropriate choices?», Southern
  Association for Institutional Research (14–17 oct 2006, Arlington, VA); es el que cita Meissel y Yao (2024, *PARE* 29(2)). No
  se debe mezclar con el de Florida. En esa fuente secundaria la tabla de umbrales aparece redondeada (0,15 / 0,33 / 0,47).
- Consultado: https://web.archive.org/web/20120916044554/http://www.florida-air.org/romano06.pdf (copia) ; https://openpublishing.library.umass.edu/pare/article/1977/galley/1980/view/.
- Sin DOI. Citar la copia archivada con `urldate`.

```bibtex
@misc{romano2006,
  author    = {Romano, Jeanine and Kromrey, Jeffrey D. and Coraggio, Jesse and Skowronek, Jeff},
  year      = {2006},
  title     = {Appropriate Statistics for Ordinal Level Data: Should We Really Be Using t-test and {Cohen's} d for Evaluating Group Differences on the {NSSE} and Other Surveys?},
  howpublished = {Paper presented at the annual meeting of the Florida Association of Institutional Research, Cocoa Beach, Florida, February 1--3, 2006},
  url       = {https://web.archive.org/web/20120916044554/http://www.florida-air.org/romano06.pdf},
  urldate   = {2026-11-30}
}
```

### 4. Bergsma (2013) — `bergsma2013` — VERIFICADA (con una nota sobre el título)

- Campos: Wicher Bergsma; 2013 (septiembre); *Journal of the Korean Statistical Society*, 42(3), 323–328; Springer (Elsevier PII
  S1226319212001032); DOI 10.1016/j.jkss.2012.10.002 (correcto; Crossref y OpenAlex coinciden en volumen 42, número 3, pp. 323–328).
- Nota: el título **registrado** en Crossref, en el repositorio de la LSE y en Semantic Scholar es «A bias-correction for Cramér's
  and Tschuprow's» (los símbolos V y T se perdieron en el registro). Las palabras clave y el resumen del registro de la LSE dicen
  «Cramér's V and Tschuprow's T»; el título completo con V y T es el que se propone, pero la página del editor (ScienceDirect) devolvió 403 y no pude
  ver el título impreso. `TODO(cita)`: confirmar el título en la primera página del PDF del editor.
- Consultado: https://api.crossref.org/works/10.1016/j.jkss.2012.10.002 ; https://researchonline.lse.ac.uk/id/eprint/51279 ; https://api.openalex.org/works/doi:10.1016/j.jkss.2012.10.002.

```bibtex
@article{bergsma2013,
  author  = {Bergsma, Wicher},
  year    = {2013},
  title   = {A Bias-Correction for {Cram{\'e}r's V} and {Tschuprow's T}},
  journal = {Journal of the Korean Statistical Society},
  volume  = {42},
  number  = {3},
  pages   = {323--328},
  doi     = {10.1016/j.jkss.2012.10.002}
}
```

### 5. van der Maaten y Hinton (2008) — `vandermaaten2008` — VERIFICADA

- Campos (página oficial de JMLR): Laurens van der Maaten, Geoffrey Hinton; 2008; «Visualizing Data using t-SNE»; *Journal of
  Machine Learning Research*, 9(86), 2579–2605. «86» es el número de artículo que muestra la página, no un número de fascículo; para APA se usa volumen 9, pp. 2579–2605. JMLR no asigna DOI.
- Consultado: https://jmlr.org/papers/v9/vandermaaten08a.html.

```bibtex
@article{vandermaaten2008,
  author  = {van der Maaten, Laurens and Hinton, Geoffrey},
  year    = {2008},
  title   = {Visualizing Data using {t-SNE}},
  journal = {Journal of Machine Learning Research},
  volume  = {9},
  pages   = {2579--2605},
  url     = {https://jmlr.org/papers/v9/vandermaaten08a.html}
}
```

### 6. Wilson (1927) — `wilson1927` — CORREGIDA

- Campos: Edwin B. Wilson; 1927 (junio); «Probable Inference, the Law of Succession, and Statistical Inference»; *Journal of the
  American Statistical Association*, 22(158), 209–212. La entrega solo traía «22». El DOI de JSTOR 10.2307/2276774 redirige (301) al DOI de
  Taylor & Francis **10.1080/01621459.1927.10502953**, que es el que devuelve Crossref y el BibTeX del DOI; se usa este.
- Consultado: https://api.crossref.org/works/10.1080/01621459.1927.10502953 ; BibTeX de https://doi.org/10.2307/2276774 .

```bibtex
@article{wilson1927,
  author  = {Wilson, Edwin B.},
  year    = {1927},
  title   = {Probable Inference, the Law of Succession, and Statistical Inference},
  journal = {Journal of the American Statistical Association},
  volume  = {22},
  number  = {158},
  pages   = {209--212},
  doi     = {10.1080/01621459.1927.10502953}
}
```

### 7. Akiba et al. (2019) — `akiba2019` — VERIFICADA

- Campos: Takuya Akiba, Shotaro Sano, Toshihiko Yanase, Takeru Ohta, Masanori Koyama; 2019; «Optuna: A Next-generation
  Hyperparameter Optimization Framework»; *Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining*
  (KDD '19); ACM; pp. 2623–2631; DOI 10.1145/3292500.3330701. (Crossref guarda «Optuna» como título y el resto como subtítulo.)
- Consultado: https://api.crossref.org/works/10.1145/3292500.3330701 ; BibTeX del DOI.

```bibtex
@inproceedings{akiba2019,
  author    = {Akiba, Takuya and Sano, Shotaro and Yanase, Toshihiko and Ohta, Takeru and Koyama, Masanori},
  year      = {2019},
  title     = {Optuna: A Next-generation Hyperparameter Optimization Framework},
  booktitle = {Proceedings of the 25th {ACM} {SIGKDD} International Conference on Knowledge Discovery \& Data Mining},
  pages     = {2623--2631},
  publisher = {ACM},
  doi       = {10.1145/3292500.3330701}
}
```

### 8. Bergstra, Bardenet, Bengio y Kégl (2011) — `bergstra2011` — VERIFICADA

- Campos (actas oficiales de NeurIPS): James Bergstra, Rémi Bardenet, Yoshua Bengio, Balázs Kégl; 2011; «Algorithms for
  Hyper-Parameter Optimization»; *Advances in Neural Information Processing Systems 24 (NIPS 2011)*; Curran Associates; editores J. Shawe-Taylor, R. Zemel,
  P. Bartlett, F. Pereira, K. Weinberger. El BibTeX oficial deja `pages = {}`: **no se proponen páginas** (las que circulan no se
  verificaron).
- Consultado: https://proceedings.neurips.cc/paper/2011/hash/86e8f7ab32cfd12577bc2619bc635690-Abstract.html ; su `Bibtex.bib`.

```bibtex
@inproceedings{bergstra2011,
  author    = {Bergstra, James and Bardenet, R{\'e}mi and Bengio, Yoshua and K{\'e}gl, Bal{\'a}zs},
  year      = {2011},
  title     = {Algorithms for Hyper-Parameter Optimization},
  booktitle = {Advances in Neural Information Processing Systems},
  editor    = {Shawe-Taylor, J. and Zemel, R. and Bartlett, P. and Pereira, F. and Weinberger, K.},
  volume    = {24},
  publisher = {Curran Associates, Inc.},
  url       = {https://proceedings.neurips.cc/paper/2011/hash/86e8f7ab32cfd12577bc2619bc635690-Abstract.html}
}
```

### 9. Holm (1979) — `holm1979` — VERIFICADA PARCIAL

- La página de JSTOR devuelve un desafío de JavaScript a un cliente automático y Crossref no tiene el registro (este artículo
  no tiene DOI en Crossref: la consulta por título no lo devolvió). Los datos coinciden en el registro de BibBase
  (https://bibbase.org/network/publication/holm-asimplesequentiallyrejectivemultipletestprocedure-1979): Sture Holm; 1979;
  «A Simple Sequentially Rejective Multiple Test Procedure»; *Scandinavian Journal of Statistics*, 6(2), 65–70; JSTOR
  https://www.jstor.org/stable/4615733. Es una fuente secundaria: **abrir la URL de JSTOR en un navegador antes de cerrar la
  bibliografía** (`TODO(cita)` hasta entonces).

```bibtex
@article{holm1979,
  author  = {Holm, Sture},
  year    = {1979},
  title   = {A Simple Sequentially Rejective Multiple Test Procedure},
  journal = {Scandinavian Journal of Statistics},
  volume  = {6},
  number  = {2},
  pages   = {65--70},
  url     = {https://www.jstor.org/stable/4615733}
}
```

### 10. Järvelin y Kekäläinen (2002) — `jarvelin2002` — VERIFICADA

- Campos: Kalervo Järvelin, Jaana Kekäläinen; 2002 (octubre); «Cumulated gain-based evaluation of IR techniques»; *ACM
  Transactions on Information Systems*, 20(4), 422–446; DOI 10.1145/582415.582418.
- Consultado: https://api.crossref.org/works/10.1145/582415.582418 ; BibTeX del DOI.

```bibtex
@article{jarvelin2002,
  author  = {J{\"a}rvelin, Kalervo and Kek{\"a}l{\"a}inen, Jaana},
  year    = {2002},
  title   = {Cumulated Gain-Based Evaluation of {IR} Techniques},
  journal = {ACM Transactions on Information Systems},
  volume  = {20},
  number  = {4},
  pages   = {422--446},
  doi     = {10.1145/582415.582418}
}
```

### 11. Recall@K / acierto@K y cobertura del catálogo

**11a. Ge, Delgado-Battenfeld y Jannach (2010) — `ge2010` — VERIFICADA (cobertura).**
Campos (Crossref y BibTeX del DOI): Mouzhi Ge, Carla Delgado-Battenfeld, Dietmar Jannach; 2010; «Beyond accuracy: evaluating
recommender systems by coverage and serendipity»; *Proceedings of the fourth ACM conference on Recommender systems* (RecSys '10);
ACM; pp. 257–260; DOI 10.1145/1864708.1864761. Verificado abriendo el PDF de los autores
(https://web-ainf.aau.at/pub/jannach/files/Conference_RecSys2010.pdf; pie «RecSys'10, September 26–30, 2010, Barcelona»; 4 páginas).
**Fragmento literal, §2 «Coverage»:** «In the literature, the term coverage was mainly associated with two concepts: (1) the
percentage of the items for which the system is able to generate a recommendation, and (2) the percentage of the available items
which effectively are ever recommended to a user [4, 11]. [...] here we adopt the definition from [4] and refer to (1) as
prediction coverage, and to (2) as catalogue coverage.» Y más adelante: «We propose to measure catalog coverage as follows:
|∪_{j=1…N} I_Lj| / |I|» (con I_Lj el conjunto de ítems de la lista de la j-ésima recomendación e I el catálogo). Esto respalda la
«cobertura /1 000» de M3 (porcentaje del catálogo que se recomienda alguna vez).

```bibtex
@inproceedings{ge2010,
  author    = {Ge, Mouzhi and Delgado-Battenfeld, Carla and Jannach, Dietmar},
  year      = {2010},
  title     = {Beyond Accuracy: Evaluating Recommender Systems by Coverage and Serendipity},
  booktitle = {Proceedings of the Fourth {ACM} Conference on Recommender Systems},
  pages     = {257--260},
  publisher = {ACM},
  doi       = {10.1145/1864708.1864761}
}
```

**11b. Cremonesi, Koren y Turrin (2010) — `cremonesi2010` — VERIFICADA PARCIAL.**
Metadatos (Crossref y BibTeX del DOI): Paolo Cremonesi, Yehuda Koren, Roberto Turrin; 2010 (sept.); «Performance of recommender
algorithms on top-n recommendation tasks»; *Proceedings of the fourth ACM conference on Recommender systems* (RecSys '10); ACM;
pp. 39–46; DOI 10.1145/1864708.1864721. **No pude abrir el texto** (ACM DL y ResearchGate devuelven 403; no hallé copia alojada
por los autores), así que **no está confirmado que el artículo defina recall@N / acierto@K ni en qué sección**. Lo único comprobado sobre el
contenido es la descripción del resumen en índices secundarios (precision/recall para tareas top-N). `TODO(cita)`: no usar esta
referencia para respaldar una definición hasta leer la sección de metodología; si no se puede, citar solo Ge et al. para la
cobertura y definir Recall@K en el texto, como lo hace `juanjose.md` §3.2.

```bibtex
@inproceedings{cremonesi2010,
  author    = {Cremonesi, Paolo and Koren, Yehuda and Turrin, Roberto},
  year      = {2010},
  title     = {Performance of Recommender Algorithms on Top-n Recommendation Tasks},
  booktitle = {Proceedings of the Fourth {ACM} Conference on Recommender Systems},
  pages     = {39--46},
  publisher = {ACM},
  doi       = {10.1145/1864708.1864721}
}
```

### 12. Gini / HHI

**Fleder y Hosanagar (2009) — `fleder2009` — VERIFICADA PARCIAL (Gini).**
Metadatos (Crossref y BibTeX del DOI): Daniel Fleder, Kartik Hosanagar; 2009 (mayo); «Blockbuster Culture's Next Rise or Fall: The
Impact of Recommender Systems on Sales Diversity»; *Management Science*, 55(5), 697–712; INFORMS; DOI 10.1287/mnsc.1080.0974.
La página del editor devuelve 403. El uso del Gini lo comprobé en el **documento de trabajo** NET Institute #07-10 (rev. abril 2008;
https://archive.nyu.edu/bitstream/2451/28488/2/Fleder-Hosanagar_07-10.pdf), §3.1 «Measure of Sales Diversity»: «To measure sales
diversity, we adopt the Gini coefficient. The Gini coefficient is a common measure of distributional inequality [...]. Let L(u) be the
Lorenz curve denoting the percentage of the firm's sales generated by the lowest 100u% of goods sold during a fixed time period.»
Dos salvedades: (i) es la versión previa, no la publicada (la numeración de sección puede cambiar); (ii) el Gini se aplica a la
concentración de **ventas** bajo un recomendador, no a listas de recomendación directamente; aplicarlo a la concentración de
recomendaciones es una extensión de M3 que la referencia respalda solo por analogía. En el texto, decir «mide la desigualdad
de la distribución, como en Fleder y Hosanagar (2009) para ventas».

**HHI: NO VERIFICADA.** No propuse ninguna referencia (se pidió como máximo una para Gini/HHI y no confirmé una que defina el HHI para
recomendaciones). `TODO(cita)` si el blog lo atribuye a un autor.

```bibtex
@article{fleder2009,
  author  = {Fleder, Daniel and Hosanagar, Kartik},
  year    = {2009},
  title   = {Blockbuster Culture's Next Rise or Fall: The Impact of Recommender Systems on Sales Diversity},
  journal = {Management Science},
  volume  = {55},
  number  = {5},
  pages   = {697--712},
  doi     = {10.1287/mnsc.1080.0974}
}
```

### 13. Licencias

Sin año declarado en ninguna de las dos páginas; por eso la clave lleva `0000` (solo para cumplir `[a-z]+\d{4}[a-z]?`) y la entrada no
trae `year` (pandoc imprime `n.d.`).

**13a. MIT — `osi0000` — VERIFICADA.** Título de la página: «The MIT License»; autor institucional: Open Source Initiative; URL
oficial https://opensource.org/license/mit. Texto: «Copyright <YEAR> <COPYRIGHT HOLDER> / Permission is hereby granted, free of charge,
to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without
restriction [...]» (la plantilla no fija año). Los metadatos de la página (publicada 2006-10-31, modificada 2026-11-24) son de la
página web, no de la licencia; no se usan como año.

```bibtex
@misc{osi0000,
  author   = {{Open Source Initiative}},
  title    = {The {MIT} License},
  url      = {https://opensource.org/license/mit},
  urldate  = {2026-11-30}
}
```

**13b. CC0 1.0 — `creativecommons0000` — VERIFICADA.** Título de la página: «Legal Code - CC0 1.0 Universal»; autor
institucional: Creative Commons; URL oficial https://creativecommons.org/publicdomain/zero/1.0/legalcode; el texto comienza con
«Statement of Purpose»; sin año en la página.

```bibtex
@misc{creativecommons0000,
  author   = {{Creative Commons}},
  title    = {{CC0} 1.0 Universal},
  url      = {https://creativecommons.org/publicdomain/zero/1.0/legalcode},
  urldate  = {2026-11-30}
}
```

---

### Fundamentación común (JJ-8)

### 14. Kingma y Ba (2015) — `kingma2015` — VERIFICADA

- arXiv 1412.6980 (v9): Diederik P. Kingma, Jimmy Ba; «Adam: A Method for Stochastic Optimization»; comentario del autor:
  «Published as a conference paper at the 3rd International Conference for Learning Representations, San Diego, 2015». DOI de arXiv
  10.48550/arXiv.1412.6980 (visible en la página). ICLR 2015: San Diego, 7–9 mayo 2015 (https://iclr.cc/archive/www/doku.php%3Fid=iclr2015:main.html).
  Las actas de ICLR 2015 no tienen páginas ni DOI. Nota: el comentario dice «Conference **for** Learning Representations»;
  el nombre de la serie en iclr.cc (2019) es «International Conference on Learning Representations», que se usa abajo.
- Consultado: https://arxiv.org/abs/1412.6980 ; https://export.arxiv.org/api/query?id_list=1412.6980.

```bibtex
@inproceedings{kingma2015,
  author    = {Kingma, Diederik P. and Ba, Jimmy},
  year      = {2015},
  title     = {{Adam}: A Method for Stochastic Optimization},
  booktitle = {3rd International Conference on Learning Representations ({ICLR} 2015)},
  doi       = {10.48550/arXiv.1412.6980},
  url       = {https://arxiv.org/abs/1412.6980}
}
```

### 15. Loshchilov y Hutter (2019) — `loshchilov2019` — VERIFICADA

- arXiv 1711.05101 (v3): Ilya Loshchilov, Frank Hutter; «Decoupled Weight Decay Regularization»; comentario: «Published as a
  conference paper at ICLR 2019» (ICLR 2019 = «The Seventh International Conference on Learning Representations», New Orleans, 6–9 mayo
  2019, https://iclr.cc/Conferences/2019). DOI de arXiv 10.48550/arXiv.1711.05101. OpenReview bloqueó el acceso automático; no se
  verificaron páginas (no existen en ICLR).
- Consultado: https://arxiv.org/abs/1711.05101.

```bibtex
@inproceedings{loshchilov2019,
  author    = {Loshchilov, Ilya and Hutter, Frank},
  year      = {2019},
  title     = {Decoupled Weight Decay Regularization},
  booktitle = {7th International Conference on Learning Representations ({ICLR} 2019)},
  doi       = {10.48550/arXiv.1711.05101},
  url       = {https://arxiv.org/abs/1711.05101}
}
```

### 16. Srivastava et al. (2014) — `srivastava2014` — VERIFICADA

- Página oficial de JMLR: Nitish Srivastava, Geoffrey Hinton, Alex Krizhevsky, Ilya Sutskever, Ruslan Salakhutdinov; 2014; «Dropout:
  A Simple Way to Prevent Neural Networks from Overfitting»; *Journal of Machine Learning Research*, 15(56), 1929–1958. Sin DOI.
- Consultado: https://jmlr.org/papers/v15/srivastava14a.html.

```bibtex
@article{srivastava2014,
  author  = {Srivastava, Nitish and Hinton, Geoffrey and Krizhevsky, Alex and Sutskever, Ilya and Salakhutdinov, Ruslan},
  year    = {2014},
  title   = {Dropout: A Simple Way to Prevent Neural Networks from Overfitting},
  journal = {Journal of Machine Learning Research},
  volume  = {15},
  pages   = {1929--1958},
  url     = {https://jmlr.org/papers/v15/srivastava14a.html}
}
```

### 17. Ioffe y Szegedy (2015) — `ioffe2015` — VERIFICADA

- BibTeX oficial de PMLR: Sergey Ioffe, Christian Szegedy; 2015; «Batch Normalization: Accelerating Deep Network Training by Reducing
  Internal Covariate Shift»; *Proceedings of the 32nd International Conference on Machine Learning*, PMLR 37, pp. 448–456; editores
  Francis Bach, David Blei; Lille, Francia.
- Consultado: https://proceedings.mlr.press/v37/ioffe15.html.

```bibtex
@inproceedings{ioffe2015,
  author    = {Ioffe, Sergey and Szegedy, Christian},
  year      = {2015},
  title     = {Batch Normalization: Accelerating Deep Network Training by Reducing Internal Covariate Shift},
  booktitle = {Proceedings of the 32nd International Conference on Machine Learning},
  editor    = {Bach, Francis and Blei, David},
  series    = {Proceedings of Machine Learning Research},
  volume    = {37},
  pages     = {448--456},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v37/ioffe15.html}
}
```

### 18. Rumelhart, Hinton y Williams (1986) — `rumelhart1986` — VERIFICADA

- Crossref y BibTeX del DOI: David E. Rumelhart, Geoffrey E. Hinton, Ronald J. Williams; 1986 (octubre); «Learning representations by
  back-propagating errors»; *Nature*, 323(6088), 533–536; DOI 10.1038/323533a0.

```bibtex
@article{rumelhart1986,
  author  = {Rumelhart, David E. and Hinton, Geoffrey E. and Williams, Ronald J.},
  year    = {1986},
  title   = {Learning Representations by Back-Propagating Errors},
  journal = {Nature},
  volume  = {323},
  number  = {6088},
  pages   = {533--536},
  doi     = {10.1038/323533a0}
}
```

### 19. Paszke et al. (2019) — `paszke2019` — VERIFICADA

- BibTeX oficial de NeurIPS: 21 autores (Adam Paszke, Sam Gross, Francisco Massa, Adam Lerer, James Bradbury, Gregory Chanan, Trevor
  Killeen, Zeming Lin, Natalia Gimelshein, Luca Antiga, Alban Desmaison, Andreas Kopf, Edward Yang, Zachary DeVito, Martin Raison, Alykhan
  Tejani, Sasank Chilamkurthy, Benoit Steiner, Lu Fang, Junjie Bai, Soumith Chintala); 2019; «PyTorch: An Imperative Style,
  High-Performance Deep Learning Library»; *Advances in Neural Information Processing Systems* 32; Curran Associates. El BibTeX oficial deja
  `pages = {}`: **sin páginas** (las que circulan no se verificaron). Con 21 autores, APA 7 lista 19, puntos suspensivos y el último;
  lo hace el estilo CSL.
- Consultado: https://proceedings.neurips.cc/paper_files/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html ; su `Bibtex.bib`.

```bibtex
@inproceedings{paszke2019,
  author    = {Paszke, Adam and Gross, Sam and Massa, Francisco and Lerer, Adam and Bradbury, James and Chanan, Gregory and Killeen, Trevor and Lin, Zeming and Gimelshein, Natalia and Antiga, Luca and Desmaison, Alban and Kopf, Andreas and Yang, Edward and DeVito, Zachary and Raison, Martin and Tejani, Alykhan and Chilamkurthy, Sasank and Steiner, Benoit and Fang, Lu and Bai, Junjie and Chintala, Soumith},
  year      = {2019},
  title     = {{PyTorch}: An Imperative Style, High-Performance Deep Learning Library},
  booktitle = {Advances in Neural Information Processing Systems},
  editor    = {Wallach, H. and Larochelle, H. and Beygelzimer, A. and d'Alch{\'e}-Buc, F. and Fox, E. and Garnett, R.},
  volume    = {32},
  publisher = {Curran Associates, Inc.},
  url       = {https://proceedings.neurips.cc/paper_files/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html}
}
```

### 20. Goodfellow, Bengio y Courville (2016) — `goodfellow2016` — VERIFICADA (nota sobre el año)

- Página oficial https://www.deeplearningbook.org/: «An MIT Press book. Ian Goodfellow and Yoshua Bengio and Aaron Courville»; su BibTeX
  para citar: `@book{Goodfellow-et-al-2016, title={Deep Learning}, author={Ian Goodfellow and Yoshua Bengio and Aaron Courville}, publisher={MIT Press}, note={\url{http://www.deeplearningbook.org}}, year={2016}}`.
- Nota: Open Library (ISBN 9780262035613) da la fecha de publicación «3 January 2017»; la página oficial de los autores declara 2016.
  Se mantiene 2016 (el de los autores, el más citado). La página de MIT Press (mitpress.mit.edu) devolvió «Access Denied», así que no pude contrastar con el editor.
- Consultado: https://www.deeplearningbook.org/ ; https://openlibrary.org/isbn/9780262035613.json.

```bibtex
@book{goodfellow2016,
  author    = {Goodfellow, Ian and Bengio, Yoshua and Courville, Aaron},
  year      = {2016},
  title     = {Deep Learning},
  publisher = {MIT Press},
  url       = {https://www.deeplearningbook.org/}
}
```

### 21. Pascanu, Mikolov y Bengio (2013) — `pascanu2013` — VERIFICADA

- BibTeX oficial de PMLR: Razvan Pascanu, Tomas Mikolov, Yoshua Bengio; 2013; «On the difficulty of training recurrent neural networks»;
  *Proceedings of the 30th International Conference on Machine Learning*, PMLR 28(3), pp. 1310–1318; editores Sanjoy Dasgupta, David McAllester; Atlanta.
- Consultado: https://proceedings.mlr.press/v28/pascanu13.html.

```bibtex
@inproceedings{pascanu2013,
  author    = {Pascanu, Razvan and Mikolov, Tomas and Bengio, Yoshua},
  year      = {2013},
  title     = {On the Difficulty of Training Recurrent Neural Networks},
  booktitle = {Proceedings of the 30th International Conference on Machine Learning},
  editor    = {Dasgupta, Sanjoy and McAllester, David},
  series    = {Proceedings of Machine Learning Research},
  volume    = {28},
  number    = {3},
  pages     = {1310--1318},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v28/pascanu13.html}
}
```

### 22. Prechelt (1998) — `prechelt1998` — VERIFICADA

- Crossref, BibTeX del DOI y página de Springer: Lutz Prechelt; 1998; «Early Stopping - But When?»; en G. B. Orr y K.-R. Müller (Eds.),
  *Neural Networks: Tricks of the Trade* (Lecture Notes in Computer Science, vol. 1524), Springer, pp. 55–69; DOI 10.1007/3-540-49430-8_3.
  Los editores (Genevieve B. Orr, Klaus-Robert Müller) vienen del registro Crossref del libro (10.1007/3-540-49430-8); el volumen LNCS 1524
  de la página de Springer. ISBN 978-3-540-65311-0 (Crossref).
- Consultado: https://api.crossref.org/works/10.1007/3-540-49430-8_3 ; https://api.crossref.org/works/10.1007/3-540-49430-8 ; https://link.springer.com/chapter/10.1007/3-540-49430-8_3.

```bibtex
@incollection{prechelt1998,
  author    = {Prechelt, Lutz},
  year      = {1998},
  title     = {Early Stopping --- But When?},
  booktitle = {Neural Networks: Tricks of the Trade},
  editor    = {Orr, Genevieve B. and M{\"u}ller, Klaus-Robert},
  series    = {Lecture Notes in Computer Science},
  volume    = {1524},
  pages     = {55--69},
  publisher = {Springer},
  doi       = {10.1007/3-540-49430-8_3}
}
```

### 23. Sutskever, Martens, Dahl y Hinton (2013) — `sutskever2013` — VERIFICADA

- BibTeX oficial de PMLR (se prefiere sobre Polyak, 1964, como se pidió): Ilya Sutskever, James Martens, George Dahl, Geoffrey Hinton; 2013;
  «On the importance of initialization and momentum in deep learning»; *Proceedings of the 30th International Conference on Machine
  Learning*, PMLR 28(3), pp. 1139–1147; editores Sanjoy Dasgupta, David McAllester.
- Consultado: https://proceedings.mlr.press/v28/sutskever13.html.

```bibtex
@inproceedings{sutskever2013,
  author    = {Sutskever, Ilya and Martens, James and Dahl, George and Hinton, Geoffrey},
  year      = {2013},
  title     = {On the Importance of Initialization and Momentum in Deep Learning},
  booktitle = {Proceedings of the 30th International Conference on Machine Learning},
  editor    = {Dasgupta, Sanjoy and McAllester, David},
  series    = {Proceedings of Machine Learning Research},
  volume    = {28},
  number    = {3},
  pages     = {1139--1147},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v28/sutskever13.html}
}
```

---

## Discrepancias entre los datos entregados y la fuente (candidatos a la cacería, categoría Bibliografía)

1. **Romano et al. (2006), título y marco.** El prompt daba el título abreviado «Appropriate statistics for ordinal level data…»
   y los umbrales 0,147 / 0,33 / 0,474 como «umbrales de δ de Romano». El documento primario existe y el título completo es «…: Should we really be
   using t-test and Cohen's d for evaluating group differences on the NSSE and other surveys?». Los umbrales **no son resultado empírico**: son la
   conversión de los d de Cohen 0,20 / 0,50 / 0,80 bajo dos normales (PDF pp. 14–15). La URL original está caída (404); solo existe copia en archivo web.
   Cualquier texto del blog que diga «umbrales de la literatura» sin esa precisión sobreafirma.
2. **Romano et al.: dos trabajos distintos** con casi el mismo grupo de autores (Florida AIR, feb. 2006, 4 autores; Southern AIR,
   oct. 2006, 5 autores con Levine y otro título). Una IA o una cita secundaria puede mezclarlos.
3. **Rendle et al. (2009), páginas.** El prompt no traía páginas; las fuentes dan dos paginaciones: 460–469 (PMLR R7, abierta) y 452–461
   (actas impresas de AUAI según un resumen de búsqueda de dblp, sin abrir). Hay que elegir una; se propone PMLR. Además PMLR es una
   «reedición» (R7) de 2026, no las actas originales.
4. **Hu et al. (2008): sin discrepancia.** El DOI 10.1109/ICDM.2008.22 y las páginas 263–272 son correctos.
5. **Wilson (1927).** La entrega solo traía «JASA 22»; faltaban número (158) y páginas (209–212). El DOI de JSTOR (10.2307/2276774) redirige
   al de Taylor & Francis (10.1080/01621459.1927.10502953).
6. **Bergsma (2013).** El título registrado en Crossref/LSE/Semantic Scholar pierde las letras V y T («Cramér's and Tschuprow's»); quien copie
   el BibTeX del DOI hereda un título incompleto. Pendiente de confirmar en el PDF del editor.
7. **Holm (1979).** Sin DOI y sin registro en Crossref; JSTOR no abrió. Solo hay un registro secundario concordante.
8. **Cremonesi et al. (2010).** Metadatos verificados, pero **no se confirmó que el artículo defina recall@N**; cualquier afirmación del
   tipo «Cremonesi et al. definen el acierto@K» queda sin respaldo hasta leer el texto.
9. **Fleder y Hosanagar (2009).** El Gini está comprobado solo en el documento de trabajo y mide concentración de **ventas**, no de listas
   recomendadas. HHI sin referencia.
10. **Kingma y Ba (2015).** El comentario de arXiv dice «International Conference **for** Learning Representations»; el nombre de la serie es «…on Learning Representations».
11. **Goodfellow et al.**: 2016 (página de los autores) frente a 3-ene-2017 (Open Library).
12. **NeurIPS (Bergstra 2011, Paszke 2019)**: los BibTeX oficiales no traen páginas; no se completaron de memoria.
13. **Licencias**: ninguna de las dos páginas declara año; el prompt pedía `n.d.` en ese caso (clave con `0000` solo por la expresión regular).
14. Los resúmenes de la búsqueda web dieron «páginas 452–461» (BPR) y números de páginas de Romano que varían entre citas (1–3 a 1–33; el PDF
    archivado tiene 33 páginas); no se usaron como fuente.

## Nota del orquestador tras R2 (2026-12-01)
- §3, Romano et al. (2006): la ponencia sí dice que un d de 0,20 «will have of delta value of 0.147», pero con dos normales el δ
  de Cliff exacto de d = 0,20 es 2Φ(0,2/√2) − 1 = 0,1125; 0,147, 0,33 y 0,474 coinciden con la U1 de Cohen para d = 0,2; 0,5 y
  0,8 (0,1476; 0,3297; 0,4743). Lo detectó el cazador-alucinaciones en R2 (`alucinaciones/evidencias/JJ-9/r2_romano_delta.py`);
  el blog 07 cita a Romano et al. por el corte 0,147 y aclara la discrepancia. Candidato registrado en `alucinaciones/registro.md`.
- Decreto 1075 de 2015 (`presidencia2015b`): verificado por el cazador en Función Pública (`alucinaciones/evidencias/JJ-9/decreto1075_funcionpublica.txt`).
- Excluidas de `references.bib` por verificación parcial o por no respaldar la afirmación: `cremonesi2010`, `fleder2009`; sin
  referencia para el HHI ni para Recall@K (quedan `TODO(cita)` en la sección de M3).

## Parte C — entradas nuevas de main (merge del 1-dic-2026)

- **Verificador:** investigador-fuentes (Sonnet), dirigido por Juan José. **Fecha de consulta:** 2026-12-01.
- **Prompt literal:** `alucinaciones/prompts/JJ-8-9-investigador-fuentes-C.md`.
- **Alcance:** las 7 entradas de José (JO-11) que `main` trae a `blog/references.bib` (bloque «Referencias de M2 (JO-11)»), re-verificadas
  contra la fuente hoy (punto de partida: `docs/investigacion/JO-11_fuentes_preventivas.md`). Evidencia en
  `alucinaciones/evidencias/JJ-9/parteC_<clave>.txt`. Ningún archivo del blog ni de `references.bib` se tocó.

### Resumen

| Clave | Estado | DOI o URL | Confianza | Observación |
|---|---|---|---|---|
| `selvaraju2020` | VERIFICADA | 10.1007/s11263-019-01228-7 | alta | Año 2020 correcto para el volumen (el BibTeX de doi.org da 2019 = fecha en línea). Respalda lo citado |
| `zhou2016` | VERIFICADA | 10.1109/CVPR.2016.319 | alta | Respalda lo citado |
| `he2016` | VERIFICADA | 10.1109/CVPR.2016.90 | alta | Respalda ResNet-18 como arquitectura; los pesos preentrenados no son del artículo (hallazgo menor) |
| `deng2009` | VERIFICADA (metadatos) | 10.1109/CVPR.2009.5206848 | media | No se pudo abrir el texto del artículo. **No se verificó que respalde la «normalización de ImageNet»** (hallazgo) |
| `oms2011` | VERIFICADA | https://www.who.int/publications/i/item/mobile-phone-use-a-growing-problem-of-driver-distraction | alta | Citas literales de 06 confirmadas en el PDF |
| `mintransporte2022` | VERIFICADA | https://normograma.mintic.gov.co/mintic/compilacion/docs/resolucion_mintransporte_40595_2022.htm | media-alta | Título, fecha y D.O. confirmados; la URL es una compilación de MinTIC (aceptable, ver abajo) |
| `congreso2002` | VERIFICADA (mejora opcional de URL) | http://www.secretariasenado.gov.co/senado/basedoc/ley_0769_2002_pr003.html | alta | C.38 literal confirmado en Senado y SISJUR |

Ninguna entrada queda NO VERIFICADO. Ningún campo de autor, año, título, páginas o DOI requiere corrección. Cambios propuestos: solo la
URL de `congreso2002` (opcional) y, para `mintransporte2022`, una URL adicional (opcional).

### `selvaraju2020` (Grad-CAM) — VERIFICADA, confianza alta

- **URL abiertas:** `https://api.crossref.org/works/10.1007/s11263-019-01228-7` (200); `https://doi.org/10.1007/s11263-019-01228-7` con
  `Accept: application/x-bibtex` (200); `https://link.springer.com/article/10.1007/s11263-019-01228-7` (200); `https://arxiv.org/pdf/1610.02391v4` (200).
- **Campos comparados (coinciden):** autores y orden (Selvaraju, Cogswell, Das, Vedantam, Parikh, Batra); título literal; *International Journal
  of Computer Vision*; vol. 128; núm. 2; pp. 336–359; DOI. Metatags de Springer: `citation_publication_date` 2020/02, `citation_online_date` 2019/10/11.
- **Discrepancia (no es error):** Crossref `issued` y el BibTeX de doi.org dan 2019 (publicación en línea 11-oct-2019); la entrada usa 2020
  (`published-print` 2020-02, volumen 128(2)), que es el año del número impreso. Es coherente con la clave y con APA 7. Quien copie el BibTeX
  de doi.org obtendrá 2019: no mezclar los dos años.
- **Respaldo (06 l. 778–779, 797, 803):** arXiv:1610.02391v4, Sec. 3: «we first compute the gradient of the score for class c, yc (before the
  softmax), with respect to feature map activations Ak of a convolutional layer»; «We apply a ReLU to the linear combination of maps because
  we are only interested in the features that have a positive influence on the class of interest». Sec. 3.1: «Up to a proportionality constant
  (1/Z) that gets normalized-out during visualization, the expression for wkc is identical to αkc used by Grad-CAM (1). Thus, Grad-CAM is a
  strict generalization of CAM.» Con Z = H·W esto es consistente con «H·W·Grad-CAM_c = ReLU(CAM_c)» de 06 l. 780–781. **Sin hallazgo.**
- **BibTeX propuesto:** igual a la actual.

### `zhou2016` (CAM) — VERIFICADA, confianza alta

- **URL abiertas:** Crossref `10.1109/CVPR.2016.319` (200); doi.org BibTeX (200); CVF Open Access
  `https://openaccess.thecvf.com/content_cvpr_2016/html/Zhou_Learning_Deep_Features_CVPR_2016_paper.html` (200) y su PDF (200).
- **Campos comparados (coinciden):** autores y orden (Zhou, Khosla, Lapedriza, Oliva, Torralba); título; actas CVPR 2016 (junio); pp. 2921–2929; DOI; editorial IEEE (Crossref).
- **Respaldo (06 l. 779 y 964; CAM = GAP + una lineal):** PDF, resumen: «we revisit the global average pooling layer proposed in [13], and shed
  light on how it explicitly enables the convolutional neural network (CNN) to have remarkable localization ability»; Sec. 2: «A class activation map
  for a particular category indicates the discriminative image regions used by the CNN to identify that category». La igualdad con Grad-CAM la
  prueba Selvaraju et al. (Sec. 3.1), no Zhou: el blog cita a ambos en 964 y a Zhou solo para CAM en 779, correcto. **Sin hallazgo.**
- **BibTeX propuesto:** igual a la actual.

### `he2016` (ResNet) — VERIFICADA, confianza alta

- **URL abiertas:** Crossref `10.1109/CVPR.2016.90` (200); doi.org BibTeX (200); CVF
  `https://openaccess.thecvf.com/content_cvpr_2016/html/He_Deep_Residual_Learning_CVPR_2016_paper.html` (200) y su PDF (200).
- **Campos comparados (coinciden):** autores y orden (He, Zhang, Ren, Sun); título; actas CVPR 2016; pp. 770–778; DOI.
- **Respaldo (06 l. 561, 579, 588):** el PDF define la arquitectura de 18 capas (Tabla 1, columna «18-layer»; texto: «We first evaluate 18-layer
  and 34-layer plain nets»; figura de entrenamiento rotulada «ResNet-18»). Respalda «arquitectura de ResNet-18».
- **Hallazgo menor (no se corrigió el blog; avisar a José):** 06 l. 579 y 588 dicen «ResNet-18 preentrenada [@he2016]» y «arquitectura de [@he2016] con pesos
  de ImageNet». El artículo no distribuye pesos; los del proyecto son los de torchvision, cuya documentación
  (https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html, 200) dice: «ResNet18_Weights.IMAGENET1K_V1 : These weights
  reproduce closely the results of the paper using a simple training recipe.» La frase de 588 ya separa arquitectura (He) y pesos (ImageNet); solo la de 579
  podría leerse como si los pesos fueran del artículo. Sugerencia: añadir una cita de la documentación de torchvision para los pesos.
- **BibTeX propuesto:** igual a la actual.

### `deng2009` (ImageNet) — VERIFICADA (metadatos), confianza media

- **URL abiertas:** Crossref `10.1109/CVPR.2009.5206848` (200); doi.org BibTeX (200); `https://doi.org/10.1109/CVPR.2009.5206848` redirige a
  `https://ieeexplore.ieee.org/document/5206848/` (HTTP 202, sin contenido legible); Semantic Scholar API (200; clave DBLP `conf/cvpr/DengDSLL009`).
  **No abrieron:** image-net.org (sin conexión), copia de Princeton (404), ResearchGate (403). El texto del artículo no se pudo leer.
- **Campos comparados (coinciden):** autores y orden (Deng, Dong, Socher, Li L.-J., Li K., Fei-Fei); título «ImageNet: A large-scale hierarchical image database»;
  actas «2009 IEEE Conference on Computer Vision and Pattern Recognition»; pp. 248–255; junio de 2009; DOI. Crossref registra a los dos últimos autores con el nombre en
  el campo de apellido («Kai Li», «Li Fei-Fei»); Semantic Scholar/DBLP confirma el orden y que son «K. Li» y «Li Fei-Fei». La entrada («Li, Kai» y «Fei-Fei, Li») es correcta.
- **Respaldo (06 l. 557, 575, 588) — NO VERIFICADO:** el blog cita a Deng et al. para «normalización con la media y la desviación de ImageNet» y como origen de los «pesos de ImageNet».
  Con las fuentes abiertas solo se prueba que el artículo existe y describe la base ImageNet. Las constantes (media 0,485/0,456/0,406; desviación 0,229/0,224/0,225)
  aparecen en la documentación de torchvision («the values are first rescaled to [0.0, 1.0] and then normalized using mean=[0.485, 0.456, 0.406] and std=[0.229, 0.224, 0.225]»,
  misma URL de arriba); no se pudo comprobar que estén en Deng et al. **CANDIDATO A HALLAZGO** (condicionado a leer el PDF de Deng): citar a Deng para el conjunto de datos y a torchvision para las constantes y los pesos.
- **BibTeX propuesto:** igual a la actual. Si se confirma que Deng no trae las constantes, añadir una entrada de la documentación de torchvision (`TODO(cita)`; no se redactó aquí por no haber sido solicitada).

### `oms2011` — VERIFICADA, confianza alta

- **URL abiertas:** página del editor `https://www.who.int/publications/i/item/mobile-phone-use-a-growing-problem-of-driver-distraction` (200; «14 February 2011», «Number of pages 48», «ISBN: 9789241500890»);
  PDF `https://iris.who.int/server/api/core/bitstreams/fe5747e6-e877-4def-87af-46e8fc595ffa/content` (200, application/pdf).
- **Campos comparados (coinciden):** autor corporativo World Health Organization; año 2011; título «Mobile phone use: a growing problem of driver distraction»; ISBN 9789241500890 (el PDF imprime «978 92 4 150089 0»); «Suggested citation: … Geneva, Switzerland, World Health Organization, 2011».
- **Respaldo (06 l. 943–948; 10 l. 233–237) — confirmado en el PDF:**
  - «to date the effectiveness of any of these measures on mobile phone use while driving and more importantly, on crashes and injuries has yet to be adequately documented.» (resumen ejecutivo; el PDF no trae los guiones largos que sí trae la versión de JO-11). Respalda la cita y su lectura.
  - «To the extent that driver distraction is a problem for commercial drivers, employer policies may also be a viable approach, similar to efforts to combat driver drowsiness and fatigue among these groups.» (4.1.4 Employer policies). Respalda «may also be a viable approach».
  - «Employers are in a powerful position to limit their employees' exposure to distractive activities while using company vehicles […] Secondly, through training and implementation of regulations they can control exposure to risky behaviour (e.g. by banning mobile phone use…)» (4.1.4). Respalda política y capacitación (06 l. 943–944; 10 l. 233).
  - «the possibility that laws banning only hand-held mobile phones may actually increase the use of hands-free sets phones needs to be evaluated, particularly as based on the available evidence, using a hands-free phone while driving appears to have a similar risk to using a hand-held one.» Respalda «hipótesis a evaluar, no un resultado» (06 l. 947–948).
  - **Sin hallazgo.** Nota de estilo (no de existencia): autor y editorial son la misma entidad; APA 7 omite la editorial cuando coincide con el autor corporativo; revisar cómo la imprime `apa.csl`.
- **BibTeX propuesto:** igual a la actual.

### `mintransporte2022` — VERIFICADA, confianza media-alta

- **URL abiertas:** MinTIC `https://normograma.mintic.gov.co/mintic/compilacion/docs/resolucion_mintransporte_40595_2022.htm` (200); SISJUR (Secretaría Jurídica Distrital de Bogotá)
  `https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=126477` (200); normograma de Cancillería `https://cancilleria.gov.co/normograma/compilacion/docs/resolucion_mintransporte_40595_2022.htm` (200).
  No abrió: `https://normograma.mintransporte.gov.co/` (sin conexión). No se encontró entrada en Función Pública (búsqueda web sin resultado). No hay URL oficial de MinTransporte verificada.
- **Campos comparados (coinciden):** emisor Ministerio de Transporte; «RESOLUCIÓN 20223040040595 DE 2022 (julio 12)»; **Diario Oficial No. 52.102 de 21 de julio de 2022** (MinTIC y SISJUR; SISJUR: «Fecha de Expedición: 12/07/2022; Fecha de Entrada en Vigencia: 21/07/2022»);
  título literal: «Por la cual se adopta la metodología para el diseño, implementación y verificación de los Planes Estratégicos de Seguridad Vial y se dictan otras disposiciones». Año 2022 correcto.
- **¿Es aceptable el normograma de MinTIC?** Es un sitio oficial del Estado (compilación jurídica de MinTIC, copia del texto del D.O.), pero no es el emisor de la norma; es el que trae el texto del Anexo completo en línea (el que 06 cita para el Paso 8). Aceptable para la entrega, con SISJUR (también oficial; da fecha y D.O.) como respaldo. Mejor aún sería el D.O. 52.102 en la Imprenta Nacional (no consultado). Sugerencia opcional: añadir la URL de SISJUR en `howpublished`.
- **Vigencia:** el artículo 5 solo deroga la Res. 1565 de 2014. MinTIC anota que los artículos 1 a 4 están «compilados en el artículo 7.2.1 [a 7.2.4] de la Resolución 20223040045295 de 2022» (Resolución Única de Transporte): la norma sigue siendo la fuente citable y no se halló nota de derogatoria ni de modificación; el Anexo no figura como compilado. No se verificó la compilación misma.
- **Respaldo (06 l. 945–949; 10 l. 234–235) — confirmado:**
  - Considerandos, Ley 1503 de 2011 art. 12 (modificado por el art. 110 del Decreto-ley 2106 de 2019): «Toda entidad, organización o empresa del sector público o privado, que cuente con una flota de vehículos automotores o no automotores superior a diez (10) unidades, o que contrate o administre personal de conductores, deberá diseñar e implementar un Plan Estratégico de Seguridad Vial […] 2. Capacitaciones en seguridad vial a los trabajadores de su entidad organización o empresa independientemente del cargo o rol que desempeñe.» Hallazgo menor: 06 l. 944–945 dice «las empresas con flota de más de diez vehículos»; la norma tiene además la alternativa «o que contrate o administre personal de conductores» y habla de «unidades» automotores o no (matiz, no contradicción).
  - Anexo, Paso 8 («La organización debe diseñar e implementar, como mínimo los siguientes programas»): «3. Programa de Prevención de la Distracción: Procedimiento para controlar y monitorear la distracción en la conducción, el programa debe contener: mecanismo o equipo de control que se va a utilizar; responsables del programa y de monitorear la distracción de los conductores durante la conducción; […] procedimiento en caso de evidenciar distracción durante la conducción; mecanismos de comunicación y campañas de prevención de la distracción durante la conducción.» Respalda «mecanismo de control, responsables, procedimiento ante la distracción y campañas». La norma no menciona visión por computador (el blog lo dice: confirmado).
  - «2. Programa de Prevención de la Fatiga: Procedimiento para controlar la jornada de trabajo, horas de conducción y descanso de los conductores…». Respalda «control de jornada y descanso» y que es una medida distinta.
- **BibTeX propuesto:** igual a la actual (opcional: `howpublished = {Diario Oficial No. 52.102 del 21 de julio de 2022; también en https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=126477}`).

### `congreso2002` (Ley 769 de 2002, art. 131) — VERIFICADA, confianza alta

- **URL abiertas:** Secretaría del Senado `http://www.secretariasenado.gov.co/senado/basedoc/ley_0769_2002.html` (200) y `http://www.secretariasenado.gov.co/senado/basedoc/ley_0769_2002_pr003.html` (200; la página dice «última actualización: 15 de noviembre de 2026 - (Diario Oficial No. 53.685 - 9 de noviembre de 2026)»);
  SISJUR `https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=5557` (200).
- **Campos comparados:** emisor Congreso de la República; año 2002; título: «Por la cual se expide el Código Nacional de Tránsito Terrestre y se dictan otras disposiciones» (coincide con la entrada); D.O. 44.932 del 13-sep-2002 (texto definitivo; SISJUR añade D.O. 44.893 del 7-ago-2002); art. 131 «modificado por el artículo 21 de la Ley 1383 de 2010».
  **Discrepancia menor entre fuentes oficiales:** el Senado rotula «(6 de julio)» y SISJUR da expedición 06/08/2002 (el D.O. 44.893 es del 7 de agosto): no afecta la referencia (solo el año).
- **Respaldo (06 l. 947; 10 l. 236):** Senado, art. 131, literal C (multa de quince (15) SMLDV), numeral C.38: «Usar sistemas móviles de comunicación o teléfonos instalados en los vehículos al momento de conducir, exceptuando si estos son utilizados con accesorios o equipos auxiliares que permitan tener las manos libres.» Idéntico en SISJUR. Junto a C.38 la página del Senado trae un enlace «Jurisprudencia Vigencia» cuyo contenido es dinámico y no se pudo leer en el HTML descargado; el texto de C.38 no lleva marca de modificación posterior (otros numerales del artículo sí, p. ej. D.3 por la Ley 2435 de 2024). Respalda exactamente lo que dice el blog. **Sin hallazgo.**
- **BibTeX propuesto** (cambio opcional: la URL del Senado es la fuente que el proyecto prefiere para leyes; SISJUR queda como respaldo):

```bibtex
@misc{congreso2002,
  author       = {{Congreso de la República de Colombia}},
  year         = {2002},
  title        = {Ley 769 de 2002: Por la cual se expide el Código Nacional de Tránsito Terrestre y se dictan otras disposiciones},
  howpublished = {Art. 131, modificado por el art. 21 de la Ley 1383 de 2010},
  url          = {http://www.secretariasenado.gov.co/senado/basedoc/ley_0769_2002_pr003.html},
  urldate      = {2026-12-01},
}
```

### Hallazgos de respaldo (resumen para José; no se corrigió el blog)

1. **`deng2009` (06 l. 557, 575, 588) — CANDIDATO A HALLAZGO, condicionado:** el artículo se verificó solo por metadatos; no se pudo comprobar que fije la normalización (media/desviación) ni los pesos preentrenados. Fuente que sí los respalda: documentación de torchvision (`resnet18`).
2. **`he2016` (06 l. 579) — menor:** los pesos preentrenados no son del artículo (son los de torchvision, que solo «reproduce closely the results of the paper»).
3. **`mintransporte2022` (06 l. 944–945) — menor:** el umbral de la Ley 1503 art. 12 tiene la alternativa «o que contrate o administre personal de conductores».
4. Las demás afirmaciones citadas (Grad-CAM/CAM, ResNet-18 como arquitectura, las tres citas literales de la OMS, Paso 8 del PESV y C.38) están respaldadas por la fuente.
