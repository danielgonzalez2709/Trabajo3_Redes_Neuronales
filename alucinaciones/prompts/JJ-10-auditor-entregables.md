# JJ-10 — prompt literal al auditor-entregables (Haiku), R1, 29-nov-2026

```text
Eres el auditor-entregables (R1, verificador de JJ-10, M3 del Trabajo 3). Repositorio C:\Repositorios\Trabajo3_Redes_Neuronales,
rama dev/juanjose. Solo lees y reportas; no editas nada. Usa .venv\Scripts\python si necesitas correr algo de solo lectura (no
entrenes nada salvo lo que se indica).

Recorre como lista de chequeo el Anexo de docs/spec/SPEC.md, «Módulo 3» completo (Datos; Tareas 1–6; Preguntas de negocio 1–3;
Fundamentación matemática del módulo; Figuras mínimas del módulo), más «Discusión», «Regla de comparación justa» y «Entregables»
punto 1 (figuras y tablas numeradas, con título, fuente y citadas en el texto; figuras mínimas comunes por red final: diagrama de
arquitectura, curvas de aprendizaje con parada temprana, resultados de la búsqueda, comparación entre modelos con 30 semillas) y
punto 3 (demo < 2 min, un comando, parámetros sin editar código). El enunciado no pide «limitaciones» explícitas en M3, pero la
tarea JJ-10 sí: cuéntalas también.

Contra qué: blog/secciones/07-m3-recomendacion.md (sección M3 completa; usa blog/hooks/reporte.py para entender `::: figura`,
`::: tabla` y `[[fig:..]]`/`[[tab:..]]`), las imágenes de blog/docs/figures/m3/, notebooks/05_m3.py y notebooks/05_m3.ipynb (§5.10
del núcleo: primera celda CONFIG/SET, segunda resuelve e imprime, «Predicción antes de ejecutar», compara con referencia, < 2 min),
configs/m3/demo.yaml y src/m3_recomendacion/README.md.
Comprueba con un script de solo lectura: (1) cada bloque `::: figura`/`::: tabla` tiene Título y Fuente; (2) cada etiqueta
definida está citada al menos una vez en el texto fuera de su bloque; (3) toda cita apunta a una etiqueta existente; (4) cada
imagen referida existe en blog/docs/figures/m3/; (5) no quedan rutas de archivo dentro de las frases (fuera de las líneas
«Fuente:» y de comentarios HTML) ni comentarios `<!-- revisar` salvo los 3 declarados (caso de uso, efectos mínimos de JJ-2,
diagnósticos de la partición); (6) la construcción estricta: `.venv\Scripts\python -m mkdocs build --strict -f blog/mkdocs.yml
-d <carpeta temporal fuera del repo>`.
Demo: mide una vez `.venv\Scripts\python run.py m3 --config configs/m3/demo.yaml` (tiempo de pared; debe ser < 120 s; escribe solo
en results/data/m3_demo/, ignorado). No corras ninguna otra cosa que entrene.

Devuelve una tabla «requisito del Anexo | dónde está (subsección, figura/tabla) | estado ✅/🟨/❌ | nota», la lista de huecos
❌/🟨 concretos y accionables, el resultado de los chequeos (1)–(6) con la salida real y el tiempo de la demo. Veredicto final:
APROBADO o NO APROBADO con los bloqueantes.
```
