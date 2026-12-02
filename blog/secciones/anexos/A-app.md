### Anexo A. Aplicación web: contratos, páginas y limitaciones

<!-- DA-9 (Daniel). Detalle de la sección «Aplicación web»; texto de DA-9b revisado el 2026-11-30. -->

#### Arquitectura

La app es un sitio **estático**: Next.js (TypeScript) configurado con `output: "export"` (`app/next.config.mjs`), que se publica
en Vercel con la carpeta `app` como raíz del proyecto. Toda la inferencia ocurre en el navegador de quien la usa:

- **M1 y M3** se calculan desde archivos JSON: el pronóstico de M1 ya viene calculado y el dimensionamiento de flota se recalcula
  en el navegador cuando el usuario cambia un supuesto; el recomendador de M3 aplica en el navegador la torre de usuario sobre
  las preferencias elegidas.
- **M2** corre un modelo en formato ONNX con ONNX Runtime Web, en su variante WebAssembly. Los archivos `.wasm` se sirven desde
  la propia app (`app/public/ort/`), sin CDN, de modo que la app también funciona en local sin internet (`app/lib/onnx.ts`).
- **Ningún dato del usuario sale del navegador:** el código de la app solo pide sus propios archivos de modelo
  (`app/lib/datos.ts`). No se revisaron los registros de acceso que pueda guardar la plataforma de Vercel.

Para levantarla en local: `npm --prefix app run dev` (sección «App en local» del `README.md`).

#### Contratos de exportación

Cada módulo tiene un dueño distinto (M1: Camila, M2: José, M3: Juan José) y la app es de otra persona. El Spec fija en los
apartados 5.4, 5.6 y 5.8 qué archivos deja cada módulo en `app/public/model/` y con qué estructura ([[tab:app-contratos]]). El
esquema ejecutable es `app/lib/contratos.ts`: si un archivo no cumple, la app falla con «archivo: ruta.del.campo: problema» en
lugar de mostrar datos a medias.

::: tabla app-contratos
Título: Archivos que cada módulo exporta a la app
Fuente: núcleo §5.4, §5.6 y §5.8 del Spec (`docs/spec/SPEC.md`) y validadores de `app/lib/contratos.ts`.

| Módulo | Archivos en `app/public/model/` | Qué traen |
|---|---|---|
| M1 | `m1/pronosticos.json` | Fecha de origen, horizonte de 30 días, cuantiles y, por ruta, la historia y el pronóstico (punto y cuantiles) |
| M1 | `m1/operacion.json` | Parámetros de operación (cada uno con su fuente o marcado como supuesto), los controles que ve el usuario y casos de paridad |
| M2 | `m2/modelo.onnx` | La red, con dos salidas: `logits` y `mapas` (activaciones de la última capa convolucional) |
| M2 | `m2/meta.json` | Clases, agrupación en con alerta y sin alerta, umbral por defecto, tamaño de entrada, media y desviación, pesos de la cabeza para el mapa CAM y casos de paridad |
| M2 | `m2/ejemplos/`, `m2/casos/` | Imágenes de ejemplo de la página y entradas de los casos de paridad |
| M3 | `m3/destinos.json`, `m3/usuarios.json` | Destinos con su vector (*embedding*); usuarios con su historial y su top-K ya calculado |
| M3 | `m3/perfil_nuevo.json` | Lista de preferencias, codificación y capas de la torre de usuario, K por defecto y K máximo |
| M3 | `m3/casos_paridad.json` | Selecciones de ejemplo con el vector de usuario y el top-K esperados |
:::

**Paridad.** Los modelos se entrenan en Python y la app reimplementa su inferencia en TypeScript (el dimensionamiento de M1, el
preprocesado y el mapa CAM de M2, la torre de usuario de M3). Cada archivo trae `casos_paridad` con entradas y salidas calculadas
en Python, y las pruebas de la app comprueban que el código TypeScript los reproduce; en M2, además, que el ONNX ejecutado en ONNX
Runtime Web reproduce a PyTorch (`app/tests/paridad_onnx.test.ts`). Las pruebas (`npm --prefix app test`) y la compilación
(`npm --prefix app run build`) corren en el trabajo `pruebas` de la integración continua, obligatorio para fusionar a `main`
(`.github/workflows/ci.yml`). Las pruebas de lo servido (`app/tests/servido.test.ts`) valen tanto para el juguete como para los
modelos reales.

