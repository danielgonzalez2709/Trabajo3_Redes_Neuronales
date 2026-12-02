# JJ-11 — Clon limpio en otra máquina

**Responsable:** Juan José González · **Fecha:** 1-dic-2026 · **Commit auditado:** `76402a7` (`main`, merge del PR #44)

Simulamos lo que hará el profesor: clonar el repositorio por primera vez en una máquina distinta a las de desarrollo,
crear un entorno nuevo y seguir el README. Seguimos el checklist del agente `auditor-reproducibilidad` (núcleo §7.1).
Solo reportamos lo que se ejecutó de verdad.

## Máquina

| Elemento | Valor |
| --- | --- |
| Sistema operativo | Ubuntu 24.04.5 LTS (Linux; las máquinas de desarrollo del equipo son Windows) |
| CPU | Intel Xeon @ 2,30 GHz, **2 núcleos**, sin GPU (`torch.cuda.is_available() = False`) |
| Python | 3.12.3, entorno nuevo `.venv` |
| PyTorch | 2.15.0 (versión fijada en `requirements.txt`) |
| Node | 22.23.5 |
| Red | Los experimentos se corrieron **sin internet**, con `unshare -n` (proceso sin interfaz de red) |

## Resultado por requisito

| # | Requisito | Resultado | Evidencia (comando y salida) |
| --- | --- | --- | --- |
| 1 | Clon nuevo + `pip install -r requirements.txt` | ✅ | `git clone` en una carpeta vacía; `python3.12 -m venv .venv`; `pip install torch==2.15.0` y `pip install -r requirements.txt` → sin errores; `pip check` → «No broken requirements found». |
| 2 | Pruebas de Python | ✅ con 2 avisos esperados | `pytest -q -m "not lento"` (el comando de la CI): todo pasa. `pytest -q` completo: **4090 passed, 28 skipped, 2 failed** en 13 min 13 s. Las 2 fallas son pruebas `lento` de M3 que el propio archivo documenta como válidas solo en la máquina que exporta (Windows). Ver «Diferencias entre sistemas operativos». |
| 3 | Demo M1 en CPU (< 2 min) | ✅ 38,7 s | `run.py m1 --config configs/m1/demo.yaml`, sin red. |
| 3 | Demo M2 en CPU (< 2 min) | ✅ 56,6 s | `run.py m2 --config configs/m2/demo.yaml`, sin red. |
| 3 | Demo M3 en CPU (< 2 min) | ✅ 10,0 s | `run.py m3 --config configs/m3/demo.yaml`, sin red. |
| 4 | Los experimentos no usan internet | ✅ | Las tres demos, `figures`, `notebooks` y el M3 completo terminaron con código 0 dentro de `unshare -n`. |
| 5 | Misma semilla → mismas métricas | ✅ | Dos corridas de la demo de M3: `summary.json` idéntico, quitando los campos de tiempo. |
| 5 | Cambiar un parámetro con `--set` sin tocar código | ✅ | `run.py m3 --config configs/m3/demo.yaml --set perdida.tipo=bpr` → la config efectiva muestra `tipo: bpr` y la demo termina en 8,4 s. |
| 6 | `run.py figures` regenera las figuras sin reentrenar | ✅ 24 s | 51 PNG regenerados. El contenido es el mismo; algunos cambian unos píxeles de tamaño por las fuentes de Linux (ver abajo). |
| 6 | `mkdocs build --strict` | ✅ | `mkdocs build --strict -f blog/mkdocs.yml` → código 0, sin advertencias. |
| 6 | App: `npm --prefix app ci` y `run dev` | ✅ | `npm ci` → 0 vulnerabilidades; `npm test` → **11 archivos, 201 pruebas pasan**; `npm run build` → sitio estático en 9 s; `npm run dev` → `/`, `/demanda`, `/conduccion` y `/recomendacion` responden 200. Los cuatro módulos sirven modelos reales (ningún archivo con `"juguete": true`). |
| — | `run.py notebooks` (los 6 notebooks en modo demo) | ✅ 230,6 s | Sin red: 00 (102,9 s), 01 (20,7 s), 02 (38,7 s), 03 (3,8 s), 04 (54,6 s), 05 (9,9 s). |
| — | `run.py export` | ✅ 5,9 s | Solo cambian las coordenadas t-SNE de M3 (ver abajo). |
| — | M3 completo desde cero (EDA + 30 semillas × 4 modelos + negocio) | ✅ 72 s | `run.py m3-eda` y luego `run.py m3 --config configs/m3/base.yaml`, sin red. **Todas las métricas de exactitud son idénticas a las versionadas** (NDCG, Recall y Precision de los 4 modelos, a 16 decimales). `eda/hipotesis.json` queda byte a byte igual al versionado. |

## Diferencias entre sistemas operativos (esperadas y documentadas)

Los resultados versionados se produjeron en Windows. En Linux, PyTorch, t-SNE y las fuentes de matplotlib pueden diferir
en los últimos bits. Lo medimos para saber si alguna conclusión cambia:

| Qué | Diferencia medida | ¿Cambia alguna conclusión? |
| --- | --- | --- |
| Pesos de `red.pt` al reentrenar la semilla 0 | máx. \|Δ\| = 6,2 × 10⁻⁷, con pesos de hasta 0,45 (último bit de float32) | No. Es la causa de la falla de `test_fuga_red_pt_se_reproduce_con_train_y_validacion_e_ignora_prueba`, que exige igualdad exacta y está marcada `lento` justamente por esto. |
| Coordenadas t-SNE del mapa 2D (`destinos.json`, `embeddings_2d.json`) | hasta 28,9 unidades | No. Los embeddings, sesgos y puntajes son idénticos; t-SNE solo cambia la ubicación en el dibujo. Ya estaba documentado en `src/m3_recomendacion/README.md`. Es la falla de `test_fuga_los_archivos_versionados_son_los_de_una_exportacion_nueva`. |
| M3 completo: métricas de exactitud | 0 (idénticas) | No. |
| M3 completo: concentración (Gini/HHI) | En 2 de 30 semillas de la red (7 y 11), un empate en el top-K se rompe distinto: HHI cambia en el 4.º decimal (máx. 1,5 × 10⁻⁴). La media de 30 semillas en `summary.json` cambia como máximo 4,9 × 10⁻⁶. | No. |
| Negocio de M3 (campaña, concentración, usuarios nuevos, cinco usuarios) | máx. 5,5 × 10⁻⁵ (cuotas de concentración); puntajes al sexto decimal | No. |
| Figuras PNG | tamaño de algunas figuras ±100 px por las fuentes del sistema; mismas curvas y datos (revisado visualmente) | No. |

## Hallazgos para corregir (no bloquean la entrega)

1. **README desactualizado** (responsable del README: Daniel):
   - Línea 10: el blog dice «(en construcción)».
   - Línea 11: la app dice «por ahora con datos de juguete», pero la app publicada en Vercel ya sirve los modelos reales (`perfil_nuevo.json` de M3 tiene `"juguete": false`).
   - Línea 12: «Video promocional: pendiente».
   - Línea 65: dice que los comandos responden «pendiente».
   - Línea 85: dice que la app «ya levanta con datos de juguete» y que el blog «llega después».
   - Líneas 101–102: «Mientras llegan los modelos reales…».
2. **Comando de pruebas del README.** `pytest -q` incluye las pruebas `lento`, y dos de ellas solo pasan en la máquina que exportó (Windows). Para alguien que clona en otro sistema sería más claro `pytest -q -m "not lento"`, igual que en la CI, con una nota sobre las `lento`.
3. **`npm run dev` modifica un archivo versionado.** Next.js reescribe `app/next-env.d.ts` (`./.next/types` → `./.next/dev/types`), y `git status` lo muestra como modificado. Es inofensivo; se puede ignorar o descartar.
4. **`run.py m3-datos` necesita los CSV crudos de Kaggle.** No están en el repositorio, por la licencia. El error lo dice claramente y remite a `data/fuentes.md §M3`. Los datos procesados sí están versionados, así que todos los experimentos corren sin descargarlos.
5. **Orden en M3.** `run.py m3-eda` deja H-M3-7..9 en «pendiente» hasta volver a correr el negocio. Está avisado en `src/m3_recomendacion/README.md`, y al correr `run.py m3 --config configs/m3/base.yaml` el archivo vuelve a quedar idéntico al versionado (verificado).

## Desviación del procedimiento

El README indica instalar PyTorch desde el índice de CPU (`--index-url https://download.pytorch.org/whl/cpu`). En la
máquina de prueba ese dominio está bloqueado, así que instalamos la misma versión (`torch==2.15.0`) desde PyPI. La
máquina no tiene GPU, de modo que todo corrió en CPU igual que con la rueda de CPU.

## Conclusión

El repositorio se reproduce en una máquina nueva siguiendo el README:
- Instala sin errores y las demos de M1, M2 y M3 corren en CPU y sin internet en menos de 1 minuto cada una.
- El blog compila en modo estricto, la app se instala, pasa sus 201 pruebas y levanta con un comando.
- El M3 completo, reentrenado desde cero, da exactamente las mismas métricas de exactitud que las reportadas.

Las únicas diferencias son de último bit entre Windows y Linux, y ninguna cambia una conclusión del reporte.
