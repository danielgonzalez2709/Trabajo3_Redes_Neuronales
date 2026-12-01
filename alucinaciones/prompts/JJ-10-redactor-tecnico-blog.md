# JJ-10 — prompt literal al redactor-tecnico (Sonnet) para el blog 07, 29-nov-2026

```text
Eres el redactor-tecnico de la tarea JJ-10 (M3, Trabajo 3), dirigido por la sesión principal de Juan José. Repositorio:
C:\Repositorios\Trabajo3_Redes_Neuronales, rama dev/juanjose. Idioma: español, para un profesor que lee el reporte técnico. Usa
.venv\Scripts\python. Sin internet. NO hagas commits. NO corras nada que entrene (ni run.py m3, ni m3-eda, ni notebooks): otro
agente está regenerando results/ en paralelo. ÚNICO archivo que editas: blog/secciones/07-m3-recomendacion.md. No toques
09-discusion.md, 10-etica.md, tests/test_blog.py, references.bib ni nada fuera de ese archivo.

LEE ANTES:
- docs/spec/SPEC.md: §0 (reglas: prohibido inventar; toda cifra sale de results/), §5.12 (plantilla y veredictos), §6
  (comparación justa) y en el Anexo: «Módulo 3» completo, «Regla de comparación justa», «Discusión», «Entregables» punto 1
  (figuras y tablas numeradas, con título y fuente, citadas; APA; fundamentación).
- docs/spec/partes/juanjose.md §3.1–§3.3 (D1–D30 y el bloque «[DECIDIDO, Juan José, 29-nov] (cierra el [PROPUESTO] anterior,
  en JJ-10)»; también «Valores de JJ-4», D12 y la línea «[DECIDIDO, Juan José, 27-nov] (antes [PROPUESTO] por el orquestador de
  JJ-5…)»: varias cosas que los comentarios `revisar` dan como propuestas ya están decididas).
- blog/hooks/reporte.py (sintaxis de `::: figura`/`::: tabla`, `[[fig:..]]`/`[[tab:..]]` y cómo numera) y el 07 completo.
- Cifras: results/data/m3/summary.json, metricas_por_k.json, metricas_por_grupo.json, hpo_ensayos.json, arquitectura/red.json,
  curvas/red.json, embeddings_2d.json, particion/resumen.json, eda/*.json y negocio/*.json.

DECISIONES DE JUAN JOSÉ QUE APLICAS (29-nov):
1. Lo [PROPUESTO] de JJ-6 queda decidido: regla de contenido; la comprobación de la campaña en prueba es SOLO chequeo secundario
   (la cifra principal es la de validación); el quinto usuario de relleno se conserva y el texto dice qué criterio de D29 no se
   pudo cumplir con los cuatro roles y por qué se agregó (léelo de usuarios_ejemplo.json, `criterio_de_seleccion`); mínimo
   0,003 también para el acierto; run_id 100–105.
2. Clientes nuevos: se recomienda «contenido + popularidad» como DECISIÓN DE DISEÑO: ninguna estrategia supera al azar en acierto;
   se elige por coherencia con lo que el cliente declara y porque reparte la demanda (más cobertura que la popularidad sola). Dilo
   así, NO como resultado medido; quita las marcas [PROPUESTO, pendiente de la decisión de Juan José].
3. `en_el_limite` NO se aplica a H-M3-7..9 (la tolerancia 0,005 supera el mínimo 0,003 y la marca no informa). En su lugar se
   reporta la sensibilidad ya medida: con mínimo 0,001, H-M3-7 pasa de «confirmada» a «no concluyente». Quita de la tabla
   m3-veredictos-modelado y del texto toda mención a la marca para H-M3-7..9; en el «Criterio de veredicto» del descriptivo
   aclara en una frase que la marca vale para H-M3-1..6 y no para H-M3-7..9. (Otro agente está cambiando hipotesis.json para que
   diga lo mismo.)
4. Acierto por lugar de la factorización con K = 3: se citan las dos cifras (0,9 errores estándar con una semilla en «Modelos de
   referencia»; IC bootstrap +0,018 [0,006; 0,031] del promedio de 30 semillas por usuario en «Acierto por lugar») aclarando que
   son unidades distintas.

QUÉ HACER
(a) Nueva subsección FINAL «### Discusión y aprendizajes de M3», que reemplaza el párrafo final que dice que eso queda para JJ-10.
    Responde lo que pide el enunciado («Discusión»): ¿qué aportó la red frente a las referencias? con base en
    - las métricas (tab. m3-resultados-red y fig. m3-cajas) y su variabilidad entre semillas, y el error muestral de 606 usuarios
      (las cifras de error estándar ya están en «Red neuronal de dos torres»; no inventes nuevas, si calculas algo nuevo dilo en la
      respuesta que me devuelves);
    - el costo de cómputo: tiempos de summary.json (red 100,08 s = 38,47 de búsqueda + 61,62 de 30 corridas; factorización 29,06;
      popularidad 4,70; aleatorio 4,53; compruébalos) y parámetros (52 192 de la red, 7 432 de la MF, 1 000 de la popularidad, 0 del
      aleatorio);
    - la interpretabilidad: dos torres (torre de usuario = preferencias, la que usa la app; v_i y b_i por destino) y la
      proyección 2D (fig. m3-embeddings-2d) frente a la popularidad (un conteo);
    - las consecuencias para el negocio: concentración (la red de la app pone 49,9 % del top-5 en Taj Mahal, 2,61 veces su
      demanda de prueba; algún lugar supera la holgura 1,5 en el 100 % de las semillas de la red), usuarios nuevos (ninguna se
      distingue del azar) y campaña (lift con IC que incluye el 0).
    Conclusión honesta: con estos datos generados y sin patrón la red no aporta en acierto; lo que sí muestra el trabajo es el
    método (comparación justa: misma partición con huella, mismo presupuesto de 20 ensayos, 30 semillas, parámetros; partición
    sin fuga; verificación). Incluye: cómo distingue la red entre dos copias del mismo lugar (solo por su embedding de id y su
    sesgo; el tipo es la única variable de contenido) y un bloque de limitaciones: datos generados; 1 000 ids = 5 lugares;
    validación solo con usuarios de ≥ 3 interacciones y usada en la parada temprana (y en la búsqueda); las 3 combinaciones de
    preferencias y la extrapolación del perfil nuevo en la app (cualquier otra combinación es extrapolación de la red).
    Luego «#### Lista de aprendizajes»: viñetas cortas y concretas, cada una ligada a algo que pasó en el modelado y con su cifra
    (p. ej. el colapso de la MF a X = Y = 0 por λ fuera de la cota (1 + α)σ_max; la concentración de la red que explica su acierto
    por lugar bajo el azar (1,16 lugares distintos en el top-3); los destinos fríos que nadie recomienda (345 del catálogo; 205
    usuarios de prueba con objetivo frío); la importancia de un piso aleatorio con esperado analítico; el efecto mínimo fijado
    para no declarar por ruido y la sensibilidad de H-M3-7; la desviación entre semillas no es el error de la prueba; las 4
    semillas en que todos reciben el mismo top-1). Nada de aprendizajes genéricos sin un hecho del módulo detrás.
    Si quieres una tabla o figura nueva en la discusión, solo con cifras existentes y con su bloque `::: tabla` numerado, título
    y fuente; preferible no crear figuras.
(b) Legibilidad en TODA la sección M3:
    - Quita las rutas de archivos y las claves JSON de DENTRO de las frases (p. ej. «(`ficha.json`, `conteos.interacciones`)»,
      «`results/data/m3/eda/...`», «`src/m3_recomendacion/eda.py`»). Las rutas van solo en la línea «Fuente:» de figuras y tablas.
      Si una cifra de la prosa no tiene tabla o figura que la respalde, pasa su procedencia a la «Fuente:» de la tabla o figura más
      cercana que trate ese tema o, si no hay ninguna, déjala en un comentario HTML invisible `<!-- fuente: archivo, clave -->` al
      final del párrafo (no se pierde la trazabilidad de §0.7). Los nombres de variables del conjunto (`Preferences`, `Type`,
      `VisitDate`) y de claves de config en vivo (`modelo.dim_embedding`…) sí pueden quedar en el texto.
    - Quita de la prosa las referencias a ids de tarea («JJ-4», «JJ-6», «se decide en JJ-10»): cámbialas por el nombre de la
      subsección. Los códigos de decisión (D1…D30) pueden quedar si aportan, pero no los multipliques.
    - Elimina los comentarios de cabecera de cada subsección («<!-- JJ-4 (redactor-tecnico, Sonnet) para Juan José… -->»).
    - Resuelve y elimina TODOS los comentarios `<!-- revisar ... -->`: si documentan un cálculo del redactor, integra lo
      necesario en la «Fuente:» de la tabla o figura correspondiente (p. ej. «cálculo propio: 0,0031 × 606») o en el texto, y
      borra el comentario; si piden una decisión, aplícala si está en las decisiones de arriba o en juanjose.md como [DECIDIDO]
      (D12 fija K ∈ {1, 3, 5, 10} y pocas ≤ 2 / muchas ≥ 3; «Valores de JJ-4» fija el tope λ = 5,0 y la tolerancia 1e-8; la línea
      del 27-nov fija dropout_id 0,2 y usar_demografia falso; JJ-7 dejó `perfil_nuevo.json` real con las 5 opciones de
      Preferences). Si un comentario necesita una decisión que NO está ni aquí ni en juanjose.md (p. ej. el canal y el momento del
      caso de uso, o los efectos mínimos de JJ-2 si siguen [PROPUESTO]), déjalo tal cual y lístalo en tu respuesta.
    - NO borres los `TODO(cita)`, `TODO(dato-faltante)` ni los [VERIFICAR]: son para JJ-9.
    - Que cada figura y tabla esté en un bloque `::: figura`/`::: tabla` con título y fuente, y citada en el texto con
      [[fig:..]]/[[tab:..]] (ninguna huérfana). Comprueba también que ninguna cita apunte a una etiqueta inexistente.
(c) Fundamentación de M3 completa según el Anexo: formulación de la factorización de matrices (está en «Modelos de referencia»)
    y de la arquitectura de dos torres (en «Red neuronal de dos torres»); derivación de BCE con negativos y de BPR desde su modelo
    probabilístico (en «Pérdidas derivadas…»); definición de Precision, Recall, NDCG y cobertura (en «Métricas de evaluación»).
    Revisa que cada una esté completa y correcta (p. ej. que la BCE y la BPR partan de la verosimilitud y lleguen a la pérdida, que
    el signo de BPR sea s⁺ − s⁻) y, si algo falta o está disperso, complétalo o agrégalo; al inicio de la discusión (o donde sea
    más claro) pon un párrafo corto «Dónde está la fundamentación del módulo» que enlace las cuatro piezas por subsección. No
    inventes referencias: si citas algo que no está en blog/references.bib, deja `TODO(cita)`.

ANTES DE DEVOLVER
- `.venv\Scripts\python -m mkdocs build --strict -f blog/mkdocs.yml` (o el comando de construcción estricta que use el
  repositorio: búscalo en .github/workflows/blog.yml) y `.venv\Scripts\python -m pytest -q tests/test_blog.py`: pega la salida real
  (últimas líneas). Ambos en verde.
- `grep -c "revisar" blog/secciones/07-m3-recomendacion.md` y la lista de los que quedaron con su motivo.
DEVUELVE: resumen de los cambios por subsección; el texto completo de la nueva subsección «Discusión y aprendizajes de M3»; la
lista de aprendizajes; toda cifra nueva que hayas calculado tú (con su cálculo); la lista completa de TODO(cita) y [VERIFICAR]
de la sección (referencia, dónde aparece); los comentarios `revisar` que dejaste y por qué. No inventes cifras ni referencias.
```
