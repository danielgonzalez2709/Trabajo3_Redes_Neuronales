# JO-2 — correcciones de calidad (sesión principal → analista-experimentos)

José decidió (28-nov): corregir ahora las observaciones 2 y 3 de `revisor-calidad`; NO partir `eda.py` (queda para después).

Corrige en `src/m2_conduccion/eda.py` (pruebas primero en `tests/test_eda_m2.py`; sin commits; sin tocar `src/comun/`,
`run.py`, el núcleo ni otros módulos):

1. **`KeyError` disfrazado de dato faltante.** En `construir_hipotesis`, `armar` captura `KeyError` y lo convierte en
   «No disponible». Captura solo `_NoDisponible` (o la excepción propia que represente «falta la revisión humana»); cualquier
   otro error debe propagarse. Prueba: un resultado con una clave mal escrita hace fallar `construir_hipotesis`, no escribe
   «No disponible».
2. **Categorías del libro de códigos escritas a mano** (`bus`, `automovil`, `lateral`, `diagonal`, `frontal`): tómalas de la
   config o del libro de códigos y valida al inicio (en `validar_config` o al cargar el libro) que las que usan las hipótesis
   existan en el libro; si no, error claro antes de calcular nada.
3. **Prosa con juicio fijo** que no sale de los datos: «diferencias chicas con ese n», «con la intensidad indicada», «José los
   resolvió todos…», y cualquier otra que encuentres. Reemplázala por texto neutro o derivado de los resultados (p. ej. «José
   dejó N como no_determinable», con N calculado). Quita la llamada a `requiere_cruces()` usada solo por efecto lateral (hazlo
   explícito) y renombra la variable `n` que no es un tamaño de muestra.
4. **Libro de códigos cargado dos veces en `main`**: un único `_cargar_libro(cfg, anot)` con un solo `FileNotFoundError`.

Después: `.venv/bin/python run.py m2-eda --config configs/m2/eda.yaml`; `hipotesis.json` puede cambiar solo en el texto de las
frases corregidas (reporta el diff exacto de `hipotesis.json`); `muestra.csv` intacta; suite de M2 + `test_cli` en verde.
Si el texto de alguna hipótesis cambia, dilo para que la sesión principal ajuste el blog (`blog/secciones/06-m2-conduccion.md`),
que no debes editar. Reporte corto.
