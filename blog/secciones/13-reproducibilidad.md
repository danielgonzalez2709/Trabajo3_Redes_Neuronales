## Reproducibilidad

<!-- DA-9 (Daniel). Condensada el 2026-11-30: instalación, comandos, semillas, datos e integración continua en el Anexo C. -->

El enunciado exige un repositorio que se pueda clonar y ejecutar sin depender de internet ni de servicios externos. Así se cumple:

- **Un entorno fijo.** Python 3.12 con las versiones exactas de todas las dependencias en `requirements.txt`; la app usa Node 22.
- **Un solo punto de entrada.** Todo se corre con `run.py <subcomando> --config configs/…`. Cada parámetro se cambia en la
  configuración o con `--set clave=valor`, sin editar código, y cada comando imprime la configuración resuelta y su tiempo.
- **Demos de menos de 2 minutos en CPU** para la sustentación: la de M1 tarda unos 15 s y la de M3 unos 23 s. Escriben en
  carpetas `*_demo/` y no pisan los resultados versionados.
- **Semillas explícitas.** La semilla de cada corrida es `base_seed + run_id`; cada red final se entrena con 30 semillas y cada
  resultado documenta la suya.
- **Los datos van en el repositorio.** Las series de M1, las imágenes de M2, los datos de M3 y los modelos entrenados están
  versionados; solo los crudos se reconstruyen, con scripts que registran URL, fecha y SHA-256. Esos scripts de descarga son el
  único código que usa internet, y una prueba automática (`tests/test_no_network.py`) comprueba que los demás comandos no usan la
  red ni escriben en lo versionado.
- **Integración continua.** Cada pull request corre las pruebas de Python y de la app, y nada llega a `main` si fallan. El
  reporte se construye en modo estricto: falla si una figura o tabla no tiene título o fuente, no se cita, o si una cita no está
  en la bibliografía.

El [Anexo C](#anexo-c-reproducibilidad-instalacion-comandos-y-datos) trae la instalación paso a paso (incluidos los cuidados en Windows), la tabla de comandos de cada módulo, las semillas
de cada configuración y qué datos van en el repositorio.

**Lo que falta por verificar** al 30 de noviembre de 2026:

- Probar el clon limpio en una máquina distinta a la de desarrollo (JJ-11).
- Crear la demo de M2 en CPU (`configs/m2/demo.yaml`).
- Agregar el enlace al video promocional (DA-10).
