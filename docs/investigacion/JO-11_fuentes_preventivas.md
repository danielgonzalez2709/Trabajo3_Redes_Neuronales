# JO-11 — Fuentes: referencias de M2 y medidas preventivas

Consulta: 1-dic-2026. Investigador de fuentes (Sonnet). Claves en `blog/references.bib` (añadidas al final).

## 1. Referencias verificadas

| Clave | Fuente primaria abierta | Resultado |
|---|---|---|
| `afridi2024` | https://doi.org/10.17632/mzb4b6dff3.1 (DataCite + página de Mendeley Data) | Verificado. Versión 1, 15-nov-2024, CC BY 4.0, Daffodil International University |
| `afridi2025` | Crossref `10.1016/j.dib.2025.111529` | Verificado. Data in Brief, vol. 60, art. 111529, junio de 2025 |
| `selvaraju2020` | Crossref `10.1007/s11263-019-01228-7` | Verificado. IJCV 128(2), 336–359 (en línea 11-oct-2019) |
| `zhou2016` | Crossref `10.1109/CVPR.2016.319` | Verificado. pp. 2921–2929 |
| `he2016` | Crossref `10.1109/CVPR.2016.90` | Verificado. pp. 770–778 |
| `ioffe2015` | https://proceedings.mlr.press/v37/ioffe15.html | Verificado. PMLR 37, pp. 448–456, ICML 32 (editores Bach y Blei) |
| `loshchilov2019` | https://arxiv.org/abs/1711.05101 | Verificado en arXiv (Comments: «Published as a conference paper at ICLR 2019»). OpenReview no abrió; sin páginas |
| `akiba2019` | Crossref `10.1145/3292500.3330701` + arXiv 1907.10902 | Verificado. KDD '19, pp. 2623–2631 |
| `bergstra2011` | NeurIPS Proceedings (página y BibTeX oficiales) | Verificado. NIPS 24; el BibTeX oficial no trae páginas: no se agregaron |
| `deng2009` | Crossref `10.1109/CVPR.2009.5206848` | Verificado. pp. 248–255 |

### Discrepancias frente al encargo
1. **`selvaraju2020`**: el artículo salió en línea en 2019 (11-oct-2019) pero el volumen 128 es de 2020 (febrero). Se usó 2020, coherente con la clave. (JO-7 anotaba «IJCV, 2019/2020» sin fijar: ya queda fijo.)
2. **`loshchilov2019`**: no tiene DOI de editor (ICLR no lo emite). Se usó el DOI de arXiv (`10.48550/arXiv.1711.05101`) y la URL de arXiv. La fecha de primera versión es 2017; el año 2019 es el de ICLR.
3. **`afridi2024`**: Crossref/DataCite escriben el nombre de la tercera autora de dos formas («Moon, Ms. Nazmun Nessa» y «Nessa Moon, Ms. Nazmun»); Mendeley muestra «Ms. Nazmun Nessa Moon». Se escribió «Moon, Nazmun Nessa» (sin el tratamiento «Ms.»); decisión editorial menor, TODO(cita) si el profesor exige el nombre literal.
4. **`afridi2025`**: el título del artículo es «A multi-class driver behavior dataset for real-time detection and road safety enhancement» (distinto del título del conjunto, «Multi-Class Driver Behavior Image Dataset»). Crossref no devuelve número de fascículo: es artículo con número (111529), sin `number`.
5. **`akiba2019`**: Crossref devuelve el título truncado («Optuna»); el título completo es el de arXiv/ACM: «Optuna: A Next-generation Hyperparameter Optimization Framework».
6. **`deng2009`**: Crossref registra a los dos últimos autores con el nombre en un campo mal separado («Kai Li, », «Li Fei-Fei, »); se normalizó a «Li, Kai» y «Fei-Fei, Li».
7. **`bergstra2011`** y **`loshchilov2019`**: sin páginas (no existen en la fuente primaria consultada); no se inventaron.

## 2. Medidas preventivas no basadas en el modelo (D9)

