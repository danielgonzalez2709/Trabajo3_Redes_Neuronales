# JJ-6 — prompt literal del orquestador (Opus 5.5) al redactor-tecnico (Sonnet), 2026-11-29

Eres el redactor-tecnico de la tarea JJ-6 (M3, recomendación de destinos). Te dirige Juan José a través de la sesión principal.
Rama `dev/juanjose`. Español. NO hagas commits ni push. Usa `.venv\Scripts\python` (en Bash: `.venv/Scripts/python`, con
`export PYTHONIOENCODING=utf-8`). Sin internet. No corras experimentos ni `pytest` (otra sesión corre procesos con torch y la
máquina tiene poca memoria); sí puedes leer los JSON con Python y hacer la construcción estricta del blog.

## Qué escribir
En `blog/secciones/07-m3-recomendacion.md` (el ÚNICO archivo que tocas), DESPUÉS de la subsección «### Red neuronal de dos
torres» (al final del archivo), una subsección nueva **«### Evaluación y preguntas de negocio»** con, en este orden:
1. **Métricas en función de K**: figura `metricas_k_m3.png` (Precision, Recall y NDCG@K de los 4 modelos con el esperado del
   azar) y su lectura en dos o tres frases con cifras.
2. **Concentración y cobertura**: figura `concentracion_m3.png` y una tabla (cobertura, Gini, HHI y cuota del 1 %, 5 % y 10 % de
   destinos más populares por modelo, K = 5; y K = 1 si ayuda), con la nota de la pertenencia fraccional en los cortes empatados.
3. **Acierto por lugar** (K ∈ {1, 3}, siempre frente a su línea base del azar) y por qué la red queda POR DEBAJO del azar con
   K = 3 (0,231 frente a 0,488): su top-3 cubre en promedio 1,16 lugares distintos (aleatorio 2,44), y el acierto por lugar con
   K = 3 según el número de lugares distintos (1, 2, 3) lo muestra.
4. **Cinco usuarios de ejemplo**: tabla (usuario, rol, preferencias, interacciones, historial resumido, destino de prueba,
   top-5 de la red, top-5 de la mejor referencia, acierto) y, para cada uno, una o dos frases de por qué las recomendaciones
   tienen o no sentido, solo con hechos medidos (coincidencia de tipos con sus preferencias frente al 0,4 del catálogo, lugares
   distintos, lo que ya se sabe de los datos: reparto casi uniforme al azar, D4). Di el criterio de selección.
5. **Proyección 2D de los embeddings de destinos**: figura `embeddings_2d_m3.png` y la interpretación de sus grupos. Si salen 5
   grupos por lugar, di por qué: el tipo es la única variable de contenido de la torre de destino y es función del lugar; dos
   destinos «Taj Mahal» se distinguen solo por su embedding de id y su sesgo; los destinos sin train reciben el mismo v_i por lugar
   (un único punto por lugar en 32 dimensiones; t-SNE los puede dispersar: el «anillo» de Jaipur City es un artefacto de t-SNE, no
   estructura). Parámetros de t-SNE de `embeddings_2d.json` (son las mismas coordenadas de la app).