#### Página «Demanda y operación»

Controles y resultados (`app/app/demanda/page.tsx`):

- **Ruta:** un selector con las rutas del archivo de pronósticos, mostradas como «origen → destino».
- **Pronóstico a 30 días con banda:** gráfico con la historia reciente, el pronóstico puntual y una banda hasta el cuantil
  elegido.
- **Flota y conductores:** tarjetas con la demanda total en 30 días al cuantil elegido, el pronóstico puntual, los despachos en
  30 días y los máximos diarios de vehículos y de conductores, más una tabla día a día.
- **Parámetros operativos:** los controles que declara `operacion.json`; el contrato exige como mínimo la **ocupación objetivo**
  y el **cuantil usado**, que son los dos parámetros que pide el enunciado. Cada control muestra de dónde sale su valor (una
  fuente citada o la etiqueta de supuesto), y hay un detalle desplegable con el cálculo del día de mayor demanda y otro con todos
  los parámetros.

Con los archivos reales, la página usa la función de dimensionamiento de M1 (`funcion: "dimensionar"`), que necesita los dos
sentidos del corredor: toma la demanda del regreso del pronóstico de la ruta contraria, el mismo día y al mismo cuantil. Muestra
debajo del gráfico el aviso del pronóstico.

::: figura app-demanda
Título: Página «Demanda y operación» con el pronóstico real de la ruta Bogotá → Sogamoso al cuantil 90 %
Fuente: Captura de pantalla propia de la aplicación (compilación estática de `app/` en `main`, servida en local el 2026-12-01).
![Controles de ruta y supuestos a la izquierda; tarjetas de demanda, despachos, vehículos y conductores; gráfico de la historia, el pronóstico puntual y la banda hasta el cuantil 90 %, y el aviso del pronóstico](figures/app/app_demanda.png)
:::

#### Página «Conducción distractiva»

Controles y resultados (`app/app/conduccion/page.tsx`):

- **Imagen:** se elige una de las imágenes de ejemplo o se sube una propia. Al abrir la página se clasifica el primer ejemplo.
- **Probabilidades y clase:** la clase con mayor probabilidad y la barra de probabilidad de cada una de las cinco clases,
  indicando a qué grupo (con alerta o sin alerta) pertenece cada una.
- **Alerta con umbral:** la alerta se dispara si la suma de las probabilidades de las clases del grupo «con alerta» es igual o
  mayor que el umbral elegido (`app/lib/clasificar.ts`). Un umbral más bajo da más alertas y más falsas alarmas; uno más alto da
  menos alertas y más distracciones sin detectar.
- **Mapa de interpretabilidad:** el mapa CAM de la clase asignada, la suma de los mapas de activación ponderados con los pesos
  de la capa lineal de la clase (sin sesgo). El Spec decide que la cabeza de la red sea *global average pooling* más una capa
  lineal, de modo que CAM coincida con Grad-CAM salvo escala (núcleo §3 y §5.6): con esa cabeza,
  $\partial y_c / \partial A_k(i,j) = w_{c,k}/(HW)$, así que Grad-CAM$_c$ = ReLU(CAM$_c$)$/(HW)$. Una prueba automática lo
  comprueba con el gradiente calculado por PyTorch para todas las clases de los casos de paridad.

La página pinta el mapa sobre la imagen que ve la red: se aplica ReLU, se divide por el máximo de esa imagen (la escala es
relativa a cada imagen, solo para pintar), se amplía con interpolación bilineal y se colorea con viridis, con opacidad
ajustable y un selector para ver el mapa de otra clase.

Con el modelo real, el umbral por defecto es 0,20 y «Conducción segura» y «Giro» no disparan alerta; los dos vienen de
`meta.json`, que exporta M2.