Solo medidas que la fuente respalda con frase literal. No se encontró fuente primaria de la ANSV de Colombia sobre flotas (la búsqueda solo devolvió material de Argentina, España y EE. UU. y prensa): no se incluyó nada de la ANSV. Tampoco se encontró un estudio revisado por pares sobre eficacia de intervenciones en flotas: no se incluyó (TODO(cita) si JO-11 quiere afirmar eficacia).

### M-1 Política de empresa que prohíba o limite el uso del teléfono al conducir (flotas)
- Cita: World Health Organization. (2011). *Mobile phone use: a growing problem of driver distraction*. World Health Organization. [`oms2011`]
- URL: https://www.who.int/publications/i/item/mobile-phone-use-a-growing-problem-of-driver-distraction (PDF: https://iris.who.int/server/api/core/bitstreams/fe5747e6-e877-4def-87af-46e8fc595ffa/content). Consulta: 1-dic-2026.
- Fragmento (§4.1.4 «Employer policies», p. 36 del informe): «Employers are in a powerful position to limit their employees' exposure to distractive activities while using company vehicles through a number of mechanisms […] Secondly, through training and implementation of regulations they can control exposure to risky behaviour (e.g. by banning mobile phone use, or mandating seat-belt or helmet use).»
- Alcance: para conductores profesionales, el mismo apartado dice: «To the extent that driver distraction is a problem for commercial drivers, employer policies may also be a viable approach, similar to efforts to combat driver drowsiness and fatigue among these groups.» (formulado como «puede ser», no como eficacia demostrada).

### M-2 Capacitación de los conductores
- Misma fuente (`oms2011`), mismo fragmento: «through training and implementation of regulations they can control exposure to risky behaviour».
- Norma colombiana: Ley 1503 de 2011, art. 12 (modificado por el art. 110 del Decreto-ley 2106 de 2019), transcrita en la Resolución 20223040040595 de 2022 (Ministerio de Transporte, Diario Oficial 52.102 del 21-jul-2022) [`mintransporte2022`]. URL: https://normograma.mintic.gov.co/mintic/compilacion/docs/resolucion_mintransporte_40595_2022.htm (también https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=126477). Consulta: 1-dic-2026.
- Fragmento (considerandos, cita del art. 12): «Toda entidad, organización o empresa del sector público o privado, que cuente con una flota de vehículos automotores o no automotores superior a diez (10) unidades, o que contrate o administre personal de conductores, deberá diseñar e implementar un Plan Estratégico de Seguridad Vial […] que contendrá como mínimo: […] 2. Capacitaciones en seguridad vial a los trabajadores de su entidad organización o empresa independientemente del cargo o rol que desempeñe.»

### M-3 Programa de prevención de la distracción dentro del PESV (control de móviles, campañas, procedimiento ante la distracción)
- Cita: Ministerio de Transporte. (2022). *Resolución 20223040040595 de 2022: Por la cual se adopta la metodología para el diseño, implementación y verificación de los Planes Estratégicos de Seguridad Vial y se dictan otras disposiciones*. Diario Oficial No. 52.102. [`mintransporte2022`]
- URL: https://normograma.mintic.gov.co/mintic/compilacion/docs/resolucion_mintransporte_40595_2022.htm. Consulta: 1-dic-2026.
- Fragmento (Anexo, Paso 8 «Programas de gestión de riesgos críticos y factores de desempeño», «La organización debe diseñar e implementar, como mínimo los siguientes programas»): «3. Programa de Prevención de la Distracción: Procedimiento para controlar y monitorear la distracción en la conducción, el programa debe contener: mecanismo o equipo de control que se va a utilizar; responsables del programa y de monitorear la distracción de los conductores durante la conducción; identificación de las principales distracciones de los conductores; frecuencia de evaluación de los resultados del programa; procedimiento en caso de evidenciar distracción durante la conducción; mecanismos de comunicación y campañas de prevención de la distracción durante la conducción. Los factores de desempeño de la prevención de la distracción, entre otros pueden ser: control del uso de teléfonos móviles, control del uso de elementos distractores dentro del vehículo.»
- Nota: este es el apoyo normativo más cercano a la política de alertas de JO-8 (un «mecanismo o equipo de control» de la distracción); la norma no menciona visión por computador.

