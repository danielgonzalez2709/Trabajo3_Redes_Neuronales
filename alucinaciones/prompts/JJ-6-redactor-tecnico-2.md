# JJ-6 — 2.º prompt literal del orquestador (Opus 5.5) al redactor-tecnico (Sonnet), 2026-11-29

Correcciones del blog de JJ-6 tras las revisiones (revisor-spec y verificador-matematico: APROBADO CON OBSERVACIONES; auditor-fugas:
SIN FUGA). Mismas reglas del primer encargo (`alucinaciones/prompts/JJ-6-redactor-tecnico.md`): solo tocas
`blog/secciones/07-m3-recomendacion.md` (CRLF), sin commits, sin pytest ni run.py, toda cifra desde los JSON (lee de nuevo
`results/data/m3/negocio/*.json` y `results/data/m3/eda/hipotesis.json`: hay claves nuevas), cálculos tuyos marcados `revisar`.
El orquestador ya cambió la tabla `m3-veredictos` (H-M3-7..9 cerradas) y la frase que la introduce: no la deshagas.

## Errores a corregir (verificador-matematico)
- **E1** (subsección «Métricas en función de K»): «la popularidad es la única que queda por debajo del esperado en los cuatro K» es
  falso al pie de la letra (la red y el aleatorio también quedan por debajo en media). Corrige: la única que queda por debajo por más
  de una desviación entre semillas (compruébalo en `metricas_por_k.json`).
- **E2** («Concentración y cobertura»): «su media es algo menos concentrada que la de la factorización» contradice la tabla: la red es
  MÁS concentrada (Gini 0,9904 frente a 0,9694, HHI 0,1081 frente a 0,0305, cobertura 0,016 frente a 0,068); solo está menos sesgada
  hacia los destinos populares (cuota del 1 %: 0,203 frente a 0,292). Reescríbelo así.
- **E3** («Veredicto de H-M3-7, H-M3-8 y H-M3-9»): ya no dice «pendiente» la tabla `m3-veredictos`; quita esa frase y el punto (1)
  del comentario `revisar` obsoleto.
- **E4** (mismo lugar): «“Confirmada” significa que la hipótesis “no supera” no se refuta» describe mal la regla. «Refuta» de la
  regla de JJ-2 exige que el IC 95 % excluya una ventaja ≥ 0,003 (su límite superior es 0,00235): es más fuerte que «no se refuta».
  Di además que el veredicto depende del mínimo elegido (con 0,001 sería «no concluyente»), que el mínimo se decidió el 29-nov con
  los resultados de JJ-5 ya conocidos, y que la red supera a la popularidad en 24 de 30 semillas (error estándar de la diferencia
  entre semillas 0,00019): ventaja consistente pero menor que el mínimo. En H-M3-9, «no hay evidencia» → «el IC 95 % excluye
  muchas − pocas ≥ 0,003».
- **E5**: en H-M3-9 no cites `en_el_limite` como advertencia (no discrimina: tolerancia 0,005 ≥ mínimo 0,003, igual que en H7).

## Observaciones del verificador y del revisor-spec
- «Concentración de la demanda»: usa como base principal la demanda de PRUEBA (D27); «2,41 veces su demanda de entrenamiento» →
  2,61 frente a prueba (train como sensibilidad). Agrega lo nuevo de `concentracion.json`: el modelo de la app (`semilla_app`, red,
  K = 5: taj_mahal 49,9 %, sobrecarga 2,61; K = 1: 48,0 %, 2,51) y `fraccion_semillas_algun_lugar_sobre_la_holgura` (red: 1,0 para
  las holguras 1,0, 1,2 y 1,5: en TODAS las semillas algún lugar supera incluso 1,5; MF: 1,0 / 0,53 / 0,0; aleatorio 1,0 / 0 / 0).
  Matiza «no con la factorización»: depende de la holgura. La respuesta directa de la primera frase debe reflejar esto.
- «Acierto por lugar»: agrega el esperado bajo independencia (`esperado_condicional_independencia` y
  `acierto_por_lugar_k3_esperado_total_independencia`): red 0,2313 esperado frente a 0,2308 observado; la caída se explica entera por
  la concentración en un lugar, sin habilidad por lugar. La «causa de por qué la red repite lugar» sigue siendo hipótesis: no la
  afirmes. Sobre la tensión con «Modelos de referencia» (MF a 0,9 errores estándar frente a un IC que excluye el 0 aquí): explica en
  una frase que son dos unidades distintas (una semilla frente al promedio de 30 semillas por usuario) y deja el `revisar`.
- «Campaña»: la **primera frase** debe dar el lugar, el grupo y las conversiones esperadas (39,4 frente a 35,0 de un grupo al azar
  de 200). Rotula el intervalo Wilson × N como «IC 95 % del valor esperado» y agrega el intervalo predictivo de
  `estimacion_validacion.intervalo_predictivo` (objetivo ≈ [20; 64], al azar ≈ [23; 49], incrementales ≈ [−20; +32]: usa las
  cifras del JSON). Agrega a los supuestos la búsqueda de hiperparámetros (validación eligió también los hiperparámetros) y la razón
  de que σ(máx s) no sea la probabilidad del evento (es un lugar). «El intervalo del grupo contiene la tasa base» es un criterio
  débil (grupos anidados): úsalo solo como comprobación o quítalo. La figura `campana_m3.png` cambió (panel b): revisa su pie.
- «Usuarios nuevos»: la primera frase debe contener la respuesta (qué se recomendaría) además de que ninguna estrategia se distingue
  del azar. «Contenido + popularidad» es una propuesta con criterios no medidos: márcala en el texto como propuesta pendiente de la
  decisión de Juan José ([PROPUESTO]) y no como resultado. Agrega que la configuración de la red salió de una búsqueda que vio train y
  validación de esos usuarios (nota de `usuarios_nuevos.json`). Matiz del verificador: «no se distingue del azar» no es «es igual»;
  con ≈ 603 usuarios distintos solo se detectaría una diferencia del orden del doble del azar.
- Desactualizado tras cerrar H-M3-7..9 (revisor-spec), en el análisis descriptivo: «las tres últimas se cierran al modelar (JJ-10)»
  (≈ l. 273), la tabla `m3-hipotesis` con «Se cierra al modelar (JJ-10)» (≈ l. 288), «H-M3-9 … se cierra en JJ-10» (≈ l. 967) y la
  «Lectura de conjunto» de `m3-veredictos` («ninguna se confirma», ≈ l. 469: aclara que habla de H-M3-1 a H-M3-6). Cámbialos para
  que digan que se cerraron en esta subsección (JJ-6), sin reescribir lo demás.
- Tiempos viejos (revisor-spec): `summary.json` se reescribió solo en los tiempos. Actualiza los tiempos de las referencias y la red
  donde aparezcan (≈ l. 841-843, 982-983 y 1218: 5,74, 17,71, 33,71, 6,49, 97,29…) con los valores actuales de `summary.json`
  (`tiempo_total_s`, `tiempo_corridas_finales_s`, `tiempo_busqueda_s`), y cualquier cifra derivada de ellos.

## Entrega
Construcción estricta `.venv\Scripts\python -m mkdocs build --strict -f blog/mkdocs.yml` (salida real, últimas líneas); lista de
cambios (con línea) por cada punto de arriba; comentarios `revisar` nuevos o eliminados.
