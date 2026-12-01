# Video de contribución individual: Daniel González Henao

> Enunciado (Anexo, Entregables 6): de 2 a 3 minutos, en primera persona, sobre los aportes específicos, con evidencia concreta
> (código, un commit, una figura o una sección del reporte) y una explicación breve de cómo funciona. Lo que se declare aquí
> puede preguntarse en la sustentación.

**Formato:** grabación de pantalla a 1920×1080 con tu voz y, si se puede, la cámara en una esquina (OBS). **Duración: unos
2:45** (unas 390 palabras a ritmo tranquilo).

**Antes de grabar, deja abiertas estas pestañas, en este orden:**
1. GitHub: `github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales` (página principal).
2. GitHub: el commit `aafdb4c` del mismo repositorio.
3. VS Code con el repositorio en `dev/daniel` o en `main` (con el PR #23 ya fusionado), y con estos archivos abiertos:
   `src/m1_demanda/datos.py`, `configs/m1/datos.yaml`, `app/lib/clasificar.ts`, `tests/test_juguetes_app.py`,
   `alucinaciones/registro.md` y `tests/test_blog.py`.
4. La app: `https://trabajo3-redes-neuronales.vercel.app/recomendacion`.
5. GitHub: la lista de pull requests cerrados (`/pulls?q=is:pr+is:merged`).
6. El blog publicado, en la sección «Uso de IA».

Sube el tamaño de letra de VS Code (Ctrl + +) a unos 18 px para que el código se lea en el video.

---

## Guion literal

Cada fila es un plano. A la izquierda, lo que haces en pantalla; a la derecha, lo que dices, palabra por palabra.

### 1 · Presentación (0:00–0:15)

| Pantalla | Dices |
|---|---|
| Pestaña 1: página principal del repositorio. Cámara visible. | «Hola, soy Daniel González. En este trabajo hice tres cosas: construí las series de demanda de M1 a partir de datos abiertos, hice la aplicación web y la infraestructura común, e integré el trabajo del equipo. Les muestro una evidencia de cada una.» |

### 2 · Las series de M1 y sus anomalías (0:15–0:55)

| Pantalla | Dices |
|---|---|
| Pestaña 2: el commit `aafdb4c`. Pasa el cursor por el título «DA-3/DA-4: series reales de M1…». | «Esto es el commit donde construí las series reales de M1. Los datos son de la Superintendencia de Transporte: unos 49 millones de registros de despachos. No los bajé completos: la descarga agrega en el servidor con consultas SoQL, mes a mes, solo para las seis rutas que escogimos. Quedan 6 570 días-ruta, de 2021 a 2023.» |
| VS Code: `src/m1_demanda/datos.py`, línea 194, función `residuo_robusto`. Señala la mediana móvil con el cursor. | «Para encontrar días anómalos, esta función compara cada día con la mediana móvil de 29 días de su propia ruta, en logaritmo.» |
| Baja a la línea 219, `marcar_anomalos`, y luego cambia a `configs/m1/datos.yaml`, línea 68, bloque `anomalos`. Señala `umbral_mad: 10.0`. | «El residuo se mide en unidades de MAD, que no se deja arrastrar por los mismos atípicos que buscamos, y el día se marca si cae más de 10 MAD. Como ven, el umbral está en la configuración, no en el código. Con esta y otras tres reglas salen 29 días anómalos, todos caídas bruscas; siete tienen además muy pocos pasajeros por despacho. Esos días nunca entran como variable de entrada a los modelos.» |

### 3 · La aplicación web y el mapa CAM (0:55–1:40)

| Pantalla | Dices |
|---|---|
| Pestaña 4: la página de recomendación. Escribe `1` en el buscador, elige «Usuario 1» y muestra su historial (Taj Mahal) y su top 5. | «La aplicación es un sitio estático en Next.js. No tiene servidor: los modelos corren en el navegador y nunca se reentrenan. Cada módulo exporta sus archivos con un contrato que la app valida al cargarlos. Aquí está el modelo real de recomendación de Juan José, y 14 casos de paridad comprueban que el navegador da el mismo top-K que Python, hasta nueve decimales.» |
| VS Code: `app/lib/clasificar.ts`, línea 53, función `calcularCam`. Recorre con el cursor el ciclo que suma los mapas. | «Para conducción programé el mapa de interpretabilidad. La red termina en un promedio global y una capa lineal, así que el mapa CAM es la suma de los mapas de activación ponderados por los pesos de la clase.» |
| VS Code: `tests/test_juguetes_app.py`, línea 297, `test_m2_cam_coincide_con_grad_cam`. | «Con esa cabeza, CAM coincide con Grad-CAM salvo una escala: la derivada de la clase respecto a cada activación es el peso dividido por el número de celdas del mapa. Esta prueba lo comprueba contra el gradiente que calcula PyTorch, para todas las clases.» |

### 4 · Un hallazgo de la cacería (1:40–2:10)

| Pantalla | Dices |
|---|---|
| VS Code: `alucinaciones/registro.md`, línea 17, «H-01». Señala la línea con `\n\x08ibliografia`. | «Mi hallazgo de la cacería es de código. Un agente portó el blog del trabajo anterior y guardó la marca de bibliografía con un carácter de control: la barra invertida con la be se convirtió en un retroceso. El agente reportó que el build pasaba, y era cierto, pero solo porque todavía no había ninguna cita.» |
| VS Code: `tests/test_blog.py`, línea 170, `test_la_marca_de_bibliografia_esta_bien_escrita` (la otra prueba está justo arriba). | «Lo confirmé con los bytes del commit original y agregué dos pruebas que fallan con esa versión. La lección: que algo compile no prueba que funcione si el caso que lo ejercita todavía no existe.» |

### 5 · Integración y uso de IA (2:10–2:35)

| Pantalla | Dices |
|---|---|
| Pestaña 5: la lista de PR fusionados. Desplázate despacio. | «También armé la base común: el comando `run.py`, las semillas, la integración continua y una prueba que verifica que ningún experimento use internet ni sobrescriba los resultados versionados. Revisé y fusioné los pull requests del equipo y resolví sus conflictos.» |
| Pestaña 6: el blog, sección «Uso de IA», en el párrafo «Lo que los revisores atraparon». | «En el reporte escribí el resumen, la sección de la aplicación, la de reproducibilidad y la de uso de IA. Ahí mostramos que, de 36 errores candidatos de las IA, 25 los detectaron agentes verificadores en Opus.» |

### 6 · Cierre (2:35–2:45)

| Pantalla | Dices |
|---|---|
| El blog, de vuelta arriba (o la cámara a pantalla completa). | «Lo que más aprendí es que, con IA, el trabajo se mueve a verificar: cada cifra de este reporte sale de un archivo de resultados, no de lo que una IA dijo. Gracias.» |

---

## De dónde sale cada cifra (por si te preguntan)

| Cifra | Fuente |
|---|---|
| ~49 millones de registros, 6 570 días-ruta | Blog 03, tabla de la ficha (49 202 812 registros; 6 rutas × 1 095 días) |
| Ventana 29, umbral 10 MAD, escala 1,4826 | `configs/m1/datos.yaml`, bloque `anomalos` |
| 29 días anómalos, todos caídas; 7 con pocos pasajeros por despacho (2 de ellos con despachos y 0 pasajeros); 0 picos | `results/data/m1/eda/serie_marcada.parquet` (columna `anomalo` y una por regla) |
| 14 casos de paridad, 9 decimales | `app/public/model/m3/` y blog 08 |
| 36 candidatos, 25 por verificadores en Opus | `blog/secciones/11-uso-ia.md`, «Lo que los revisores atraparon» |

Ojo: una versión anterior de este guion decía «38 días». Son 38 marcas, pero solo 29 días distintos, porque las reglas se
solapan. Di 29.

## Repasa antes de grabar
- El MAD escalado: 1,4826 · mediana de |e − mediana(e)|. El 1,4826 convierte el MAD en una desviación estándar bajo
  normalidad. La ventana es impar y centrada para que la mediana caiga en el día evaluado.
- La derivada ∂y_c/∂A_k(i,j) = w_{c,k}/(HW): y_c = Σ_k w_{c,k} · (1/HW) Σ_{i,j} A_k(i,j) + b_c. Por eso Grad-CAM pondera
  cada mapa por w_{c,k}/(HW) y, antes de la ReLU de Grad-CAM, queda igual a CAM dividido por HW.
- Por qué el build pasaba con el retroceso: el hook solo exige la marca cuando hay citas.