### M-4 Prevención de la fatiga: control de jornada, horas de conducción y descanso (pausas)
- Misma fuente (`mintransporte2022`), Anexo, Paso 8.
- Fragmento: «2. Programa de Prevención de la Fatiga: Procedimiento para controlar la jornada de trabajo, horas de conducción y descanso de los conductores […] Los factores de desempeño de la prevención de la fatiga, entre otros pueden ser: promover el cumplimiento de la jornada laboral del personal que conduce un vehículo para los desplazamientos laborales; sustituir incentivos de pago asociados al exceso de kilómetros recorridos diariamente; controlar la jornada de descanso entre turnos; controlar los sitios y horarios de descanso durante la jornada laboral.»
- Límite: la norma habla de fatiga, no de distracción; la relación fatiga–distracción no la afirma la fuente. Para el blog, presentarla como medida de gestión de la conducción segura, no como medida «contra la distracción». El apartado de la OMS (§4.1.4) las equipara solo así: «similar to efforts to combat driver drowsiness and fatigue».

### M-5 Norma colombiana sobre el uso del celular al conducir (prohibición salvo manos libres)
- Cita: Congreso de la República de Colombia. (2002). *Ley 769 de 2002: Por la cual se expide el Código Nacional de Tránsito Terrestre y se dictan otras disposiciones*, art. 131 (modificado por el art. 21 de la Ley 1383 de 2010). [`congreso2002`]
- URL: https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=5557 (Régimen Legal de Bogotá, texto compilado). Consulta: 1-dic-2026.
- Fragmento (art. 131, literal C, numeral C.38; multa de quince (15) smldv según el encabezado del literal C): «C.38. Usar sistemas móviles de comunicación o teléfonos instalados en los vehículos al momento de conducir, exceptuando si estos son utilizados con accesorios o equipos auxiliares que permitan tener las manos libres.»
- Vigencia: la compilación consultada muestra el art. 131 como «Modificado por el art. 21, Ley 1383 de 2010» con ese texto; no se revisó el Diario Oficial ni modificaciones posteriores fuera de esa compilación. Confianza media-alta; TODO(cita) si el profesor pide confirmación en la Secretaría del Senado (su sitio no respondió desde el entorno).

### M-6 Prohibir solo el teléfono en la mano no basta (evidencia de la OMS)
- Fuente `oms2011`, resumen ejecutivo (el informe numera el resumen en las pp. i-iv de la edición; el pasaje no se ubicó por número de página): «the possibility that laws banning only hand-held mobile phones may actually increase the use of hands-free sets phones needs to be evaluated, particularly as based on the available evidence, using a hands-free phone while driving appears to have a similar risk to using a hand-held one.»
- Útil para matizar M-5: la norma colombiana permite manos libres; la OMS (2011) dice que el riesgo es similar. Es una hipótesis «a evaluar», no un resultado: citarla así.
- Salvedad de la misma fuente sobre TODAS las medidas M-1 a M-6 (resumen ejecutivo): «to date the effectiveness of any of these measures on mobile phone use while driving – and more importantly, on crashes and injuries – has yet to be adequately documented.» El blog no debe afirmar que las medidas reducen siniestros.

## 3. Claves para el blog (medidas)
`oms2011` (M-1, M-2, M-6), `mintransporte2022` (M-2, M-3, M-4), `congreso2002` (M-5).

## 4. Sin fuente (no incluidas)
Pausas activas con cifras concretas, límites de horas de conducción, sanciones de la ANSV y eficacia medida de cada medida: sin fuente primaria hallada (la Resolución Única 20223040045295/2022 no trae cifras de pausas según `CA-2_verificacion.md`; no se reabrió). No se dejan en el blog como hechos.
