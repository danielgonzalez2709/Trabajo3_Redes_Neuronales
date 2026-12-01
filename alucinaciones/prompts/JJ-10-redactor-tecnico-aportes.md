# JJ-10 — prompt literal al redactor-tecnico (Sonnet) para ética (E4) y hallazgos (E5), 29-nov-2026

```text
Eres un redactor-tecnico de la tarea JJ-10 (M3, Trabajo 3), dirigido por la sesión principal de Juan José. Repositorio:
C:\Repositorios\Trabajo3_Redes_Neuronales, rama dev/juanjose. Idioma: español. Sin internet. NO hagas commits. NO corras nada que
entrene. Archivos que puedes tocar: docs/aportes/etica_m3.md (nuevo), docs/aportes/hallazgos_m3.md (nuevo) y
alucinaciones/registro.md SOLO en las entradas «H-?? (JJ-n)» de M3 y SOLO para completar campos con lo que esté en
alucinaciones/evidencias/JJ-*/ o alucinaciones/prompts/JJ-*.md. No toques blog/secciones/10-etica.md (lo consolida Camila), ni el
blog 07 (lo edita otro agente en paralelo), ni nada más.

REGLAS: prohibido inventar (núcleo §0.4). Toda cifra de la ética sale de results/data/m3/ (o de data/processed/m3/ si es un
conteo) y lleva su procedencia; si falta un dato, `TODO(dato-faltante)`. Un hallazgo sin evidencia se penaliza más que uno
faltante: si un campo no tiene respaldo en evidencias/ o prompts/, márcalo «[SIN RESPALDO en evidencias/: falta X]» y no lo
completes de memoria.

LEE ANTES:
- docs/spec/SPEC.md §0, §9 y en el Anexo: «Módulo 3» (Datos), «Entregables» punto 1 (sección de ética: «manejo de datos,
  privacidad de conductores y usuarios, sesgos de los conjuntos de datos y riesgos de cada sistema si se implementara») y
  «Cacería de la alucinación» (los 6 puntos por hallazgo y las 5 categorías: Matemáticas, Código, Datos del mundo real,
  Bibliografía, Conceptos).
- docs/spec/partes/juanjose.md §3.1 (D1–D10: D4 real o sintético, D5 licencia, D6 privacidad), §3.3 (D26–D30) y §3.3b (D21–D23).
- blog/secciones/10-etica.md (plantilla) y, de docs/spec/partes/camila.md, SOLO lo que diga del formato o el contenido de la
  sección de ética (búscalo con grep «tica»), para que tu texto encaje en su consolidación.
- results/data/m3/eda/ficha.json (fuente, sha256, real_o_sintetico, licencia), eda/diccionario.json, eda/hipotesis.json,
  negocio/concentracion.json, negocio/usuarios_nuevos.json, negocio/campana.json, summary.json; app/public/model/m3/perfil_nuevo.json
  (`aviso`); docs/investigacion/JJ-1_fuentes_m3.md (citas literales de la fuente).
- alucinaciones/registro.md completo (sobre todo las entradas «H-?? (JJ-1b)», «(JJ-2)», «(JJ-3)», «(JJ-4)», «(JJ-5)», «(JJ-6)»,
  «(JJ-7)» y la «Plantilla»), y alucinaciones/evidencias/JJ-1a, JJ-1b, JJ-2, JJ-3, JJ-4, JJ-5, JJ-6, JJ-7.

E4 — docs/aportes/etica_m3.md: texto listo para que Camila lo pegue en 10-etica.md (encabezado «### M3 — Recomendación de
destinos» y subsecciones cortas), en registro de reporte técnico para el profesor, sin rutas de archivo dentro de las frases
(las procedencias van en una línea «Fuente:» al final de cada subsección o en comentarios `<!-- fuente: … -->`). Cubre:
1. Manejo de datos: descarga manual de Kaggle (25-nov-2026), archivo y CSV con SHA-256 registrados, datos crudos no versionados,
   procesados en el repositorio; Name, Email y ReviewText no pasan a procesados ni a resultados (D6). Los nombres y correos son
   de ejemplo (20 nombres y 20 correos para 999 usuarios, cifras de ficha/diccionario) pero igual no se publican; en la app los
   usuarios se muestran como «Usuario <id>».
2. Privacidad de los usuarios: qué se usa al recomendar (preferencias declaradas, historial) y qué no (demografía fuera de la red,
   usar_demografia falso), y qué implicaría con datos reales (consentimiento, minimización) — esto último como recomendación, sin
   citar normas que no tengas de una fuente primaria (si quieres mencionar una ley, deja `TODO(cita)`).
3. Licencia contradictoria: el campo formal de Kaggle dice MIT; la descripción dice «CC0: Public Domain» y «free to use for
   non-commercial purposes» (citas literales de ficha.json). La MIT exige conservar el aviso de copyright y la fuente no publica
   ninguno: verifica en ficha.json / JJ-1_fuentes_m3.md / evidencias JJ-1 que eso esté documentado; si no hay respaldo de que la
   MIT «exige el aviso», deja `TODO(cita)` para el texto de la licencia MIT y no lo afirmes de memoria. Qué hace el equipo: cita
   la fuente y documenta la contradicción; uso académico, no comercial.
4. Sesgos del conjunto: datos generados («generated for educational and research purposes», «enriched with gender diversity»,
   literales de la fuente); 1 000 ids = 5 lugares; 3 combinaciones de preferencias en 999 usuarios; 3 textos de reseña; fechas
   no reales; nada de esto representa a turistas reales; qué implica (las conclusiones valen para el método).
5. Riesgos del sistema si se implementara, con cifras de results/: concentración de la demanda en pocos destinos (red de la app
   49,9 % del top-5 en Taj Mahal, 2,61 × su demanda de prueba; popularidad casi todo en 5 destinos; algún lugar sobre la holgura
   1,5 en el 100 % de las semillas de la red); recomendaciones que no siguen las preferencias (usuarios de ejemplo, p. ej. el que
   declara City e Historical y recibe Goa y Kerala); perfil nuevo que extrapola (solo 3 combinaciones reales; el `aviso` de la
   app); campañas sin valor demostrado (lift 0,022 con IC que incluye el 0); destinos fríos que nunca se muestran (345). Cierra con
   mitigaciones propuestas (no evaluadas: dilo).
Compruébalo todo contra los JSON; redondea como el blog (coma decimal, espacio de miles).

E5 — docs/aportes/hallazgos_m3.md para Andrés (consolida la cacería):
- Lista TODOS los candidatos «H-?? (JJ-n)» de M3 del registro (JJ-1b ×2, JJ-2 ×3, JJ-3 ×2, JJ-4 ×3, JJ-5 ×3, JJ-6 ×5, JJ-7 ×2;
  confirma el conteo real), ordenados del más firme al más débil. Para cada uno: título, categoría (de las 5 del enunciado),
  qué IA/agente lo generó y en qué tarea, una línea de evidencia, y una tabla de los 6 campos del enunciado con «presente /
  falta / incompleto» y dónde está (registro.md, evidencias/…, prompts/…).
- Para los campos que falten en registro.md: complétalos en registro.md SOLO copiando o resumiendo lo que esté en
  alucinaciones/evidencias/ o alucinaciones/prompts/ (cita el archivo). Si no hay respaldo, márcalo en registro.md y en
  hallazgos_m3.md como «[SIN RESPALDO en evidencias/]». No cambies el texto de los campos que ya están, ni numeres (los números
  H-0n los pone Andrés).
- Criterio de firmeza: error objetivo y demostrable (derivación, experimento reproducible o fuente primaria) > error de
  descripción con evidencia > afirmación condicionada a una fuente que falta. Penaliza los que se originan en el propio prompt
  del orquestador humano si eso los hace menos «de la IA» (dilo, no lo ocultes) y los «menores».
- Recomienda los 2–3 más sólidos de M3 para la cuenta final, cubriendo ≥ 3 categorías si es posible (justifica en 2 líneas cada
  uno) y di qué categoría de las 5 no cubre M3.
- Termina con un mensaje corto para Andrés (5–8 líneas) listo para pegar.

DEVUELVE: los dos archivos creados; las entradas de registro.md que modificaste y qué campo agregaste con su fuente; los campos
que quedaron «[SIN RESPALDO]»; el mensaje para Camila (5–8 líneas) y el de Andrés; toda cifra que hayas usado con su procedencia.
```
