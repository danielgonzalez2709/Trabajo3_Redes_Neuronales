# JJ-8/JJ-9 R3 - revisor-spec (2026-11-30)

Veredicto: **APROBADO CON CAMBIOS** (0 bloqueantes, 7 menores).

Comprobaciones ejecutadas: hook `blog/hooks/reporte.py` sobre `blog/docs/index.md` (41 claves citadas = 41 entradas del `.bib`; 0 citas sin
entrada, 0 entradas sin cita; las 41 llevan `doi` o `url`); `mkdocs build --strict` sin errores (carpeta temporal fuera del repo; lista de
referencias leida de `index.html`); `pytest tests/test_blog.py`: 22 pasadas; Paszke et al. lista 19 autores + puntos suspensivos + el
ultimo (correcto en APA 7); orden alfabetico correcto.

## 1. Seccion 02 frente al inventario F1

Cobertura completa: neurona y capa densa; activaciones ReLU, sigmoide, tanh, softplus, softmax e identidad (todas las del inventario,
ninguna ajena); retropropagacion con ejemplo numerico reproducible (evidencia en `alucinaciones/evidencias/JJ-8/`); SGD con momento, Adam
con L2 acoplado y AdamW (los tres optimizadores del inventario, sin programador de lr, como declara); regularizacion: L2 acoplado,
decaimiento desacoplado, dropout, dropout de id, parada temprana, BN, aumento y recorte de gradiente, y AMP en el apartado de PyTorch.
Los valores de las tablas coinciden con el inventario, con las configs de M2 y M3 y con `origin/dev/andres` `d4e4ab9` (M1). Las tres
tablas tienen titulo y fuente y se citan antes de aparecer (lineas 35, 201 y 224 frente a 76, 205 y 291). No hay rutas dentro de las
frases (solo en `Fuente:` de las tablas y en comentarios HTML). Remite a la seccion de cada modulo.

Hallazgos (todos menores):

- M-1 `blog/secciones/02-fundamentos-comunes.md:181-182` (Anexo, ecuaciones del optimizador): «en las tres redes que lo usan» esta bajo
  Adam, pero Adam con L2 lo usan 2 redes (M1 GRU y M3); con AdamW son 4. Correccion: «en las cuatro redes que usan Adam o AdamW (M1 GRU,
  M3, CNN propia y ajuste fino de M2)».
- M-2 `02-fundamentos-comunes.md:312-313` y `:47-48` (Anexo, fundamentacion propia de cada modulo): remite a la seccion «M1 - Redes
  neuronales para series de tiempo» para la GRU, la LSTM y las perdidas de conteo y pinball, pero `04-m1-redes.md` es un esqueleto vacio
  (pendiente Andres, AN-4) y la LSTM no esta entre las redes finales (inventario seccion 0). Correccion: quitar «y la LSTM» y dejar
  anotado que el enlace depende de la seccion de Andres; no es defecto de JJ-8, pero debe constar en el PR.
- M-3 `02-fundamentos-comunes.md:78, 207, 293` (Fuente de las tablas): dicen «rama de AN-4 y AN-5, aun no en main»; al fusionar esa rama
  hay que quitar la frase y repetir la medicion (ya hay comentarios `revisar: Andres` en las lineas 8, 49, 217 y 307).
- M-4 (opcional) La seccion no dice que el ajuste fino de M2 parte de pesos preentrenados de ImageNet; una frase en la fila M2 de la
  tabla de optimizadores evita que se lea como entrenamiento desde cero. El congelamiento (inventario seccion 3) no se menciona, y es
  correcto porque el modelo final descongela todo.

## 2. Bibliografia (JJ-9)

Todas las entradas tienen evidencia en A (`JJ-9_verificacion_bibliografia.md`) o B (`..._parteB.md`). Lo verificado en A pero no anadido al
`.bib` (`cremonesi2010`, `fleder2009`, Gini y HHI) queda sin cita y con su `TODO(cita)` en 07: coherente. R2 (`alucinaciones/evidencias/JJ-9/r2_urls_salida.txt`
y `r2_dois_salida.txt`): 29 URL con HTTP 200 y todos los DOI resuelven y coinciden con Crossref.

- M-5 `blog/references.bib`, entrada `mineducacion2021` (JJ-9 aceptacion «URL que resuelve»): en `r2_urls_salida.txt:96` la URL devolvio
  HTTP 500. Reconsultada hoy con `curl -L`: HTTP 200 (fallo transitorio), pero la evidencia guardada dice 500. Correccion: repetir
  `r2_urls.py` para esa entrada y dejar el 200 en la salida (o usar la URL larga del portal que la parte B verifico, linea 243). Ademas
  la entrada agrupa en `howpublished` tres paginas por identificador sin URL; la parte B proponia claves hermanas y cambiar el texto de
  `03`: no hacerlo es correcto (regla de la tarea) pero debe quedar como [PROPUESTO] para Camila.
