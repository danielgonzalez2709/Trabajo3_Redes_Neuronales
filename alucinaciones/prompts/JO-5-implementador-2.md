# JO-5 — 2.º prompt literal de la sesión principal (Opus 5.5) al implementador (Sonnet), 2026-11-29

Correcciones de JO-5 tras revisor-spec (APROBADO con observaciones) y revisor-calidad (NO APROBADO). Misma rama `dev/jose`,
mismo contrato (`jose.md` §3.3, D1–D9 de JO-5). Prueba primero en cada punto; commits convencionales sin atribución; sin push.
Novedad del contrato: el rango de `factor_lr_cabeza` log [1, 10] ya es DECIDIDO (José; ya está en la config, no lo toques).

Aplica (las referencias `archivo:línea` son del commit 0ad3fc1):
1. BLOCKER demo < 2 min en CPU: añade `entrada.max_por_clase` (null por defecto = todas) que submuestrea train y validación de
   forma determinista con semilla de la config, ANTES de cargar las imágenes; documenta en los comentarios de ambas configs
   la orden de demo en CPU (submuestreo + 1–2 ensayos + 1–2 épocas, salidas y `salida.config_destino` redirigidos a
   `results/data/m2_demo/`) y mídela de verdad en CPU (`device=cpu`) para ambas familias: debe bajar de 2 min cada una. El
   submuestreo nunca se usa en la búsqueda real (null en lo versionado; una prueba lo vigila).
2. CRITICAL `sha256_imagenes` (busqueda.py:110-111): medir la huella de las imágenes que realmente se cargan (train y
   validación, sin abrir prueba), reutilizando `duplicados.huella_imagenes` o lo que use `referencia.py:229-232`, y
   registrarla como `sha256_imagenes_train_validacion`; conserva `sha256_imagenes` de `procesado.json` rotulado como
   declarado. Cambia la prueba `test_redes_m2.py:481-493` en consecuencia.
3. Validar las marcas de la config al inicio de `main` y escribir la config al final, tras los JSON (busqueda.py:199-224);
   la docstring debe decir la verdad.
4. Restaurar también `cudnn.deterministic` y `cudnn.benchmark` al terminar `main` (busqueda.py:193-194) y probarlo.
5. Duplicación: una sola función compartida para la evidencia/huellas (busqueda.py:101-117 frente a referencia.py:220-235) y
   para la lectura de imágenes (entrenamiento.py:48-55 frente a eda.py:931-940), sin romper las pruebas de JO-2/JO-4.
6. Importar `sha256_archivo` desde `datos` y borrar la re-exportación con `noqa` (entrenamiento.py:28).
7. Legibilidad: sin walrus en busqueda.py:97; bucle explícito y argumentos con nombre en entrenamiento.py:78-89; nombres
   claros en busqueda.py:130-131; `import yaml` arriba.
8. `validar_espacio` comprueba que `lr` sea un dict con una entrada por cada optimizador del espacio (error claro).
9. Pruebas: test_redes_m2.py:250-255 debe comparar `hpo_ensayos.json` con y sin los archivos de prueba (ensayos y mejor
   iguales, ignorando tiempos); borrar la comparación de tiempos de :442; valor fijo esperado en :439; sin lambda en :473.
10. Pruebas nuevas: tras entrenar, las capas congeladas de la ResNet no cambian ni pesos ni estadísticas de BatchNorm; lote
    de 1 omitido; clase ausente en train; tamaño de imagen distinto; marcas ausentes; errores de `validar_espacio`.
11. Probabilidad del volteo a la config (`aumentos.<nivel>.prob_volteo: 0.5`), sin valores fijos en `aumentos.py`.
12. Para JO-6: `entrenar` devuelve también el `state_dict` de la mejor época (copia en CPU) y una opción para restaurarlo al
    final; la búsqueda no lo guarda en disco. Prueba que los pesos restaurados reproducen el F1 de validación de la mejor época.
13. Menores: renombrar `en_borde` de la búsqueda (p. ej. `posicion_en_borde`, choca con `referencia.py:146`); acumular la
    pérdida como tensor y convertir una vez por época (entrenamiento.py:176); helper `amp_activo(cfg, dispositivo)` para los 3
    sitios; quitar `Imagenes.clases` si nadie lo lee. NO quites `n_configuraciones_busqueda` (lo exige el núcleo §5.9).

Al final: `.venv/Scripts/python -m pytest -q tests/test_redes_m2.py tests/test_referencia_m2.py tests/test_eda_m2.py` (o
los nombres reales de las pruebas de M2) y la suite completa; di cuántas pruebas de JO-5 pasan (contando bien los casos
parametrizados) y si los 3 fallos ajenos (`test_eda_m1`, 2 de `test_export_m3`) siguen y si ya fallaban en el commit 9f76425
(compruébalo con `git stash`/`git worktree`, sin perder cambios; si `test_export_m3` vuelve a modificar
`app/public/model/m3/*.json`, restáuralos con `git checkout`). Reporta tiempos de la demo en CPU y cualquier supuesto.
