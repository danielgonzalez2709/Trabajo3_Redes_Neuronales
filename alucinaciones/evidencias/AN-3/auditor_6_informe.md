# AN-3, segunda vuelta del auditor-fugas (2026-11-29)

**Veredicto: SIN FUGA y nada bloquea.** La prueba de R9 es válida como evidencia, pero frágil.

**Corrección:** en un resumen anterior dije «12 de 14» `--set` rechazados. Al recontar la salida son **13 de 15**.

**Alcance:** corrí 23 casos de `test_fuga_m1.py` (23 passed), no las suites completas sobre el código sin mutar. Solo agregué archivos
`auditor_6_*`, sin commits.

## 1. ¿Cerrados los hallazgos?

| Hallazgo | Evidencia | Veredicto |
|---|---|---|
| 12 `--set` hostiles | 13 de 15 rechazados sin entrenar ni escribir, incluidas las 4 claves coordinadas. Los 2 que corren (`'30-09-2022'`, `paso_dias=7.9`) dan la partición oficial | Cerrado |
| 14 Partición ajena a la config | Rechazada; el error dice qué campo difiere | Cerrado |
| 15 Fecha sin comillas | Rechazada antes de entrenar, 0 archivos | Cerrado |
| 17 Hilos | Idéntico bit a bit (tabla siguiente) | Cerrado en esta máquina, CPU |
| Semilla de lotes | Revisada leyendo el código y su prueba, sin correrla | Cerrado |

`main` completo, config por defecto, tope de 60 épocas, `hilos: 1`:

| Red | 1, 4 y 8 hilos por fuera | Época | MASE val. | Pesos |
|---|---|---|---|---|
| MLP | idéntico | 11 | 1,100348 | `566673969f52` |
| GRU (1 capa, 32) | idéntico | 23 | 1,072130 | `5dc2dd767f8b` |
| LSTM (2 capas, 32) | idéntico | 18 | 1,086889 | `d8b7eef5310a` |

- Son 4 corridas por red; coinciden pesos, curva y todos los decimales de la MASE. Es validación, por tanto optimista.
- Con `OMP_NUM_THREADS=8` torch usó 4; el 8 real es la corrida con `set_num_threads(8)`.
- La época de la MLP pasó de 24 a 11 desde la primera vuelta. Coincide con el nuevo orden de lotes, pero no aislé la causa.

Residuos no bloqueantes:
- Por API, la curva acepta config y partición movidas juntas (fin 2023-06-30, n_val 750).
- `--set datos.diaria` admite otra serie; solo la delata su SHA-256.
- `--set hilos=8` corre y queda anotado.

Respaldo: `auditor_6_set_y_hilos.py` → `auditor_6_salida_set_y_hilos.txt`; tabla: `auditor_6_tabla_hilos.py` → `auditor_6_salida_hilos.txt`.

## 2. `hilos_fijos`

- En un `main` con 5 hilos por fuera, todo entrenamiento, validación y pronóstico usó 1, y al final el proceso volvió a 5.
- Fuera queda solo el `forward` de `arquitectura()`, que mira formas: inocuo.
- Por API, `perdida_de`, `Entrenador.epoca` y `_preparar_entrenador` llamados directamente usan los hilos de fuera.
- Dos hilos de Python con valores distintos no se pisaron (un solo ensayo). Aun así, `n_jobs=1` en Optuna: el RNG es global.

Respaldo: `auditor_6_set_y_hilos.py` → `auditor_6_salida_set_y_hilos.txt` (secciones C y D).

## 3. R9 y `lr` 0,03 → 0,01

- **Válida:** es un control positivo. Alterar el futuro cambia la época elegida (4 → 2, semilla 2026) y la red honesta con la misma
  config no cambia.
- **Motivo del cambio, confirmado:** con lr 0,03, la semilla 2026 elige la misma época en `aleatoria` (3 y 3).
- **Frágil:** la época es discreta y la config se ajustó a una semilla. Si falla será una falsa alarma, no una fuga escondida.

| Config | 5 semillas, `por_mil` / `aleatoria` | 20 semillas, `por_mil` / `aleatoria` |
|---|---|---|
| lr 0,01, 4 épocas (**actual**) | 4/5, 4/5 | **15/20, 15/20** |
| lr 0,03, 4 épocas (anterior) | 5/5, 4/5 | no medido |
| lr 0,01, 8 épocas | 5/5, 5/5 | 17/20, 18/20 |
| lr 0,03, 25 épocas | 5/5, 5/5 | 19/20, 20/20 |

**Propuesta robusta (no editada):**
1. Afirmación principal: alterar el futuro cambia `perdida_val` y deja igual `perdida_train` en la primera época, la única que
   comparé. Se cumplió en 100/100 casos (5 configs × 5 semillas × 4 perturbaciones).
2. Tramposa discreta: exigir que al menos 1 de las semillas 2026–2030 elija otra época. Con 15/20 por semilla, y suponiéndolas
   independientes, fallaría ~0,1 % de las veces.
3. Opcional: una tramposa continua (mueve `media_log_escala` con `perdida_val[0]`), detectada en 10/10. Subir a 25 épocas también
   ayuda, pero cuesta 3,62 s frente a 0,83 s por curva (máquina cargada).

Respaldo: `auditor_6_r9.py` → `auditor_6_salida_r9.txt`; `auditor_6_r9_20semillas.py` → `auditor_6_salida_r9_20semillas.txt` (la
config 0,03:25 se agregó en una segunda corrida, porque un límite de tiempo cortó la primera).

## 4. Mutaciones: mueren las cuatro

En `test_fuga` filtré solo las pruebas directas de 21, 33 y 36.

| Mutante | ventanas | redes | fuga (directas) |
|---|---|---|---|
| 12 respaldo al entrenar | FALLA | ok | ok (no le corresponde) |
| 21 `conocible_desde` contra el último origen | ok | ok | **FALLA** |
| 33 caché global (reajustada a `with hilos_fijos`) | ok | FALLA (lateral) | **FALLA** |
| 36 se adapta en cada origen (D2) | ok | FALLA (lateral) | **FALLA** |

Respaldo: `auditor_6_mutaciones.py` → `auditor_6_salida_mutaciones.txt`.

## Candidatos a hallazgo

Ninguno nuevo. Los dos anteriores siguen y sus docstrings ya están corregidos. Falta confirmar quién escribió la afirmación original
de «bit a bit» (`alucinaciones/prompts/AN-3.md:79`).

## Para AN-4 y AN-5 (además de la lista de la primera vuelta)

- `particion_oficial(cfg)` al inicio.
- Comparar los SHA-256 de datos.
- El mismo `hilos` en todo y `n_jobs=1`.
- Entrenar y pronosticar solo por `ajustar`, `curva_de_aprendizaje` y `pronosticar`.

Los scripts se lanzan desde la raíz con `.venv/bin/python`.