6. **Las tres preguntas de negocio**, cada una en su párrafo o subsección (#### Usuarios nuevos / #### Concentración de la
   demanda / #### Campaña), con la **respuesta directa en la primera frase**, luego cifras, supuestos y limitaciones:
   - Usuarios nuevos (D26): las 4 estrategias, 30 repeticiones × 100 usuarios, figura `usuarios_nuevos_m3.png`; frente al
     esperado del azar (0,0100 en acierto@10) y al error muestral binomial de una repetición (0,0099); interacciones quitadas;
     fracción con objetivo frío; listas distintas (la red sin id da 3 listas, una por combinación); la MF no aplica. Qué se
     recomendaría y por qué (si todas están al nivel del azar, dilo; la elección entonces se justifica por otros criterios
     —simplicidad, cobertura, concentración— y dilo como tal, sin inventar ventajas).
   - Concentración (D27): sí/no y cuánto; reparto por lugar frente a la demanda observada (prueba; train como sensibilidad),
     sobrecarga relativa, holguras como SUPUESTO paramétrico (sin capacidades físicas). OJO: las medias entre semillas esconden la
     concentración de un modelo concreto. Para «si la empresa siguiera esas recomendaciones» usa también el modelo de la app
     (semilla 0: `campana.json`, `eleccion_del_lugar.lugares.*.cuota_top5_red`: taj_mahal 0,499 del top-5, jaipur_city 0,0) y el
     rango entre semillas (mínimo y máximo de la cuota por lugar en `concentracion.json`).
   - Campaña (D28): lugar elegido y criterio (no usa resultados de validación ni de prueba), grupo objetivo (200 de 999, su
     composición), tasa en validación con Wilson, conversiones esperadas con intervalo frente al grupo al azar, lift con su IC
     (incluye el 0: dilo), por qué no σ(puntaje) (negativos muestreados: no calibrada), la lista de supuestos, y la comprobación
     en prueba rotulada como comprobación, no como estimación. Figura `campana_m3.png`.
7. **Veredicto de H-M3-7, H-M3-8 y H-M3-9**: una tabla corta (hipótesis, veredicto con la regla de JJ-2, criterio propio,
   cifra clave) con las advertencias de `resultado`: H-M3-8 se confirma por construcción; H-M3-9 con popularidad descansa en 2
   usuarios con acierto; la marca `en_el_limite` no discrimina porque su tolerancia (0,005) supera el efecto mínimo (0,003).
   Remite a la subsección «Veredicto de las hipótesis» del análisis descriptivo si allí aparecen como pendientes (no la reescribas;
   si dice «se cierra en JJ-10», deja un comentario `<!-- revisar: … -->` para Juan José).

NO escribas la discusión de fondo («¿qué aportó la red?») ni los aprendizajes: son de JJ-10. Cierra con una frase que remita a
JJ-10. Sin rutas de archivos en las frases del texto (las rutas van solo en la línea «Fuente:» de tablas y figuras). Datos generados
(D4): ninguna conclusión sobre turistas reales.

## Fuentes (toda cifra sale de aquí; prohibido inventar)
`results/data/m3/negocio/{usuarios_nuevos,concentracion,campana,usuarios_ejemplo,hipotesis_modelado}.json`,
`results/data/m3/{summary.json,metricas_por_k.json,metricas_por_grupo.json,embeddings_2d.json}`, `results/data/m3/eda/hipotesis.json`.
Lee la `nota` y los `supuestos` de cada JSON. Si una cifra que quieres no está en un JSON y la calculas tú, márcala con un
comentario `<!-- revisar: cálculo del redactor: … -->`. Redondeo con coma decimal, como el resto de la sección.

## Formato
Sigue EXACTAMENTE las convenciones de la sección existente (léela entera antes): bloques `::: tabla <id>` con «Título:» y
«Fuente:», figuras con la sintaxis que ya usa el archivo (busca cómo se incluyen `red_curvas.png` o `cajas_m3.png`), referencias
`[[tab:…]]` / `[[fig:…]]`, toda figura y tabla citada en el texto, ecuaciones en LaTeX como el resto. Ids nuevos con prefijo
`m3-`. Un comentario HTML al inicio de la subsección como el de JJ-5 (quién la escribió y de dónde salen las cifras).

## Contexto
`docs/spec/SPEC.md` Anexo «Módulo 3» (Tarea 6, Preguntas de negocio, Figuras mínimas) y «Entregables → 1» (figuras y tablas
numeradas y citadas); `docs/spec/partes/juanjose.md` §3.3 (D12, D26–D30). La sección existente del blog para el estilo y lo que
ya se dijo (no lo repitas).

## Comprobación y entrega
Construcción estricta: `.venv\Scripts\python -m mkdocs build --strict -f blog/mkdocs.yml` (pégame la salida real, las últimas
líneas). Entrega: las subsecciones escritas (títulos), los ids de tablas y figuras nuevos, la lista de comentarios `revisar` y
cualquier cifra que no hayas encontrado (`TODO(dato-faltante)`).