::: figura app-conduccion
Título: Página «Conducción distractiva» con el modelo real sobre una imagen de ejemplo de prueba
Fuente: Captura de pantalla propia de la aplicación (compilación estática de `app/` en `main`, servida en local el 2026-12-01). Imagen de ejemplo del conjunto de M2 [@afridi2024].
![Miniaturas de ejemplo, la imagen analizada junto a su mapa CAM en viridis, la clase asignada «Otras actividades» con la decisión «Con alerta» y la barra de probabilidad de cada clase](figures/app/app_conduccion.png)
:::

#### Página «Recomendación de destinos»

Controles y resultados (`app/app/recomendacion/page.tsx`):

- **Usuario existente:** se busca por número entre los 999 usuarios (`app/public/model/m3/usuarios.json`) y se muestran su
  **historial** (destinos y calificación) y sus K destinos recomendados. Si el usuario no tiene historial, la página lo dice.
- **Perfil nuevo:** una lista de preferencias con opciones para marcar (las define `perfil_nuevo.json`). La selección se
  codifica en un vector (una posición por opción), pasa por la torre de usuario y se puntúa contra los vectores de los destinos
  (producto punto más sesgo) (`app/lib/recomendar.ts`).
- **Top-K:** un control numérico de K, que empieza en 5 y llega hasta 10 (`k_defecto` y `k_max` de `perfil_nuevo.json`). Cada
  recomendación muestra su puesto y su puntaje.
- **Sobre los datos:** una nota recuerda que los datos son generados por su fuente, no registros reales de viajeros, y que en
  ellos solo existen 3 combinaciones de preferencias; cualquier otra es una extrapolación de la red (`aviso` de
  `perfil_nuevo.json`).
- **Destinos con nombre repetido:** como en la fuente los destinos son pocos lugares repetidos muchas veces (núcleo §5.7 del
  Spec), cuando un nombre se repite la app lo muestra como «Nombre (#id)».

La red de esta página es la de la semilla 0. La paridad con Python se comprueba con los 14 casos de `casos_paridad.json`, que
deben coincidir en 9 decimales (`app/tests/servido.test.ts`). La [[fig:app-recomendacion]] muestra el caso de un usuario existente:
su top-5 son cinco destinos distintos que se llaman igual, Taj Mahal, con su número de destino.

::: figura app-recomendacion
Título: Página «Recomendación de destinos» con el top-5 de un usuario existente
Fuente: Captura de pantalla propia de la aplicación (compilación estática de `app/` en `main`, servida en local el 2026-12-01).
![Selector de usuario y control de K a la izquierda; a la derecha, el historial del Usuario 1 y sus cinco destinos recomendados con su puntaje, y la nota sobre los datos](figures/app/app_recomendacion.png)
:::

#### Limitaciones técnicas

- **M2 corre en la CPU del navegador.** El modelo se ejecuta con el proveedor WebAssembly y un solo hilo, que se eligió para no
  exigir cabeceras de aislamiento de origen cruzado (`app/lib/onnx.ts`). El tiempo de respuesta depende del equipo de quien la
  use. El modelo real pesa unos 45 MB (float32), así que la primera carga de la página tarda: hay que descargar el modelo (43,7 MB) y el motor WebAssembly (14,2 MB). Medido el 1 de
  diciembre de 2026 en un portátil con Intel Core i5-11400H y 8 GB de RAM, con la app servida en local (sin la descarga por internet):
  el primer resultado aparece unos 0,6 s después de abrir la página, y cada imagen nueva tarda entre 0,15 y 0,19 s (10 mediciones
  sobre los 5 ejemplos).
- **El top-K de los usuarios existentes viene precalculado.** La app lee `top_k` de `usuarios.json`; solo el perfil nuevo se
  recalcula en el navegador. Cambiar K en un usuario existente solo recorta una lista ya calculada.
- **El pronóstico de M1 no se recalcula en la app.** Se exporta una vez desde Python con una fecha de origen fija; la app solo
  cambia el dimensionamiento a partir de él.
- **La imagen de M2 se redimensiona.** El preprocesado (estirar a un tamaño fijo, interpolación bilineal, RGB, escala de 0 a 1,
  normalización con media y desviación) debe ser idéntico al del entrenamiento (núcleo §5.6).
- **Los supuestos operativos de M1 son del usuario.** Los parámetros sin fuente se muestran como supuestos.
