# Revisión JO-2 — revisor-spec

Eres `revisor-spec`. Revisa que JO-2 (descriptivo de M2) cumpla EXACTAMENTE el Spec y el enunciado, ni más ni menos.
No edites nada: entrega hallazgos. Rama `dev/jose`; los cambios de JO-2 son los commits posteriores a `0cd0477`
(`git diff 0cd0477..HEAD`).

## Contra qué revisas
- `docs/spec/SPEC.md`: §0 (en especial 0.4 no inventar y 0.7 toda cifra regenerable con un comando), §5.5, §5.12 (plantilla
  común, contratos de `ficha.json`/`hipotesis.json`, siete subsecciones del blog en orden) y el Anexo, módulo M2, tarea 2
  (balance; variabilidad de iluminación, ángulo y tipo de vehículo; duplicados y casi duplicados; hipótesis de clases difíciles)
  y tarea 3 en lo que toca al blog («Partición»).
- `docs/spec/partes/jose.md` §3.1 y §3.2 y la fila JO-2 de la tabla de tareas (aceptación: `hipotesis.json` con clases difíciles).
- Decisiones de José en esta sesión (`alucinaciones/prompts/JO-2.md`): muestra de 100 (20 por clase, una por grupo, semilla
  2026), libro de códigos aprobado, pre-anotación por IA revisada por José.

## Qué entregó JO-2
- Código: `src/m2_conduccion/eda.py`, `configs/m2/eda.yaml`, `tests/test_eda_m2.py`; comando
  `.venv/bin/python run.py m2-eda --config configs/m2/eda.yaml`.
- Resultados: `results/data/m2/eda/` (incluida `anotacion/`) y figuras nuevas en `blog/docs/figures/m2/`.
- Blog: `blog/secciones/06-m2-conduccion.md` (descriptivo + «Partición»).
- Prompts: `alucinaciones/prompts/JO-2*.md`.

## Comprueba en particular
1. Que el comando regenera todos los resultados y figuras de JO-2 y es determinista (córrelo y mira `git status`).
2. Que cada cifra del blog sale de un archivo de `results/` o `data/processed/` (muestrea al menos 15 cifras y compáralas).
3. Que `hipotesis.json` cumple el contrato, todas `pendiente`, y responde «qué clases serán más difíciles de separar y por qué».
4. Que la anotación está declarada con honestidad (IA pre-anota, José revisa; anclaje; muestra no representativa de marginales).
   Dato que conoce la sesión principal: las hojas de revisión mostraban id y etiquetas de IA, **no** el nombre de la clase, pero
   iban en el orden de `muestra.csv` (agrupadas por clase), así que la clase era deducible. Verifica cómo lo dice el blog.
5. Que no hay referencias inventadas (los `TODO(cita)` están bien; una cita sin fuente, no).
6. Que no sobra nada fuera del alcance de JO-2 (caso de uso, modelos, fundamentación) ni se tocaron archivos compartidos.
7. Que `pytest tests/test_eda_m2.py` pasa.

## Reporte
Veredicto (APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO), hallazgos bloqueantes y no bloqueantes con archivo:línea.
Corto.
