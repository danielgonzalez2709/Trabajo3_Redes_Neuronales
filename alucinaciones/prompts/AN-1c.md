# AN-1c — prompt literal al `implementador-experto` (Opus): `modelo.fin`, 2026-11-29

Implementa el núcleo §5.3 v0.8 (léelo: protocolo, firma y regla 6). Reglas de AN-1a (sin commits; `referencia.py` intacto). Prueba primero.
Editas solo `src/m1_demanda/evaluacion.py`, `tests/test_evaluacion_m1.py`, `tests/test_fuga_m1.py`.
- `Pronosticador` gana `fin`; los modelos de Camila ya lo tienen (`pd.Timestamp`): compara por día y acepta `date` o `Timestamp`.
- `evaluar_origen_rodante(..., *, particion: Particion)` obligatorio. La comprobación va en una función pequeña propia, ANTES y DESPUÉS de
  `ajustar()` (un modelo no puede cambiar `fin` al ajustarse). No exige la lista exacta de orígenes (eso lo hace `metricas`).
- Mensajes de error exactos que digan qué pasó y cómo arreglarlo.
- Pruebas (≥ 5): sin `fin`; fin posterior (regresión de Camila con fin = 2023-12-31 sobre los 40 orígenes → error, caso real del
  auditor); modelo de búsqueda en prueba y al revés; fases mezcladas; origen < fin; `date` y `Timestamp`; `fin` cambiado dentro de `ajustar`.
- Adapta los usos existentes sin debilitar asertos. Corrige la frase de los docstrings que dice que el arnés no puede imponer el fin de
  train: di qué impone (lo declarado) y qué no (que sea verdad).
Las cinco salidas de `results/data/m1/evaluacion/` quedan byte a byte iguales. Otro agente escribe a la vez `perdidas.py` y
`tests/test_perdidas_m1.py`: no los toques. Informe: cambios, rojo→verde, pytest de los dos archivos + `test_referencia_m1.py`, SHA-256.
