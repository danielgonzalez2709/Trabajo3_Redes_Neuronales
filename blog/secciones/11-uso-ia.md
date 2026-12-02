## Uso de IA

<!-- DA-9a (redactor-tecnico, Sonnet): metodología y revisiones de DA-1 y DA-3. DA-12 (sesión de Daniel, 29-nov): prompts principales e impacto, con cifras de alucinaciones/prompts/ y alucinaciones/registro.md. Condensada el 2026-11-30: el detalle pasó al Anexo B. -->

El enunciado espera que se use inteligencia artificial y advierte que esta se equivoca, a veces con total seguridad. Este equipo
trabajó con Claude Code y organizó su uso como un proceso con reglas, no como una conversación suelta.

**Cómo se trabajó.** Primero se escribió lo que había que construir (un Spec con las reglas, los contratos entre módulos y el
enunciado literal) y solo después se construyó. Cada integrante dirigió su propia sesión de Claude Code, que repartió cada tarea
entre agentes especializados con el contexto mínimo: un implementador escribe la prueba y el código; un revisor comprueba que
cumpla el Spec; otro revisa la claridad, y un verificador en Opus (matemático, de fugas o cazador de alucinaciones) intenta
romper el resultado. Ningún revisor modifica archivos, y nada llega a `main` sin un pull request que revisa una persona. Las
reglas que más pesaron:

- **Prohibido inventar** datos, constantes, normas, referencias o resultados: si falta algo se escribe `TODO(dato-faltante)`.
- Las variables salen del diccionario oficial de cada conjunto y las normas de su fuente oficial, nunca de una IA.
- Todo prompt se guarda literal antes de enviarlo: hay 212 en `alucinaciones/prompts/`.
- Quien escribe no es quien revisa, y los verificadores de matemáticas y de fugas corren en el modelo más capaz, porque ahí un
  error suena convincente.

El [Anexo B](#anexo-b-uso-de-ia-agentes-prompts-principales-y-revisiones) detalla el flujo, los 16 agentes con su modelo, los prompts principales de cada módulo y lo que los revisores
detectaron en las primeras tareas.

### Impacto en el resultado final

**Qué hizo la IA y qué hicieron las personas.** Casi todo el código, las pruebas y los borradores del blog los escribieron
subagentes. Las personas escribieron el Spec, tomaron las decisiones marcadas como [DECIDIDO] en cada spec personal, revisaron
cada pull request y decidieron qué se corregía. Cuando una decisión se delegó en la IA (JO-4, por ejemplo), quedó escrita como
delegada, con su justificación, para que el integrante la pueda defender.

**Lo que los revisores atraparon.** Al 29-nov, cuando se escribió esta sección, el registro de la cacería tenía 36 candidatos: 20 de
M3, 8 de M2, 7 de M1 y 1 común (`alucinaciones/registro.md`); a la entrega tiene entre 75 y 90, y nueve se confirmaron como
hallazgos (H-01 a H-09, en la sección «Cacería de la alucinación»). En 25 de aquellos 36 el detector fue uno de los tres verificadores adversariales en Opus
(`verificador-matematico`, `auditor-fugas` o `cazador-alucinaciones`); el resto lo encontraron el `revisor-spec`, el
`revisor-calidad`, la propia sesión principal o un integrante. Sin esos verificadores habrían llegado al reporte, entre otros:

- una factorización «óptima» que era la solución trivial X = Y = 0 (JJ-4);
- un gradiente erróneo de la binomial negativa en k = 10⁴ (AN-2);
- una garantía de reproducibilidad «bit a bit» que no se cumplía al cambiar el número de hilos (AN-3);
- conclusiones del blog que la tabla de al lado contradice (JJ-6) y una interpretación de un índice de costos que la fuente no
  permite (CA-6a).

**Los errores también nacen en el prompt.** Varios candidatos no los inventó el agente que los escribió: venían como premisa en el
prompt (de una persona o de la sesión principal) y el agente los convirtió en un hecho. Pasó con «un acierto por lugar es trivial»
(JJ-3, premisa humana; lo observado era lo esperado por azar), con «bit a bit en CPU» (AN-3), con los rangos de búsqueda que
llevaron a X = Y = 0 (JJ-4) y con la medida de «personalización» (JJ-5). Por eso los verificadores reciben el criterio de
aceptación y no las conclusiones esperadas.

**El Spec cambió por la IA, a propósito.** El `auditor-fugas` de DA-3 llevó tres reglas al núcleo (v0.5: lista blanca de columnas,
prueba sin excluir anómalos y último origen anclado al 2023-12-01), y la verificación de AN-1 llevó a la v0.8 (`modelo.fin`
obligatorio y comprobado por el arnés). Son cambios que una persona aprobó por pull request, no decisiones silenciosas de un agente.

**Lo que ningún revisor atrapó.** Algunos defectos aparecieron después, al usar el trabajo:

- La marca `\bibliografia` del blog (H-09) pasó todos los builds hasta que alguien escribió la primera cita.
- `test_no_network` reescribía los JSON de M3 de la app en cada corrida de la suite desde que existió el exportador; lo reportaron
  Andrés y José al ver archivos modificados que no habían tocado.
- Una prueba de M1 usa `/tmp` como ruta absoluta: pasa en la integración continua (Linux) y falla en los computadores con Windows del equipo.

Los tres se corrigieron o están anotados, y los dos primeros llevan ahora una prueba que los detecta.

La prueba de H-09 ya sirvió: mientras se escribía esta misma sección, un script de la sesión de Daniel volvió a guardar la
marca con un carácter de retroceso, y esta vez `tests/test_blog.py` lo detectó antes del commit.

**Costo.** El flujo no es gratis: 212 prompts guardados, tareas con hasta seis vueltas de implementador (JO-3) y revisores que a
veces se equivocan (el `revisor-calidad` de JO-4 afirmó un comportamiento del CLI que no existe, y es un candidato más). No se
midió el tiempo que la IA ahorró ni qué proporción del código quedó tal como la escribió el primer implementador, así que este
reporte no da esas cifras.

**Lecciones.** La IA aceleró la escritura, y la verificación adversarial fue lo que hizo confiable el resultado. Las reglas que más
pesaron:

- prohibir inventar datos y exigir `TODO(dato-faltante)`;
- guardar cada prompt antes de enviarlo;
- separar a quien escribe de quien revisa;
- poner en Opus a los verificadores de matemáticas y de fugas, que son donde un error suena convincente.
