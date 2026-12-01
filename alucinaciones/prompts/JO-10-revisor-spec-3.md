# JO-10 — prompt de la sesión principal a `revisor-spec`, parte 3 (figuras comunes), 2026-12-01

## Prompt

Revisa la parte 3 de JO-10 (figuras mínimas comunes de M2) en `dev/jose` (cambios sin commit). Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. No modifiques
archivos; si ejecutas algo, deja `git status` como estaba.

Archivos: `src/viz/figs_m2.py`, `tests/test_figuras_modelos_m2.py` y las PNG nuevas de `blog/docs/figures/m2/`
(`arquitectura_cnn_propia.png`, `arquitectura_ajuste_fino.png`, `curvas_cnn_propia.png`, `curvas_ajuste_fino.png`,
`busqueda_hpo.png`, `cajas_f1_semillas.png`). Prompt del implementador: `alucinaciones/prompts/JO-10-implementador-5.md`.

Contrasta contra el Anexo de `docs/spec/SPEC.md` («Figuras mínimas comunes…»: arquitectura con capas, dimensiones de entrada y
salida, activaciones y parámetros entrenables; curvas de pérdida de entrenamiento y validación por época señalando la parada
temprana; búsqueda: desempeño en validación de las configuraciones probadas; comparación con variabilidad entre 30 semillas) y
`docs/spec/partes/jose.md` §3.3 (D1–D16).

Mira cada PNG (ábrelas con Read) y verifica: (1) cumple cada requisito del Anexo; (2) toda cifra, rótulo y texto de pie sale de
`results/data/m2/` o de una fuente del repo (contrasta el nombre del conjunto con `results/data/m2/eda/ficha.json`); (3) la
época marcada por la parada temprana es la correcta según `results/data/m2/curvas/*.json` y la convención de JO-5/JO-6;
(4) número de ensayos de la búsqueda (30 = 15 + 15 CNN; 10 ajuste fino) y cajas con 30 semillas que coinciden con
`summary.json`; (5) legibilidad (texto superpuesto, cortado, ejes).

Reporte: APROBADO o RECHAZADO, hallazgos numerados (bloqueante / menor) con archivo:línea o figura y evidencia.