- M-6 `references.bib`, entrada `holm1979`: la URL de JSTOR responde 200 pero con la pagina «Client Challenge» (`r2_urls_salida.txt:114`) y
  A la marca VERIFICADA PARCIAL (sin DOI, sin Crossref; solo un registro secundario). El comentario de la entrada no lo dice. Correccion:
  anadir al `.bib` «verificada solo por registro secundario; JSTOR no abrio (JJ-9 A, entrada 9)» o conseguir una segunda fuente. Igual
  para `tomczak2014` (la URL devuelve «High Load - Verifying Browser»; B confirma la formula en el texto).
- Formato APA 7 de la lista renderizada: correcto (autores, anos, «s. f.» en OSI y CC con «Recuperado ... de», actas con «En ... (Eds.)»,
  DOI como URL). Incoherencia: `afridi2024` sale «(Version 1) [Data set]» con el tipo en ingles y los demas «[Conjunto de datos]»
  (campo `type = {Data set}` en `references.bib`; cambiar a `{Conjunto de datos}`). `dane2024` y `mineducacion2021` imprimen un ano
  distinto del de la clave (2025 y 2024): documentado en los comentarios, aceptable.

## 3. Reemplazos en secciones de otros duenos

- `03-m1-datos-descriptivo.md:369`, `05-m1-operacion.md:216`: solo se quito el `TODO(cita)` y se puso la clave. Conforme.
- `06-m2-conduccion.md`: linea 22 (`[@afridi2024; @afridi2025]`, mas el borrado del TODO y de una linea en blanco) y 191 (`[@tomczak2014]`).
  Conforme. En la linea 205 se reescribio el comentario `TODO(cita)` (se quito la parte de epsilon cuadrado y quedo el resto de las
  pruebas): es edicion de una marca, no de texto visible; el TODO restante sigue vigente.
- Ningun cambio de texto visible en secciones ajenas fuera de la regla.

`07-m3-recomendacion.md` (seccion de Juan Jose):
- M-7 `07-m3-recomendacion.md:706-707` (render): al borrar el comentario `TODO(cita)` de Optuna se eliminaron tambien las dos lineas en blanco
  que lo rodeaban; «Por que se acota lambda: la solucion nula» queda pegado al parrafo anterior y se funde con el. Correccion: restaurar
  una linea en blanco entre «...optimiza para ese grupo.» y ese titulo en negrita.
- Lineas 263-265: se anadio texto, no solo clave: el 0,147 como delta de Cliff equivalente a d de Cohen 0,20 (romano2006; respaldado por A,
  linea 110) y la V de Cramer corregida por sesgo (bergsma2013; respaldado por `eda.py:426`). Aceptable. Las citas de Holm, NDCG
  (Jarvelin), cobertura (Ge), ALS (Hu), BPR (Rendle), Optuna, TPE, t-SNE y Wilson son coherentes con A. Quedan `TODO(cita)` honestos
  para Gini/HHI y recall@K. Jeffreys, Poisson y bootstrap no tienen cita (no estaban en la tarea).
- El archivo esta con terminadores CRLF en el arbol (el indice los tiene LF; `git diff` avisa): normalizar a LF antes del commit para
  que el diff no abarque las 1 580 lineas.

## 4. Marcas pendientes en `blog/secciones/*.md`

| Archivo:linea | Marca | Dueno |
|---|---|---|
| `03-m1-datos-descriptivo.md:485` | `TODO(cita)` Decreto 1075 de 2015 (titulo, fecha, URL oficial) | Camila |
| `05-m1-operacion.md:388` | `TODO(cita)` fecha y vigencia de la Res. 264 de 2020 en el normograma | Camila |
| `06-m2-conduccion.md:205` | `TODO(cita)` Brown-Forsythe, V de Cramer, Fisher, kappa de Cohen | Jose |
| `07-m3-recomendacion.md:267` | `TODO(cita)` Gini y HHI | Juan Jose |
| `07-m3-recomendacion.md:630` | `TODO(cita)` recall@K / acierto@K | Juan Jose |
| `10-etica.md:3`, `11-uso-ia.md:24` | mencion de la convencion `TODO(cita)` (no son marcas pendientes) | - |

Marcas `[VERIFICAR...]`: ninguna en `blog/secciones/`. En `02` hay siete comentarios `revisar` (Andres, Jose, Juan Jose) que no son marcas de cita.

## Resumen
Cumple el Anexo (neurona, activaciones, retropropagacion, optimizadores, regularizacion; bibliografia verificable y citada). A aplicar
antes del PR: M-1, M-5, M-6 y M-7; los demas, a criterio.
