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
