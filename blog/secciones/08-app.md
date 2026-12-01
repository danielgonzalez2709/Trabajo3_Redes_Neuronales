## Aplicación web

<!-- DA-9 (Daniel). Borrador DA-9b de redactor-tecnico (Sonnet), revisado el 2026-11-30 y condensado (los detalles pasaron al Anexo A, recomendación del profesor: mensajes principales en el cuerpo, detalles en anexos). -->

La aplicación lleva los tres módulos a una herramienta que una persona de la empresa puede usar sin saber programar. Está
publicada en <https://trabajo3-redes-neuronales.vercel.app/> y su código vive en la carpeta `app/` del repositorio. La página de
inicio presenta los tres módulos y enlaza el reporte, el repositorio y los videos.

Tres decisiones la definen:

- **Es estática y todo corre en el navegador.** Es un sitio Next.js sin servidor propio ni base de datos. M1 y M3 se calculan
  desde archivos JSON y M2 ejecuta su red en formato ONNX con ONNX Runtime Web. Ninguna imagen ni perfil que ingrese el usuario
  sale de su equipo, y la app no incluye analítica.
- **Nunca reentrena.** Solo lee los modelos que exporta cada dueño de módulo a `app/public/model/`.
- **Cada módulo exporta con un contrato.** La app valida cada archivo al cargarlo y falla con un mensaje claro si no cumple.
  Cada archivo trae casos de paridad calculados en Python, y las pruebas de la app comprueban que el navegador los reproduce. Así,
  cada dueño reemplaza sus archivos por los reales sin tocar la app.

Cada página responde una pregunta de negocio:

- **Demanda y operación (M1):** «¿Cuántos pasajeros habrá y cuánta flota necesito?». Se elige una ruta, se ve el pronóstico a 30
  días con su banda y, al mover el cuantil o la ocupación, se recalculan los despachos, vehículos y conductores.
- **Conducción distractiva (M2):** «¿El conductor está distraído?». Se sube una foto de la cabina y se ven la clase, las
  probabilidades, la alerta según el umbral elegido y el mapa CAM de dónde miró la red.
- **Recomendación de destinos (M3):** «¿A dónde le sugiero viajar?». Se busca uno de los 999 usuarios o se arma un perfil nuevo
  y se ven sus K destinos recomendados. Sus 14 casos de paridad coinciden con Python hasta 9 decimales.

**Estado al 30 de noviembre de 2026.** La página de recomendación ya sirve el modelo real de M3. Las de demanda y conducción
todavía sirven archivos de juguete (`"juguete": true`) y lo avisan en pantalla; se reemplazan cuando M1 y M2 exportan sus modelos
finales.

<!-- pendiente: M1 real (AN-8 exporta el pronóstico; la dimensionar real ya está en la app, DA-6) y M2 real (JO-9 exporta el ONNX, DA-7). -->

**Lo que la app no garantiza.** Muestra lo que cada modelo predice, no que acierte: en M3 la red no se distingue del azar y pone
el 49,9 % de su top-5 en Taj Mahal (sección «M3 — Recomendación de destinos»). El resultado de flota es tan bueno como los
supuestos operativos que el usuario elija, y una foto de una cámara distinta a las del entrenamiento puede dar respuestas poco
confiables.

El [Anexo A](#anexo-a-aplicacion-web-contratos-paginas-y-limitaciones) detalla los contratos de cada módulo, los controles de cada página y las limitaciones técnicas.
