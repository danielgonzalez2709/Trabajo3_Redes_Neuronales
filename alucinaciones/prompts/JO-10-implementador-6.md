# JO-10 — prompt de la sesión principal a `implementador` (Sonnet), figuras comunes segunda vuelta, 2026-12-01

Origen: revisor-spec (APROBADO con 1 bloqueante menor: nombre del conjunto inventado) y revisor-calidad (CAMBIOS, 6
recomendados) sobre la parte 3 de JO-10.

## Prompt

Corrige las figuras comunes de M2 (JO-10, parte 3). Rama `dev/jose`; no hagas commits ni push. Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. Español neutro.
Reglas de `alucinaciones/prompts/JO-10-implementador-5.md` siguen valiendo. Archivos: `src/viz/figs_m2.py`,
`tests/test_figuras_modelos_m2.py` y las 6 PNG nuevas (regéneralas con `.venv/bin/python -m src.viz.figs_m2`). Prueba primero.

### Bloqueante
1. `PIE_FUENTE` (`figs_m2.py:~275`) dice «Driver Distraction (Mendeley)», nombre que no sale de ninguna fuente. Leer el nombre
   del conjunto de `results/data/m2/eda/ficha.json` (campo `fuente`: «Multi-Class Driver Behavior Image Dataset (Mendeley Data),
   versión 1») en vez de escribirlo a mano. Prueba que lo fije contra la ficha.

### Recomendados (aplícalos)
2. Nombres legibles en las cajas de arquitectura (p. ej. «layer1 (2 bloques residuales)», «GAP», «Dropout», «Lineal») y
   en el pie de hiperparámetros (rótulos en español: «factor de lr de la cabeza», «decaimiento de pesos»…). Los textos salen de
   un diccionario de rótulos; no inventes datos (si un dato no está en el JSON, no lo pongas).
3. Búsqueda: que la estrella del mejor ensayo no tape el punto (p. ej. contorno sin relleno o desplazada en z) y eje x desde 1;
   unificar la numeración de ensayos entre CNN y ajuste fino (verifica de qué base es `numero` en los JSON); extraer
   `_puntos_ensayos(ax, x, y, color, etiqueta)`.
4. Unificar `NOMBRES_CORTOS` con `NOMBRES_RED`/`_nombre_red` (agregar «logistica»).
5. Quitar `file=sys.stdout` e `import sys` si queda sin uso, la constante `paso = 1.0`; comentar `COLOR_RONDA`; renombrar
   `COMANDO_JO56` a `COMANDO_SEMILLAS_Y_BUSQUEDA`.
6. `figura_curvas`: un bucle para formatear ambos ejes.
7. `agrupar_capas`: separar `_clave_grupo(nombre)` de la acumulación; pruebas con lista vacía y nombre desconocido.
8. Pruebas: fixtures sintéticos mínimos (en `tmp_path`) para casos borde: una sola semilla (sin NaN en la figura; muestra la
   desviación como no disponible), curvas de 1 época, `paciencia` ausente, logística ausente. Sustituir `147968` por un cálculo
   desde las capas; `len(...)` en vez de `.__len__()`; la prueba de `generar` debe llamar a `generar(...)` con carpetas
   redirigidas a `tmp_path` y comprobar que salen las seis; cambiar `"5" in texto` por una aserción exacta. La prueba que exige
   las PNG en el repo está bien (se versionarán en el commit).

### Aceptación
- `pytest tests/test_figuras_modelos_m2.py tests/test_no_network.py tests/test_fuga_m2.py` en verde.
- 6 PNG regeneradas; ninguna otra PNG versionada cambia (`git status`).
- Mira tú mismo cada PNG (Read) y confirma que no hay texto cortado ni superpuesto.

Reporte: cambios por punto, pruebas, y lo no aplicado con su porqué.
