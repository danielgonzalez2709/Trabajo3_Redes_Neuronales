# JO-13 · redactor-tecnico · hallazgos de M2 para la cacería (para Andrés, AN-10)

Orquestador: sesión principal de José (Opus). Fecha: 2026-12-01. Rama: `dev/jose`.

## Prompt literal

Eres el redactor-tecnico del Trabajo 3. Tarea: consolidar los candidatos de M2 a la «Cacería de la alucinación» en un documento
para Andrés, que consolida la cacería del grupo (AN-10: ≥ 5 hallazgos, ≥ 3 categorías, ≥ 1 por módulo, plantilla de 6 puntos).
Idioma del artefacto: español neutro y profesional.

### Qué producir
Un solo archivo nuevo: `docs/aportes/hallazgos_m2.md`. No edites ningún otro archivo (en particular NO edites
`alucinaciones/registro.md`; si encuentras inconsistencias en él, repórtalas en el documento y en tu respuesta).

### Modelo de formato
Lee completo `docs/aportes/hallazgos_m3.md` y copia su estructura: §1 Conteo real (tabla por categoría), §2 Criterio de firmeza y
origen (S / O / H), §3 Ranking del más firme al más débil, §4 Fichas con la plantilla de 6 puntos del registro, §5 Recomendación
para la cuenta final, §6 Mensaje para Andrés listo para pegar. No numeres los hallazgos como H-0n: eso lo hace Andrés.

### Fuentes (únicas)
- `alucinaciones/registro.md`: todas las entradas «H-?? (JO-…)» y la fila M2 de la tabla de cobertura. Lee también la plantilla
  de 6 puntos al inicio del registro y las reglas de la cacería en el Anexo de `docs/spec/SPEC.md` (busca «Cacería»).
- `alucinaciones/evidencias/JO-*/` y `alucinaciones/prompts/JO-*`.
- `docs/MEMORIA.md`, sección «Cacería», línea «Candidatos M2»: dice 17 candidatos (JO-1 ×1, JO-2 ×3, JO-3 ×3, JO-4 ×1, JO-5 ×2,
  JO-7 ×1, JO-8 ×1, JO-9 ×1, JO-10 ×1, JO-11 ×4). NO lo des por cierto: cuenta tú mismo contra el registro y reporta toda
  diferencia (candidatos en MEMORIA que no están en el registro o al revés, y cuáles no tienen prompt literal o evidencia).
- Nuevos de JO-12 (aporte de ética, 1-dic), aún no registrados: el informe del cazador está resumido aquí y su evidencia en
  `alucinaciones/evidencias/JO-12/`; el prompt del redactor es `alucinaciones/prompts/JO-12-redactor-tecnico-etica.md` y el del
  cazador `JO-12-cazador-alucinaciones.md`. Los tres, del redactor-tecnico (Sonnet), menores, detectados por cazador-alucinaciones
  y corregidos en el commit `e3cb6e2` de `docs/aportes/etica_m2.md`:
  - H-1 (Datos): «solo hay dos teléfonos y un país» y «un conjunto de otro país con otros teléfonos» como hechos, cuando es lo
    que declara la fuente y no está verificado para el 91 % de imágenes de 640 × 480 sin EXIF.
  - H-2 (Conceptos/normativa): «el PESV exige a flotas de más de diez vehículos un programa de prevención de la distracción»
    mezcla la Ley 1503 de 2011, art. 12 (obligación del PESV) con el programa mínimo de la Resolución 40595 de 2022.
  - H-3 (Conceptos): «los mapas Grad-CAM de los aciertos se concentran en el conductor», contradicho por m2_01031 (mapa sobre el
    parabrisas) en `blog/docs/figures/m2/gradcam_aciertos.png`.
  Inclúyelos como candidatos de JO-12, rotulados «aún no en el registro». Para verificar el texto original anterior a la
  corrección usa `git show e3cb6e2 -- docs/aportes/etica_m2.md` y el diff con el commit siguiente.

### Reglas duras
- Prohibido inventar campos de la plantilla. Si a un candidato le falta prompt literal, evidencia o respuesta correcta, dilo
  explícitamente en su ficha y bájalo en el ranking; no lo completes de memoria.
- Distingue el origen (S, O, H) con la misma lógica que `hallazgos_m3.md`; declara cuando el error nació en el prompt del
  orquestador (Opus) y no en el subagente.
- Señala qué categorías cubre M2 y, en especial, si M2 aporta alguna de Bibliografía o de Datos del mundo real, que ayudan a la
  cobertura del grupo.
- No toques ni recalcules resultados de `results/`; si citas una cifra, di de qué archivo de evidencia sale.

### Entrega
Responde con: ruta escrita; conteo final por categoría y por tarea; diferencias encontradas entre MEMORIA y el registro; los 3–5
candidatos más firmes recomendados para la cuenta final; dudas para José. No hagas commit.
