# JO-10 — prompt de la sesión principal a `implementador` (Sonnet), notebook 04 segunda vuelta, 2026-12-01

Origen: revisor-calidad (CAMBIOS: 1 bloqueante) y revisor-spec (APROBADO, 4 menores) sobre la parte 2 de JO-10.

## Prompt

Corrige el notebook de M2 (JO-10, parte 2). Rama `dev/jose`; no hagas commits ni push. Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. Español neutro.
Reglas de `alucinaciones/prompts/JO-10-implementador-3.md` siguen valiendo (no tocar `src/comun/`, `run.py`,
`configs/notebooks/`; nada inventado; cero lógica en el notebook). Archivos: `notebooks/04_m2.py` (+ `.ipynb` regenerado),
`src/m2_conduccion/notebook.py`, `tests/test_notebook_04.py`, y `src/m2_conduccion/demo.py` + `tests/test_demo_m2.py` solo
para el punto 2. Prueba primero.

### Bloqueante
1. El `.ipynb` pesa 4,1 MB (Grad-CAM 1,8 MB cada uno). Objetivo < 1 MB: reducir más (≈ 600 px) y/o guardar como JPEG calidad
   ~80 en `mostrar_figura`. Prueba que fije un tope de ancho/bytes por imagen devuelta (abriéndola con PIL) y otra (o una
   comprobación en el reporte) del tamaño final del `.ipynb`.

### No bloqueantes (aplícalos)
2. Ruta del resumen de la demo: que `demo.py` imprima una línea con marca fija (p. ej. `RESUMEN_DEMO=<ruta>`, definida como
   constante en `demo.py`) y que `_ruta_resumen_demo` la busque por prefijo importando esa constante. Pruebas: con la salida
   real generada por las funciones de `demo.py`, y con varias líneas candidatas (toma la última).
3. Quitar el `cfg` no usado del notebook o usarlo; una línea de comentario que explique por qué la ruta sale de la salida de
   `correr_demo` (carpeta temporal).
5. Red no ejecutada (`modelos.<red>.ejecutar=false`): rótulo correcto («no ejecutada en la demo»), no «no se recalcula». Prueba.
6. Aserciones que no pueden fallar en `tests/test_notebook_04.py` (≈ l.132, 187, 196): reescribirlas para que puedan fallar
   (`orden_clases` del nivel superior del JSON; una sola forma exacta; ancho con PIL). Opcional: `ast` para los imports.
7. Prueba parametrizada: cada función que lee un JSON, si falta el archivo, devuelve tabla vacía y avisa (como promete el
   docstring).
8. `tabla_modelos` y `matriz_confusion` con modelo ausente: avisar y seguir, sin `KeyError`. Prueba.
9. Renombrar `f3`; quitar el `lambda` con `noqa` de las pruebas si es fácil.
- revisor-spec M1: una línea en el markdown inicial que diga que las secciones 2, 5 y 6 de la plantilla común están en el blog
  06 (verifica que el blog 06 las tenga; si no, dilo en el reporte y no lo afirmes).
- revisor-spec M3: aclarar en la celda de la matriz de confusión que es del modelo final (semilla 0) y que la tabla de modelos
  es la media de 30 semillas.

### Aceptación
- `pytest tests/test_notebook_04.py tests/test_demo_m2.py tests/test_no_network.py` en verde.
- `.ipynb` regenerado, ejecutado sin errores, < 1 MB, tiempo < 120 s.
- `git status` solo con tus archivos.

Reporte: cambios por punto, tamaño final, tiempo, pruebas.
