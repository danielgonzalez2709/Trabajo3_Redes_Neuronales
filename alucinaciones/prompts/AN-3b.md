# AN-3b — prompt literal del orquestador al `implementador-experto` (mismo agente de AN-3a), 2026-11-29

Correcciones tras las cuatro revisiones de AN-3. Mismas reglas que AN-3a (sin commits ni push, sin suite completa, sin tocar otros archivos;
las pruebas primero). El `auditor-fugas` agregó la sección 6 de `tests/test_fuga_m1.py`: no la cambies.

1. **Hilos (R10; auditor, el más importante).** El resultado depende de `torch.get_num_threads()` (GRU: mejor_epoca 23 con 1 y 4 hilos, 33 con 8; LSTM
   de 2 capas distinta con 1 y 4). Nueva clave `hilos: 1` en `base.yaml` (entero >= 1, validada); se fija con `torch.set_num_threads` al entrenar Y al
   pronosticar, en un solo sitio con nombre, y se anota en `validacion_<modelo>.json` (`evidencia`: hilos y versión de torch) y en la curva. Prueba: con
   1 y con 8 hilos puestos antes por fuera, `RedM1` y `curva_de_aprendizaje` dan lo mismo (GRU y LSTM de 2 capas, pocas épocas). Corrige el docstring de
   `RedM1` y del módulo: «bit a bit en la misma máquina y versión de torch, con el mismo `hilos`»; no afirmes nada entre máquinas. Mide el tiempo con
   1 hilo frente a 4 (MLP y GRU por defecto).
2. **Partición.** `_exigir_una_particion` compara la partición recibida con `ev.construir_particion(cfg)` completa. `main` exige además que sea la de
   `configs/m1/evaluacion.yaml` (la única oficial), con error que diga qué campo difiere y que AN-3 no admite `--set` de fechas. Pruebas: las cuatro claves
   coordinadas del auditor (`datos.fin_entrenamiento=2023-12-01`, `datos.fin_busqueda=2023-06-30`, `particion.validacion.ultimo_origen=2023-11-01`,
   `particion.prueba.n_origenes=1`), `inicio_entrenamiento=2021-01-01` y `paso_dias=1` se rechazan ANTES de entrenar y sin escribir nada.
3. **Fecha sin comillas en `--set`** (YAML la vuelve `date`; TypeError tras escribir archivos a medias): valida antes y escribe los tres archivos al final,
   cuando los tres están listos.
4. **Estandarización**: `std() or 1.0` no cubre la escala constante (9e-16 por redondeo). Umbral con nombre y prueba (serie constante → desviación 1 y
   log-escala estandarizada 0).
5. **Generador de lotes**: deriva su semilla de la principal para que no sea el mismo flujo que el RNG global (constante con nombre, documentada).
6. **Docstrings** (verificador): `dispersion_inicial` debe decir que la media debe ser la misma TODOS los días (m² sustituye a μ²), que con estacionalidad
   semanal k₀ → k/(1 + CV²) y que θ es aprendible pero con lr 1e-3 casi no se mueve (|k − k₀| ≤ 1,1 en 24 épocas, medido por el verificador); que con
   autocorrelación a 7 días es una dispersión condicional a ~7 días. Cita la evidencia `alucinaciones/evidencias/AN-3/mat_02_k0.txt`. `perdida_total`:
   cada OBSERVACIÓN pesa 1/e, rutas comparables (no «pesan igual»). Docstring del módulo: k inicial = k₀ + EPSILON_TASA. Docstring de `ventanas.py`: qué
   prueba descarta las vacaciones no fijadas en TRAIN (la del auditor) y cuál compara con la referencia.
7. **Calidad**: tipos en `_real`, `_entero_desde`, `anotar`; mensajes con «cómo arreglarlo» en `softplus_inversa` y origen < fin; reglas de validación con
   funciones con nombre en vez de lambdas anidadas; `_respaldo`, `_historia` y `_tabla` declarados en `__init__`; compuertas 3 y 4 como constantes con
   nombre; `municipio_de_ruta` con docstring y error; `ParadaTemprana.registrar` con un nombre que diga que decide parar; `_cli` con nombres claros; docstring
   de una línea en los ayudantes; `_sha256` documentado como ayuda de `main`; comentario en `base.yaml` de que paciencia 0 equivale a 1; prueba de
   gradiente con 3 índices por tensor; la prueba de paciencia 0 con igualdad exacta.
NO cambies el `weight_decay` sobre θ: está pendiente de Andrés.

Entrega: qué cambió por punto, salida real de las pruebas de M1 de esta tarea (ventanas, redes, fuga) con tiempos, métricas de validación de MLP y GRU
por defecto con `hilos: 1` (carpeta temporal) y cualquier afirmación anterior tuya que haya resultado falsa. Los docstrings no deben afirmar nada que no
esté probado.
