# Tarea JO-2 (fase A) — Descriptivo de M2: medición + muestra pre-anotada

Eres `analista-experimentos` en la rama `dev/jose` del repositorio del Trabajo 3. Trabajas para José (dueño de M2).
Idioma de los artefactos: español neutro y profesional (identificadores en el estilo que ya usa `src/m2_conduccion/`).
No cambies el Spec. Lo [PROPUESTO]/[PENDIENTE] lo escalas en tu reporte. Prohibido inventar datos, cifras o referencias:
si falta algo, `TODO(dato-faltante)` / `TODO(cita)` y lo reportas. Los experimentos no usan internet. Prueba primero, luego código.

## Lee antes de empezar
- `docs/spec/SPEC.md`: §0, §5.5, §5.12 (plantilla común y contratos de `ficha.json` / `hipotesis.json`) y el Anexo, módulo M2,
  tarea 2 («Analicen el balance de clases, la variabilidad de iluminación, ángulo y tipo de vehículo, y la presencia de imágenes
  duplicadas o casi idénticas. Formulen hipótesis sobre qué clases serán más difíciles de separar y por qué.»).
- `docs/spec/partes/jose.md` §3.1 (JO-1, D1–D5) y §3.2 (JO-3, D1–D9).
- Lo que ya existe: `data/processed/m2/indice.csv` (id, archivo, clase, grupo_duplicado, split, ancho, alto),
  `data/processed/m2/origen.csv`, `results/data/m2/eda/{ficha.json,calidad.csv,diccionario.json,procesado.json}`,
  `results/data/m2/particion/{resumen.json,pares_cercanos.csv,frontera.csv}`, `src/comun/eda.py`, `src/viz/estilo.py`,
  `src/comun/seeds.py`, `src/comun/cli.py` (el subcomando `m2-eda` apunta a `src/m2_conduccion/eda.py:main`, que debes crear),
  y como referencia de estilo el descriptivo de M3: `src/m3_recomendacion/` + `configs/m3/eda.yaml`.

## Qué haces en esta fase (A)
1. `src/m2_conduccion/eda.py` + `configs/m2/eda.yaml` (todos los parámetros en la config) + pruebas en `tests/test_eda_m2.py`
   (primero las pruebas). `python run.py m2-eda --config configs/m2/eda.yaml` escribe en `results/data/m2/eda/`:
   - **Sección 3, balance:** imágenes por clase (conteo y %), también por split.
   - **Resolución:** distribución de `ancho`×`alto` originales por clase (ya medidos en JO-1; no los recalcules desde otra fuente).
   - **Sección 4, iluminación:** brillo medio por imagen (media de la luminancia sobre las 224×224 versionadas; documenta la
     fórmula exacta de luminancia que uses y de dónde sale) → resumen por clase (media, cuantiles) y una prueba de diferencias
     entre clases con su tamaño de efecto. Describe el resultado; no fuerces conclusiones.
   - **Sección 4, duplicados:** resumen tomado de `results/data/m2/particion/resumen.json` (grupos, tamaño del mayor, fuga
     residual); no recalcules la partición.
   - **Muestra para anotar:** 20 imágenes por clase (100 en total), cada una de un `grupo_duplicado` distinto dentro de su clase
     y sin repetir grupo entre clases si es posible; semilla `muestra.semilla: 2026` en la config, determinista. Escribe
     `results/data/m2/eda/anotacion/muestra.csv` con columnas
     `id, archivo, clase, grupo_duplicado, split, vehiculo_ia, angulo_ia, vehiculo_humano, angulo_humano, nota`.
     Las columnas `*_humano` y `nota` quedan VACÍAS (las llena José). Si `m2-eda` se vuelve a correr, NUNCA debe pisar
     anotaciones humanas ya escritas (pruébalo).
   - Figuras (con `src/viz/estilo.py`) en `blog/docs/figures/m2/`: balance por clase, brillo por clase, grilla de ejemplos
     (una fila por clase).
2. **Pre-anotación por IA (tú mismo):** mira cada una de las 100 imágenes de la muestra (léelas una por una con la herramienta
   de lectura de imágenes, no por lotes ni por hoja de contacto) y llena `vehiculo_ia` y `angulo_ia` con este libro de códigos
   aprobado por José el 28-nov (no agregues categorías):

   | Variable | Categorías | Criterio |
   |---|---|---|
   | `vehiculo` | `bus` / `automovil` / `no_determinable` | bus = volante grande casi horizontal, pasamanos o avisos; automóvil = consola, asiento tapizado, cinturón |
   | `angulo` | `lateral` / `diagonal` / `frontal` / `no_determinable` | lateral = perfil del conductor (se ve un ojo); diagonal = desde el acompañante, más de media cara visible; frontal = desde el tablero, cara de frente |

   Ante la duda usa `no_determinable`. No mires la clase para decidir el vehículo o el ángulo. Las etiquetas de IA van en un
   archivo aparte que el código fusiona (p. ej. `results/data/m2/eda/anotacion/pre_anotacion_ia.csv` con `id, vehiculo_ia,
   angulo_ia`), para que la pre-anotación quede trazable como dato de IA. Guarda el libro de códigos en
   `results/data/m2/eda/anotacion/libro_codigos.json` (categorías, criterios, fecha, aprobado por José, anotador = IA
   pre-anota y José revisa).
3. Hojas de revisión para José: `results/data/m2/eda/anotacion/revision_NN.jpg` (10 hojas de 10 imágenes), cada imagen con su
   `id` y las dos etiquetas de IA escritas encima, en el mismo orden que `muestra.csv`.

## Qué NO haces en esta fase
- No escribes `hipotesis.json` ni el blog ni tablas de cruce clase × vehículo / clase × ángulo: dependen de la revisión de José
  (fase B).
- No tocas `src/comun/`, `run.py`, `requirements.txt`, el núcleo ni archivos de otros módulos. Si te falta una dependencia,
  repórtalo.
- No haces commits.

## Aceptación
- `python run.py m2-eda --config configs/m2/eda.yaml` corre sin internet y es determinista (dos corridas → mismos archivos,
  salvo que preserve anotaciones humanas).
- `pytest tests/test_eda_m2.py` y la suite existente de M2 pasan.
- La muestra cumple: 20 por clase, grupos distintos, columnas humanas vacías, 100 etiquetas de IA válidas.

## Reporte final (corto)
Archivos creados, comandos corridos con su resultado, cifras clave (balance, brillo por clase, distribución de las etiquetas
de IA por clase), cualquier duda o `TODO`, y lo que escalas a José.
