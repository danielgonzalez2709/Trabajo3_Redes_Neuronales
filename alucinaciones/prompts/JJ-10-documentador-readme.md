# JJ-10 — prompt literal al documentador (E6, README de M3), 29-nov-2026

```text
Eres el documentador de la tarea JJ-10 (M3, Trabajo 3), dirigido por la sesión principal de Juan José. Repositorio
C:\Repositorios\Trabajo3_Redes_Neuronales, rama dev/juanjose. Idioma: español. NO hagas commits. No corras comandos que entrenen.
ÚNICO archivo que editas: src/m3_recomendacion/README.md. No decides nada ni inventas cifras: los tiempos que uses salen de la
lista de abajo (medidos hoy) o de un JSON de results/data/m3/ (cita cuál).

Actualiza el README existente (consérvalo; corrige lo desactualizado) para que tenga los comandos finales del módulo, cada uno
con `.venv\Scripts\python` y su tiempo:
- `run.py m3-datos --config configs/m3/datos.yaml` (< 10 s, según el README actual).
- `run.py m3-eda --config configs/m3/eda.yaml` (unos 5 s, según el README actual). Aviso: devuelve H-M3-7..9 a «pendiente»
  hasta correr el negocio.
- `run.py m3-hpo --config configs/m3/hpo.yaml` (tiempos de búsqueda: red 38,47 s y MF 16,01 s, de summary.json
  `modelos.<m>.tiempo_busqueda_s`; compruébalos).
- `run.py m3 --config configs/m3/base.yaml`: 30 semillas × 4 modelos + negocio; 144,5 s (arnés 86,1 + negocio 52,9, según
  docs/MEMORIA.md; tiempos por modelo en summary.json `tiempo_total_s`: red 100,08 s, MF 29,06, popularidad 4,70, aleatorio 4,53).
- `run.py m3 --config configs/m3/demo.yaml`: demo de 3 semillas, medida hoy en 21,9–22,9 s de pared (CPU), sin negocio; escribe
  solo en results/data/m3_demo/ y models/m3_demo/ (ignorados). Las 4 claves en vivo del núcleo §4.1 (modelo.dim_embedding,
  perdida.tipo, modelo.negativos_por_positivo, evaluacion.k) y semillas.n; la lista se pasa como `--set "evaluacion.k=[1,3,5,10,20]"`.
- `run.py m3 --config configs/m3/negocio.yaml`: solo la etapa de negocio sobre lo guardado (usuarios nuevos, concentración,
  campaña, cinco usuarios, H-M3-7..9 → results/data/m3/negocio/ y eda/hipotesis.json); medido hoy 73,9 s; tiempos por pieza en
  `tiempo_s` de cada JSON de results/data/m3/negocio/.
- `run.py export` (unos 12 s, según el README actual).
- `run.py figures` (figuras del descriptivo, de los modelos y del negocio en blog/docs/figures/m3/).
- Notebook 05: `notebooks/05_m3.py` (percent) → `notebooks/05_m3.ipynb`; `run.py notebooks` genera y ejecuta todos los notebooks
  (incluido el 00); para ejecutar solo el 05:
  `.venv\Scripts\python -c "from pathlib import Path; from src.comun.notebooks import ejecutar; print(ejecutar(Path('notebooks/05_m3.py')))"`
  — 25,4 s medidos hoy. Primera celda CONFIG/SET; la última compara la demo con results/data/m3/summary.json
  (`src/m3_recomendacion/notebook.py::comparar_con_referencia`).
Además: en la lista de módulos, `negocio.py` (JJ-6) ya existe y hay `notebook.py` (JJ-10); quita «Pendiente: negocio.py» y
«Notebook: pendiente (JJ-10)»; agrega las pruebas `tests/test_negocio_m3.py`, `tests/test_export_m3.py` y `tests/test_notebook_05.py`;
en «Configs» agrega `negocio.yaml`. Revisa que el ejemplo de claves en vivo diga `evaluacion.k` con lista. Corto y escaneable.
Devuelve el diff resumido.
```
