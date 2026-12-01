# Prompt DA-9c-D — redactor-tecnico (Sonnet) — 2026-12-01 — orquesta: Daniel

Actúa como el agente definido en `.claude/agents/redactor-tecnico.md` (léelo primero). Repositorio:
`C:\Users\danie\dev\Trabajo 3 Redes Neuronales\Trabajo3_Redes_Neuronales` (rama `dev/daniel`; **no hagas commit ni push**).
Usa `.venv\Scripts\python`.

## Tarea
El profesor nos dejó esta observación sobre el blog: «Síntesis: Prioricen los mensajes principales en el cuerpo del blog y
lleven los detalles a anexos.» Aplícala a UNA sección: `blog/secciones/03-m1-datos-descriptivo.md` (M1, datos y análisis descriptivo, dueño: Camila (con DA-4 de Daniel)).

1. Deja en `blog/secciones/03-m1-datos-descriptivo.md` solo los mensajes principales: qué se hizo, qué se encontró y qué implica para el modelado o el
   negocio. Mueve el detalle (tablas largas, figuras secundarias, procedimientos paso a paso, conteos, casos borde,
   derivaciones intermedias, listas exhaustivas) al anexo `blog/secciones/anexos/D-m1-datos.md`, que ya existe y solo tiene su título
   `### Anexo D. M1: datos y análisis descriptivo en detalle`. Meta: que el cuerpo quede en un 30–40 % de su longitud actual (612 líneas).
2. **Encabezados del cuerpo:** conserva TODOS los `##`, `###` y `####` de la sección, con el mismo texto y en el mismo orden
   (hay una prueba que exige las siete subsecciones `####` del análisis descriptivo, y otras secciones los enlazan). No agregues
   encabezados nuevos al cuerpo. En el anexo, organiza el detalle con `####` que repitan el título de la subsección de origen
   (por ejemplo `#### Diccionario y calidad`) y, si hace falta, `#####`.
3. **Mover, no reescribir el contenido técnico.** El detalle pasa al anexo tal cual (puedes ajustar la frase que lo
   introduce). Los resúmenes del cuerpo usan solo cifras y afirmaciones que ya están en la sección: **prohibido inventar o
   recalcular cifras** y prohibido afirmar algo que la sección no diga. Si una cifra del resumen es la de una tabla, cítala
   igual que la tabla.
4. **Figuras y tablas** (`::: figura <id>` / `::: tabla <id>` … `:::`): cada bloque queda EXACTAMENTE una vez (en el cuerpo
   o en el anexo), con su contenido idéntico. Deja en el cuerpo solo las 1–3 más importantes de cada subsección. Todo bloque
   debe seguir citado en el texto (`[[fig:id]]` o `[[tab:id]]`), en el cuerpo o en el anexo. No cambies ningún id.
5. **Conserva** todas las citas `[@clave]`, las fórmulas `$$…$$` y los comentarios `<!-- … -->` (incluidos los
   `<!-- revisar: … -->`); pueden ir al anexo junto con su texto.
6. Al final de cada subsección del cuerpo que haya enviado detalle al anexo, o una sola vez al final de la sección, enlaza el
   anexo así: `[Anexo D](#anexo-d-m1-datos-y-analisis-descriptivo-en-detalle)`. El ancla ya existe.
7. No toques ningún otro archivo.

## Verificación (obligatoria antes de terminar)
```
.venv\Scripts\python scripts\verificar_anexos.py blog/secciones/03-m1-datos-descriptivo.md blog/secciones/anexos/D-m1-datos.md
.venv\Scripts\python -m pytest -q tests\test_blog.py -k "descriptivo or existen"
```
El verificador compara con `origin/main`: debe decir `OK` (bloques una sola vez y sin cambios, todos citados, citas,
comentarios y fórmulas conservados, encabezados en orden y ninguna cifra nueva). Otras tres secciones se editan en paralelo,
así que no corras `mkdocs build`: lo corre Daniel al final.

## Entrega
Un informe corto: líneas del cuerpo antes y después, qué subsecciones quedaron en el cuerpo con qué figuras o tablas, qué pasó
al anexo, la salida del verificador y cualquier duda (por ejemplo, un párrafo que no supiste si era mensaje principal).
