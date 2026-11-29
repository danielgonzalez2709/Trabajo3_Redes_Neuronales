# Tarea JO-2 (blog) — Sección «Análisis descriptivo» y «Partición» de M2

Eres `redactor-tecnico` en la rama `dev/jose` del repositorio del Trabajo 3. Trabajas para José (dueño de M2).
Escribes en español neutro y profesional. Prohibido inventar cifras, referencias o hechos: **toda cifra sale de un archivo de
`results/` o `data/processed/`** que cites; si algo falta, `TODO(dato-faltante)` / `TODO(cita)` y lo reportas. No cambies el
Spec. No hagas commits.

## Qué editas
Solo `blog/secciones/06-m2-conduccion.md`. Hoy tiene la estructura con marcadores `<!-- pendiente: José (JO-2) -->`.
Llena las siete subsecciones de «Análisis descriptivo» (núcleo §5.12, en este orden y con estos nombres) y agrega, después,
una sección `### Partición` (como hizo M3 en `blog/secciones/07-m3-recomendacion.md`, que es tu referencia de estilo, formato
de figuras y tablas numeradas, y nivel de detalle). No escribas el caso de uso, los modelos ni la fundamentación (otras tareas);
deja el marcador general del módulo para lo que falta.

## Lee
- `docs/spec/SPEC.md` §0, §5.12 y el Anexo, módulo M2 (datos, tareas 2 y 3).
- `docs/spec/partes/jose.md` §3.1 (JO-1, D1–D5) y §3.2 (JO-3, D1–D9).
- Fuentes y cifras de JO-1: `results/data/m2/eda/{ficha.json,calidad.csv,diccionario.json,procesado.json}` y
  `docs/investigacion/JO-1_fuentes_m2.md` (cómo se construyó el conjunto según el artículo, aumento previo, discrepancias
  artículo vs. medido: 400×600 / «October 2024» frente a 640×480 en el 91 % y fechas de 2019 y sept-2024; cita APA del
  artículo y del conjunto **tal como están en ese archivo**).
- JO-2: `results/data/m2/eda/` (`balance_clases.csv`, `resolucion_por_clase.csv`, `brillo_*.csv/json`,
  `duplicados_resumen.json`, `hipotesis.json`) y `results/data/m2/eda/anotacion/` (`libro_codigos.json`, `acuerdo.json`,
  `cruces.json`, `cruce_*.csv`, `muestra.csv`). Figuras en `blog/docs/figures/m2/` (balance, brillo, ejemplos, cruces).
- JO-3: `results/data/m2/particion/{resumen.json,pares_cercanos.csv,frontera.csv}` y
  `blog/docs/figures/m2/frontera_duplicados.png`.

## Contenido obligatorio
- **Ficha / Diccionario y calidad:** fuente y cita, imágenes, clases, resoluciones; cómo se construyó según el artículo,
  incluido el aumento previo; 10 ilegibles; preprocesado (224×224, JPEG 85) y la diferencia declarada con la app.
- **Variable objetivo:** balance por clase y por split.
- **Estructura y heterogeneidad:** iluminación (brillo; la diferencia entre clases con todas las imágenes frente a una imagen
  por grupo, y por qué los casi duplicados inflan la significancia), ángulo y tipo de vehículo, duplicados.
  Para ángulo y vehículo declara el método con honestidad: la fuente no los etiqueta; muestra de 100 imágenes (20 por clase,
  una por grupo, semilla 2026); **pre-anotación por IA revisada por un integrante (José)** con el libro de códigos; acuerdo y
  kappa de `acuerdo.json`; número de correcciones reales (19; en una vigésima la etiqueta revisada coincidió con la de la IA);
  limitaciones: posible anclaje (revisó viendo la etiqueta de la IA, sin segundo anotador; el acuerdo perfecto en vehículo no
  mide fiabilidad independiente), la muestra de una imagen por grupo no representa las marginales del conjunto, n = 100 →
  conclusiones exploratorias. Hallazgo principal: vehículo × ángulo asociado; clase × vehículo y clase × ángulo no
  significativos.
- **Hipótesis explícitas:** las 7 de `hipotesis.json`, en tabla, con enunciado y justificación breve.
- **Implicaciones para el modelado:** partición por grupos, aumentos (cuáles tendría sentido usar dados los hallazgos, sin
  decidirlos: márcalos como propuesta para JO-5), resolución, evaluación por subgrupos de vehículo/ángulo.
- **Veredicto de las hipótesis:** todas `pendiente` hasta modelar (dilo y deja la tabla preparada).
- **Partición:** método (pHash con espejo, ResNet-18 congelada, marca de tiempo), umbrales y por qué, grupos, 70/15/15 por
  clase, 0 pares cruzados, huella, la figura de la frontera y la **fuga residual por conductor** declarada con las cifras de
  `resumen.json` (`fuga_residual`).
- Figuras y tablas numeradas, con pie y citadas en el texto. Números con coma decimal y espacio fijo para miles, como el
  resto del blog.
- Método estadístico: describe lo que el código hace (Kruskal-Wallis, Brown-Forsythe, chi² por permutación con 20 000
  permutaciones, V de Cramér, Fisher). Para ε² de Kruskal-Wallis deja `TODO(cita)`: no cites ninguna referencia que no esté
  ya en `docs/investigacion/` o en la bibliografía del blog.

## Reporte final (corto)
Qué escribiste, lista de cifras con el archivo de origen de cada una, `TODO` que dejaste y dudas para José.
