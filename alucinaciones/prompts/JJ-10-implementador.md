# JJ-10 — prompt literal al implementador (Sonnet), 29-nov-2026

```text
Eres el implementador de la tarea JJ-10 (M3, Trabajo 3), dirigido por la sesión principal de Juan José. Rama dev/juanjose.
Repositorio: C:\Repositorios\Trabajo3_Redes_Neuronales. Idioma: español. Usa SIEMPRE .venv\Scripts\python (nunca el python del
PATH). Sin internet. NO hagas commits, push ni PR. Prueba primero, luego código. Un solo proceso con torch a la vez (la máquina
tiene poca RAM): corre los comandos que entrenan uno detrás de otro, nunca en paralelo.

LEE ANTES (y solo esto):
- docs/spec/SPEC.md: §0, §4.1 (comandos y claves en vivo de M3: modelo.dim_embedding, modelo.negativos_por_positivo,
  perdida.tipo, evaluacion.k, semillas.n), §5.9, §5.10 (notebooks) y §5.12 (veredictos).
- docs/spec/partes/juanjose.md §3.3 (D26–D30 y el bloque «[DECIDIDO, Juan José, 29-nov] (cierra el [PROPUESTO] anterior, en JJ-10)»).
- notebooks/00_sustentacion.py, src/comun/notebooks.py, tests/test_notebook_00.py, tests/test_notebooks_comun.py (estilo a imitar).
- configs/m3/demo.yaml, configs/m3/negocio.yaml, configs/m3/base.yaml (bloque negocio), configs/m3/eda.yaml.
- src/m3_recomendacion/negocio.py (hipotesis_modelado, _frase_limite, _frase_h7 y alrededores) y tests/test_negocio_m3.py.

ARCHIVOS QUE PUEDES TOCAR: src/m3_recomendacion/negocio.py, configs/m3/eda.yaml (solo comentarios y, si hace falta, una clave
nueva de M3), un módulo nuevo src/m3_recomendacion/notebook.py, notebooks/05_m3.py y notebooks/05_m3.ipynb (nuevos),
tests/test_notebook_05.py (nuevo), tests/test_negocio_m3.py y las salidas regeneradas de results/data/m3/eda/hipotesis.json y
results/data/m3/negocio/*.json. NO toques: src/comun/, run.py, notebooks/00_sustentacion.*, configs/notebooks/, tests/test_blog.py,
el blog, ni archivos de M1/M2.

TAREA A — `en_el_limite` deja de aplicarse a H-M3-7..9 [DECIDIDO, Juan José, 29-nov]
Hoy negocio.py calcula la marca `efecto.en_el_limite` de JJ-2 también para las 11 pruebas de la familia «modelado» y el
`resultado` de H-M3-7 dice «La marca `en_el_limite` de JJ-2 está activa, pero su tolerancia (0,005) no es menor que el efecto
mínimo (0,003): no discrimina…». Decisión: la marca NO se aplica a H-M3-7..9 (tolerancia 0,005 ≥ mínimo 0,003: no informa). En
su lugar el resultado reporta la sensibilidad ya medida (con mínimo 0,001, H-M3-7 pasa de «confirmada» a «no concluyente»;
`_frase_h7` ya la escribe: no la quites). Para H-M3-1..6 todo queda igual.
1. Prueba primero (tests/test_negocio_m3.py): las pruebas de la familia «modelado» no llevan la marca aplicada (p. ej.
   `efecto.en_el_limite` ausente o None, con una clave explícita que diga que no aplica y por qué; elige lo más simple y
   coherente con el código actual, y dime qué elegiste) y ningún `resultado` de H-M3-7..9 menciona `en_el_limite`; el de H-M3-7
   sigue trayendo la sensibilidad. Ajusta las pruebas existentes que fijaban el comportamiento anterior.
2. Cambia negocio.py (lo mínimo; elimina `_frase_limite` si queda sin uso) y, en configs/m3/eda.yaml, el comentario de
   `tolerancia_limite`: se aplica solo a la familia confirmatoria H-M3-1..6 de JJ-2; no a H-M3-7..9 (D30).
3. Regenera, en este orden y uno tras otro: `.venv\Scripts\python run.py m3-eda --config configs/m3/eda.yaml` y luego
   `.venv\Scripts\python run.py m3 --config configs/m3/negocio.yaml` (≈ 2 min; la simulación de usuarios nuevos es determinista).
   Después revisa `git diff --stat` y `git diff` de results/ y blog/docs/figures/: H-M3-1..6 de hipotesis.json deben quedar
   idénticas; en hipotesis.json y hipotesis_modelado.json solo deben cambiar H-M3-7..9 en lo de la marca; usuarios_nuevos,
   concentracion, campana y usuarios_ejemplo solo en campos de tiempo (si cambia otra cifra, DETENTE y repórtalo, no lo
   corrijas a mano). Si alguna figura versionada cambia solo de bytes, dímelo (no la restaures sin avisar). Nada se escribe a
   mano en results/.

TAREA B — notebooks/05_m3.py (núcleo §5.10), estilo de 00_sustentacion.py, CERO lógica propia
- Formato percent de Jupytext (misma cabecera que 00). Celdas: (1) markdown con título «05 · M3 — Recomendación de destinos» y
  equivalente en terminal; (2) PRIMERA celda de código = parámetros: `CONFIG = "configs/m3/demo.yaml"` y `SET = {}` (mismas
  claves que --set), con un ejemplo comentado que use modelo.dim_embedding, perdida.tipo, modelo.negativos_por_positivo y
  evaluacion.k; (3) segunda celda de código: `from src.comun.notebooks import config_notebook, correr_demo` y
  `cfg = config_notebook(CONFIG, SET)` (resuelve e imprime); (4) markdown «### Predicción antes de ejecutar» con las tres
  viñetas de 00; (5) celda que corre la demo con `correr_demo` de src/comun/notebooks.py (un dict literal
  `{"demos": {"m3": {"subcomando": "m3", "config": CONFIG}}}` es aceptable; nada de bucles ni funciones en el notebook);
  (6) celda que compara contra la corrida de referencia guardada.
- La corrida de referencia guardada es results/data/m3/summary.json (corrida final versionada: 30 semillas, configuración final).
  La comparación la hace una función nueva en src/m3_recomendacion/notebook.py (p. ej. `comparar_con_referencia(carpeta_demo,
  ruta_referencia, metricas=("ndcg@5", "recall@10"))`) que lee el summary.json de la demo (salida.carpeta de la config
  resuelta, hoy results/data/m3_demo) y el de referencia, e imprime y devuelve una tabla por modelo (media ± desviación de la demo
  frente a la referencia) con una nota de que la demo usa 3 semillas y 4 ensayos de la MF y la referencia 30 semillas y 20
  ensayos. Si la métrica no existe (p. ej. evaluacion.k sin 5 o 10), lo dice sin fallar. Prueba primero (tests/test_notebook_05.py):
  estructura de celdas como test_notebook_00.py (primera celda de código con CONFIG y SET, segunda con config_notebook, celda
  «Predicción antes de ejecutar», sin `def`/`for`/`class` en el notebook) y la función de comparación con dos summary.json de
  juguete en tmp_path.
- Genera y ejecuta SOLO el 05 (run.py notebooks ejecuta todos, incluido el 00 de Daniel, con las demos de M1 y M2): usa
  `.venv\Scripts\python -c "import time; from pathlib import Path; from src.comun.notebooks import ejecutar; t=time.perf_counter(); print(ejecutar(Path('notebooks/05_m3.py'))); print(f'{time.perf_counter()-t:.1f} s')"`.
  Debe tardar < 2 min en CPU. El .ipynb con salidas se versiona (igual que 00_sustentacion.ipynb): déjalo en notebooks/.

TAREA C — Demo y los 4 --set de §4.1 (E3)
Corre, uno tras otro y midiendo el tiempo de pared de cada uno (p. ej. con Measure-Command de PowerShell o `time` de Git Bash):
  .venv\Scripts\python run.py m3 --config configs/m3/demo.yaml
  ... --set modelo.dim_embedding=8
  ... --set perdida.tipo=bpr
  ... --set modelo.negativos_por_positivo=8
  ... --set evaluacion.k=[1,3,5,10,20]   (o la sintaxis de lista que acepte el cargador; comprueba cuál)
Después de cada corrida copia results/data/m3_demo/summary.json a tu scratchpad con otro nombre (la siguiente lo pisa). Arma
una tabla con, por corrida: tiempo total, y para la red y la MF NDCG@5 y Recall@10 (media ± desviación de las 3 semillas);
para evaluacion.k agrega la métrica nueva (p. ej. Recall@20) de cada modelo. Dime también qué parte de la salida impresa
cambia con cada --set (la config resuelta lo muestra). Si algún --set no cambia el resultado, dilo con la evidencia; no lo
fuerces. Verifica que la demo NO escribe en results/data/m3/ ni en models/m3/ (git status).

ACEPTACIÓN Y REPORTE
- `.venv\Scripts\python -m pytest -q tests/test_negocio_m3.py tests/test_notebook_05.py tests/test_fuga_m3.py tests/test_eda_m3.py`
  en verde (pega la última línea real).
- Devuélveme: archivos creados/modificados; qué elegiste para la marca en la familia «modelado»; el diff resumido de
  hipotesis.json y hipotesis_modelado.json (texto viejo → nuevo de H-M3-7); git diff --stat de results/ y blog/docs/figures/; la
  salida real (últimas líneas) y el tiempo del notebook 05; la tabla de la tarea C con tiempos; cualquier cosa que no hayas
  podido hacer. No inventes cifras: todo lo que reportes sale de una salida real.
```
