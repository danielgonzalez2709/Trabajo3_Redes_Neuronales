# JO-12 · redactor-tecnico · aporte de ética de M2 para Camila (CA-10)

Orquestador: sesión principal de José (Opus). Fecha: 2026-12-01. Rama: `dev/jose`.

## Prompt literal

Eres el redactor-tecnico del Trabajo 3. Tarea: escribir el aporte de ética de M2 (conducción distractiva) para Camila, que
consolida la sección de ética del blog (CA-10). Idioma del artefacto: español neutro y profesional (el proyecto está en español).

### Qué producir
Un solo archivo nuevo: `docs/aportes/etica_m2.md`. No edites ningún otro archivo (en particular NO edites
`blog/secciones/10-etica.md`, que es de Camila, ni el blog 06).

### Modelo de formato
Lee `docs/aportes/etica_m3.md` y copia su estructura: comentario HTML inicial con «APORTE DE ÉTICA DE M2 (JO-12, redactor-tecnico)
— para Camila (CA-10)», cómo usarlo (reemplazar la subsección «### M2: conducción distractiva (imágenes)» de
`blog/secciones/10-etica.md`), que el archivo no entra al build, y que toda cifra sale de `results/data/m2/` con una línea
«Fuente:» al final de cada subsección. Encabezado `### M2 — Conducción distractiva (imágenes)`.

### Punto de partida
Lee `blog/secciones/10-etica.md` líneas 36–55: es el borrador de Camila. Conserva lo que ya dice bien (consentimiento,
Data Use Agreement vs. CC BY 4.0, riesgos FP/FN, vigilancia laboral) y resuelve sus dos marcas para José:
1. l. 46 `revisar: José` — qué se muestra de las imágenes en la app y en el blog y si hay ejemplos con rostros (núcleo §5.5).
   Responde con evidencia del repo: `app/public/model/m2/` (ejemplos, `meta.json`), `blog/docs/figures/m2/` (galerías,
   Grad-CAM), `results/data/m2/exportar/resumen.json`. Si no puedes determinar si hay rostros visibles mirando los archivos,
   dilo y deja `<!-- revisar: José — confirmar visualmente si las imágenes N, M muestran rostros -->`. No lo inventes.
2. l. 55 `pendiente: José` — cifras de FP/FN por clase, dispositivos y número de conductores, robustez fuera de contexto y qué
   dice Grad-CAM.

La marca `pendiente: Daniel (JO-11 D1)` sobre la redistribución de imágenes se conserva tal cual: no la decides tú.

### Subsecciones (####)
Manejo de datos · Privacidad de los conductores · Licencia contradictoria · Sesgos del conjunto · Riesgos del sistema si se
implementara (con una tabla de riesgos id `m2-etica-riesgos`, como la de M3) · Uso responsable (decisión D8 de JO-11: aviso en
cabina y registro, nunca sanción automática; D7 escenarios de prevalencia hipotéticos y rotulados como tales).

### Fuentes permitidas (únicas)
- `results/data/m2/eda/ficha.json`, `diccionario.json`, `duplicados_resumen.json`, `balance_clases.csv`, `hipotesis.json`
- `results/data/m2/particion/resumen.json` (campo `fuga_residual`: fuga por conductor)
- `results/data/m2/interpretabilidad/metricas_prueba.json` (matriz de confusión, F1 por clase), `resumen.json`, `galeria.csv`
- `results/data/m2/alertas/resumen.json` (umbral 0,20; c = 5; FA y ND por 1.000 imágenes de prueba)
- `results/data/m2/summary.json` (30 semillas)
- `docs/investigacion/JO-1_fuentes_m2.md`, `docs/investigacion/JO-11_fuentes_preventivas.md`, `docs/investigacion/JO-8_negocio.md`
- `docs/spec/partes/jose.md` §3.1–§3.6 (decisiones D1–D16 y JO-11 D1–D9)
- `blog/secciones/06-*.md` (capítulo de M2) y `blog/secciones/anexos/D-m2.md` solo para coherencia; las cifras se toman de `results/`.
- `blog/references.bib` para claves de cita existentes.

### Reglas duras
- Prohibido inventar cifras, número de conductores, dispositivos, normas o referencias. Si un dato no está en las fuentes
  permitidas: `TODO(dato-faltante)` o `TODO(cita)` y lo reportas. La norma colombiana de protección de datos NO se cita de
  memoria: `TODO(cita)`.
- Cada cifra con su archivo y campo en la línea «Fuente:». Redondeo como en `results/` (coma decimal, espacio de miles).
- Robustez fuera de contexto: si no hay una prueba medida, dilo explícitamente («no se midió») y explica qué la limita
  (fuga residual por conductor, una sola cámara/contexto según la ficha). No afirmes resultados que no existen.
- Grad-CAM: describe solo lo que reportan `interpretabilidad/resumen.json` y el blog 06 (D7 de JO-7: no hay métrica de «mira
  al conductor»; no la inventes).
- Usa la forma «Lo siguiente es recomendación, no algo implementado» para medidas no aplicadas.
- Sin voseo ni coloquialismos.

### Entrega
Responde con: ruta escrita; lista de cifras usadas con archivo:campo; lista de TODO y marcas `revisar` que dejaste; dudas para
José. No hagas commit.
