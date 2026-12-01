## Reproducibilidad

<!-- DA-9 (Daniel). Borrador DA-9a de redactor-tecnico (Sonnet), actualizado el 2026-11-30 con los comandos de los tres módulos. -->

El enunciado exige un repositorio que se pueda clonar y ejecutar sin depender de internet ni de servicios externos. Esta sección
dice cómo instalar el entorno, qué comandos funcionan hoy, cómo se fijan las semillas, qué datos van en el repositorio y cómo se
reconstruyen los que no, y qué verifica la integración continua (README del repositorio y núcleo §7.1 del Spec).

### Instalación

El proyecto fija Python 3.12 y las versiones exactas de todas las dependencias en `requirements.txt` (generado con `pip freeze`,
incluye las transitivas). En Windows (PowerShell o Git Bash):

```bash
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Dos cuidados que salieron de la revisión de DA-1 (sección «Uso de IA»):

- **Clonar en una ruta corta**, por ejemplo `C:\proy\Trabajo3_Redes_Neuronales`. En una ruta profunda `pip install` falla por el
  límite de 260 caracteres de Windows, porque algunos paquetes traen rutas muy largas. La alternativa es habilitar las rutas largas
  de Windows (`LongPathsEnabled`, requiere administrador y reiniciar la sesión).
- **Usar siempre `.venv\Scripts\python`** (o activar el entorno). El `python` del PATH puede ser otra versión, por ejemplo 3.13,
  y no la 3.12 que fija el proyecto.

En Linux, la rueda de torch de PyPI trae CUDA (varios GB), así que primero se instala la de CPU y luego el resto, que es lo mismo
que hace la integración continua:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r requirements.txt
```

En macOS la rueda de PyPI ya es de CPU y el primer `pip` se puede omitir. Con GPU NVIDIA es opcional reinstalar torch desde
pytorch.org; las demos están pensadas para CPU. La aplicación web necesita Node 22.

### Comandos

Todo se corre desde la raíz del repositorio con `run.py`. Cada comando lee una configuración de `configs/`, imprime la
configuración resuelta y el tiempo total. Los parámetros se cambian con `--set clave.subclave=valor` (repetible) o en el archivo
de `configs/`, sin editar código, y una clave inexistente es un error. [[tab:repro-comandos]] lista los comandos que existen al
30 de noviembre de 2026. Un subcomando cuyo módulo aún no existe responde `pendiente: <dueño> (<tarea>)` y sale con código 2.

::: tabla repro-comandos
Título: Comandos para reproducir cada parte del trabajo
Fuente: `README.md`, `src/comun/cli.py` y el encabezado de cada archivo de `configs/`.

| Parte | Comando | Qué produce |
|---|---|---|
| Común | `run.py --help` · `pytest -q` · `mkdocs build --strict -f blog/mkdocs.yml` | Lista de subcomandos, pruebas y este reporte |
| M1 datos | `run.py m1-datos --config configs/m1/datos.yaml` | Series en `data/processed/m1/` (sin red, desde `data/raw/m1/`) |
| M1 descriptivo | `run.py m1-eda --config configs/m1/datos.yaml` | `results/data/m1/eda/` y sus figuras |
| M1 referencias | `python -m src.m1_demanda.referencia --config configs/m1/referencia.yaml` | Ingenuo estacional y regresión con calendario |
| M1 evaluación | `python -m src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml` | `results/data/m1/evaluacion/` |
| M1 operación | `run.py m1-operacion --config configs/m1/operacion.yaml` | `results/data/m1/operacion/` |
| M1 redes | `run.py m1 --config configs/m1/demo.yaml` (demo) o `base.yaml` | Pendiente: AN-4 y AN-5 |
| M2 datos | `run.py m2-datos --config configs/m2/datos.yaml` y luego `--config configs/m2/particion.yaml` | Imágenes 224×224 y partición por grupos |
| M2 descriptivo | `run.py m2-eda --config configs/m2/eda.yaml` | `results/data/m2/eda/` |
| M2 modelos | `run.py m2 --config configs/m2/<archivo>.yaml` con `referencia`, `cnn_propia`, `ajuste_fino`, `semillas_cnn_propia` o `semillas_ajuste_fino` | Logística, búsquedas y 30 semillas de cada red (`results/data/m2/`) |
| M3 datos | `run.py m3-datos --config configs/m3/datos.yaml` | `data/processed/m3/` y partición |
| M3 descriptivo | `run.py m3-eda --config configs/m3/eda.yaml` | `results/data/m3/eda/` |
| M3 modelos | `run.py m3-hpo --config configs/m3/hpo.yaml` · `run.py m3 --config configs/m3/base.yaml` (o `demo.yaml`) | Búsqueda, 30 semillas y negocio (`results/data/m3/`) |
| App | `run.py export` · `npm --prefix app ci` · `npm --prefix app run dev` | Archivos de `app/public/model/` y la app en `http://localhost:3000` |
| Notebooks | `run.py notebooks` | `notebooks/*.ipynb` ejecutados |
:::

