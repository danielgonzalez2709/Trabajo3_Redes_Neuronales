# Video de contribución individual: Daniel González Henao

> Enunciado (Anexo, Entregables 6): de 2 a 3 minutos, en primera persona, sobre los aportes específicos, con evidencia concreta
> (código, un commit, una figura o una sección del reporte) y una explicación breve de cómo funciona. Lo que se declare aquí
> puede preguntarse en la sustentación.
> **Duración: unos 2:45.** Grabación de pantalla con voz y, si se puede, la cámara en una esquina. Cada bloque dice qué abrir.

## 0:00–0:15 · Presentación
**Pantalla:** el repositorio en GitHub (página principal).

> Soy Daniel González. En este trabajo hice tres cosas: construí las series de demanda de M1 a partir de los datos abiertos,
> hice la aplicación web y la infraestructura común, e integré el trabajo del equipo. Les muestro una evidencia de cada una.

## 0:15–0:55 · Las series de M1 y sus anomalías
**Pantalla:** `src/m1_demanda/datos.py`, funciones `residuo_robusto` y `marcar_anomalos`. Luego `configs/m1/datos.yaml`, bloque
`anomalos`. Commit `aafdb4c`.

> Los datos vienen de la Superintendencia de Transporte. Nunca bajé el conjunto completo: la descarga agrega en el servidor
> con consultas SoQL, mes a mes, solo para las seis rutas que escogimos. Así salen 6 570 días-ruta, entre 2021 y 2023.
>
> Para marcar días anómalos, esta función compara cada día con la mediana móvil de 29 días de su propia ruta, en logaritmo.
> El residuo se mide en unidades de MAD, que es robusta a los mismos atípicos que buscamos, y se marca si supera 10 MAD. Hay
> tres reglas más; entre las cuatro marcaron 38 días: 29 caídas, 7 días con muy pocos pasajeros por despacho y 2 días con
> despachos pero sin pasajeros. Los días marcados nunca entran como variable de entrada, y todo umbral está en la
> configuración, no en el código.

## 0:55–1:40 · La aplicación web y el mapa CAM
**Pantalla:** la app en https://trabajo3-redes-neuronales.vercel.app/, primero la página de recomendación (buscar un
usuario). Luego `app/lib/clasificar.ts`, función `calcularCam`, y `tests/test_juguetes_app.py`, prueba
`test_m2_cam_coincide_con_grad_cam`.

> La app es un sitio estático en Next.js. No tiene servidor: todos los modelos corren en el navegador y nunca reentrenan. Cada
> módulo exporta sus archivos con un contrato que la app valida al cargarlos. En recomendación ya está el modelo real de Juan
> José, y 14 casos de paridad comprueban que el navegador da el mismo top-K que Python, hasta 9 decimales.
>
> Para conducción programé el mapa de interpretabilidad. Como la red termina en un promedio global y una capa lineal, el
> mapa CAM es la suma de los mapas de activación ponderados por los pesos de la clase. Con esa cabeza, CAM coincide con
> Grad-CAM salvo una escala, porque el gradiente de la clase respecto a cada activación es el peso dividido por el número de
> celdas. Esta prueba lo comprueba con el gradiente que calcula PyTorch, para todas las clases.

## 1:40–2:10 · Un hallazgo de la cacería
**Pantalla:** `alucinaciones/registro.md`, hallazgo H-01, y `tests/test_blog.py`, prueba
`test_la_marca_de_bibliografia_esta_bien_escrita`.

> Mi hallazgo es de código. Un agente portó el blog del trabajo anterior y escribió la marca `\bibliografia` con un
> carácter de control: la `\b` quedó convertida en un retroceso. El agente reportó que el build pasaba, y era cierto, pero
> solo porque todavía no había citas. Lo confirmé con los bytes del commit `ba19487` y agregué dos pruebas que fallan con esa
> versión. La lección: que algo compile no prueba que funcione si el caso que lo ejercita aún no existe.

## 2:10–2:35 · Integración y uso de IA
**Pantalla:** la lista de pull requests fusionados en GitHub y luego la sección 11 del blog, «Uso de IA».

> También armé la base común: `run.py`, las semillas, la integración continua y una prueba que verifica que ningún comando
> use internet ni escriba en los resultados versionados. Revisé y fusioné los pull requests del equipo y resolví sus
> conflictos. En el reporte escribí el resumen, la sección de la app, la de reproducibilidad y la de uso de IA: de 36 errores
> candidatos de las IA, 25 los detectaron agentes verificadores en Opus.

## 2:35–2:45 · Cierre
**Pantalla:** el blog publicado.

> Lo que más aprendí es que con IA el trabajo se mueve a verificar: cada cifra de este reporte sale de un archivo de
> resultados, y no de lo que una IA dijo.

---

**Antes de grabar, verifica:**
- Que puedes explicar el MAD escalado (1,4826 · mediana de |e − mediana(e)|) y por qué la ventana es impar y centrada.
- Que puedes derivar ∂y_c/∂A_k(i,j) = w_{c,k}/(HW).
- Que la cifra 36/25 sigue igual en `blog/secciones/11-uso-ia.md`.
