# JO-11 — investigador-fuentes (Sonnet) — prompt literal

Tarea JO-11 del Trabajo 3 (rama `dev/jose`, repo en el directorio actual): referencias del blog de M2 y fuentes para medidas
preventivas. Dos entregables.

## 1. Referencias verificadas en `blog/references.bib`
Agrega al final de `blog/references.bib` (siguiendo el formato de las entradas existentes; no modifiques las que ya están) estas
entradas con EXACTAMENTE estas claves, verificando cada una en la fuente primaria (DOI, página del editor o arXiv):
- `afridi2024`: conjunto «Multi-Class Driver Behavior Image Dataset», Mendeley Data, DOI 10.17632/mzb4b6dff3.1.
- `afridi2025`: artículo en Data in Brief, DOI 10.1016/j.dib.2025.111529 (autores, año, volumen y número de artículo reales).
- `selvaraju2020`: Grad-CAM, International Journal of Computer Vision, DOI 10.1007/s11263-019-01228-7.
- `zhou2016`: «Learning Deep Features for Discriminative Localization» (CVPR 2016).
- `he2016`: «Deep Residual Learning for Image Recognition» (CVPR 2016).
- `ioffe2015`: «Batch Normalization…» (ICML 2015, PMLR).
- `loshchilov2019`: «Decoupled Weight Decay Regularization» (ICLR 2019).
- `akiba2019`: «Optuna: A Next-generation Hyperparameter Optimization Framework» (KDD 2019).
- `bergstra2011`: «Algorithms for Hyper-Parameter Optimization» (NeurIPS 2011).
- `deng2009`: «ImageNet: A large-scale hierarchical image database» (CVPR 2009).
Si algún dato (año, páginas, DOI) difiere de lo que dice esta lista, manda la fuente primaria y repórtalo como discrepancia.
Si una referencia no se puede verificar, no la agregues y repórtalo. Prohibido inventar campos.

## 2. Medidas preventivas no basadas en el modelo (decisión D9 de JO-11)
Busca fuentes primarias y oficiales (OMS, Agencia Nacional de Seguridad Vial de Colombia, normas colombianas en sitios oficiales,
estudios revisados por pares) sobre medidas para reducir la conducción distractiva en flotas o conductores profesionales:
capacitación, políticas de uso del teléfono, pausas, normas colombianas sobre el uso del celular al conducir. Escribe
`docs/investigacion/JO-11_fuentes_preventivas.md` con: cada medida en una línea, la cita APA 7, la URL, la fecha de consulta y la
frase literal de la fuente que la respalda. Solo medidas respaldadas por la fuente; si para una medida no hay fuente, no la pongas.
Para las que vayan al blog, agrega su entrada al .bib con claves `apellido_o_entidadAÑO` en minúsculas y dilas en el reporte.

## Reglas
- No toques otros archivos. No hagas commits.
- Reporta: entradas agregadas (clave → DOI/URL), discrepancias encontradas y medidas con su clave.