Las demos están pensadas para la sustentación y no pisan lo versionado: escriben en carpetas `*_demo/`, que están en
`.gitignore`. La de M3 (`configs/m3/demo.yaml`) tarda unos 23 s en CPU. El notebook `00_sustentacion` corre una celda por
módulo y redirige la salida a una carpeta temporal. Las corridas completas son más largas: la de M3 con `base.yaml` tarda unos
145 s en CPU, y las 30 semillas del ajuste fino de M2 tardaron 3 877 s en una GPU RTX 3050 Ti (`results/data/m2/summary.json`).

<!-- pendiente: demo de M1 (AN-5) y de M2 (configs/m2/demo.yaml, José) con su tiempo medido en CPU. -->

`mkdocs build` imprime un aviso informativo de Material sobre MkDocs 2.0 que se silencia con `NO_MKDOCS_2_WARNING=1`.

### Semillas

La semilla efectiva de cada corrida es `base_seed + run_id` (`src/comun/seeds.py`). El código con numpy recibe su propio
`np.random.Generator` por corrida (`make_rng`) y está prohibido `np.random.seed` global; el código con PyTorch fija `torch` y
`random` con `fijar_semillas(seed)` y recibe el generador de numpy de esa misma semilla, de modo que todo lo aleatorio de una
corrida sale de un único número. Cada resultado documenta la semilla efectiva. La configuración final de cada red se entrena con
30 semillas (`base_seed + 0` a `base_seed + 29`, núcleo §6). La construcción de las series de M1 no usa números aleatorios: su
configuración (`configs/m1/datos.yaml`) no tiene `base_seed`. El resto de módulos declara su `base_seed` en su configuración:
2026 en M1 (`configs/m1/base.yaml`) y en M2 (`configs/m2/`), y 0 en M3 (`configs/m3/base.yaml`). Las particiones de M2 y M3
usan la semilla fija 2026, y sus huellas quedan en los archivos de `results/data/m2/particion/` y `results/data/m3/particion/`.

### Datos: qué va en el repositorio y cómo se reconstruyen

Los datos que usan los modelos van **en el repositorio** para que ningún experimento descargue nada. Los datos crudos de M1 no
se versionan (son pesados); su origen queda registrado en `data/fuentes.md` con URL, fecha, licencia, SHA-256 y tamaño:

| Qué | Dónde | ¿Versionado? |
|---|---|---|
| Series diarias de las 6 rutas, detalle por tipo de despacho y clase, marcas de anómalos, rutas, resumen, DIVIPOLA, conteo de registros | `data/processed/m1/` | Sí |
| Ficha, calidad y diccionario de M1 | `results/data/m1/eda/` | Sí |
| Descargas mensuales de las 6 rutas (36 archivos `AAAA-MM.parquet`) y metadatos de la fuente | `data/raw/m1/` | No (se reconstruyen) |
| 7 276 imágenes 224×224 de M2, su partición y su calidad (unos 114 MB) | `data/processed/m2/` | Sí |
| Usuarios, destinos e interacciones procesados de M3 | `data/processed/m3/` | Sí |
| Modelos entrenados (pesos de la semilla final de cada red y referencias) | `models/m2/`, `models/m3/` | Sí |
| Crudos de M2 (Mendeley) y de M3 (Kaggle) | `data/raw/m2/`, `data/raw/m3/` | No (se descargan con su SHA-256) |

Para reconstruir los datos desde la fuente hace falta red, y solo para ese paso: `scripts/descargar_m1.py`,
`scripts/descargar_m2.py` y `scripts/descargar_pesos_m2.py` (pesos preentrenados de ResNet-18) son el único código del proyecto
que usa internet. El crudo de M3 se descarga a mano desde Kaggle (`data/fuentes.md`). Para M1:

```bash
.venv\Scripts\python scripts/descargar_m1.py divipola
.venv\Scripts\python scripts/descargar_m1.py descargar --rutas 11001-76001,76001-11001,11001-15759,15759-11001,52001-52356,52356-52001 --desde 2021-01-01 --hasta 2023-12-31
.venv\Scripts\python scripts/descargar_m1.py contar --rutas 11001-76001,76001-11001,11001-15759,15759-11001,52001-52356,52356-52001 --desde 2021-01-01 --hasta 2023-12-31
.venv\Scripts\python run.py m1-datos --config configs/m1/datos.yaml    # sin red: arma las series
```

La descarga agrega en el servidor con SoQL (`group by`), nunca baja el conjunto completo, y se hace mes a mes y es reanudable
(`data/fuentes.md`). Además de `divipola`, `descargar` y `contar`, el script tiene el subcomando `ranking`, que reproduce la
muestra de 36 días con la que se escogieron las rutas. Cada consulta queda en un registro (`data/raw/m1/consultas_log.jsonl`) y los
SHA-256 de los archivos descargados quedan en `results/data/m1/eda/ficha.json` y `data/processed/m1/resumen_datos.json`.

Una advertencia honesta: el conjunto de datos.gov.co se sigue actualizando (`DA-2_fuentes_m1.md` §5), así que una descarga nueva podría
no dar los mismos bytes. Las cifras de este reporte corresponden a la consulta del 24 de noviembre de 2026; los SHA-256 permiten
comprobar si coinciden.

<!-- revisar: Daniel — confirma que reconstruir con una descarga nueva puede diferir (no se probó una segunda descarga). -->

### Integración continua

El repositorio tiene dos flujos de GitHub Actions (`.github/workflows/`):

- `ci.yml`, job `pruebas`, en cada pull request y en cada push a `main`: instala Python 3.12 y las dependencias fijadas, corre
  `pytest -q -m "not lento"` y, para la app, `npm ci`, `npm test` y `npm run build`. Es un check obligatorio para fusionar a `main`
  (`docs/MEMORIA.md`).
- `blog.yml`: cuando cambia `blog/` en `main`, construye este reporte con `mkdocs build --strict` y lo publica en GitHub Pages.

Las pruebas incluyen la del hook del reporte (`tests/test_blog.py`), que hace fallar el build si una figura o tabla no tiene
título o fuente, si no se cita en el texto, si una referencia cruzada no existe o si una cita no está en `references.bib`, y la
prueba de que los experimentos no usan la red (`tests/test_no_network.py`).

### Lo que falta por verificar

Al 30 de noviembre de 2026 todavía faltan cuatro cosas:

- Probar el clon limpio en una máquina distinta a la de desarrollo (JJ-11).
- Correr las redes de M1 y medir su demo (AN-4 y AN-5).
- Crear la demo de M2 en CPU (`configs/m2/demo.yaml`).
- Agregar el enlace al video promocional (DA-10).

`tests/test_no_network.py` comprueba que los comandos sin configuración no usan la red y no escriben en lo versionado.
