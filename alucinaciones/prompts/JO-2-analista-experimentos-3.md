# JO-2 (fase B, corrección) — mensaje de la sesión principal al analista-experimentos

Bloqueante: `results/data/m2/eda/hipotesis.json` lo escribiste con un script fuera de `src/` y `m2-eda` no lo regenera. Eso
viola el núcleo §0.7 («Toda cifra del blog sale de un archivo de `results/` o `data/processed/` y se regenera con un comando»).

Corrige:
1. Mueve la construcción de `hipotesis.json` a `src/m2_conduccion/eda.py` para que `python run.py m2-eda --config
   configs/m2/eda.yaml` la escriba al final (con `escribir_hipotesis` de `src/comun/eda.py`). Los textos fijos de cada hipótesis
   (enunciado, justificación, evidencia esperada) pueden vivir en el código o en la config; **toda cifra** de `resultado` y
   `evidencia` se arma a partir de los resultados calculados en esa misma corrida, nunca escrita a mano.
2. Si falta la revisión humana completa, las hipótesis que dependen de los cruces se escriben igual pero con el resultado
   marcado como no disponible (o lo que resulte coherente con el resto del código); decide y explícalo.
3. Pruebas primero en `tests/test_eda_m2.py`: `m2-eda` escribe `hipotesis.json`, es válido, todas `pendiente`, cada
   `figura_o_tabla` existe, y una cifra de una hipótesis cambia si cambia el resultado del que sale (con datos sintéticos).
4. Borra el script suelto si quedó en el repo. Verifica que el `hipotesis.json` regenerado tenga el mismo contenido sustantivo
   que el actual (reporta cualquier diferencia).
5. Deja el contraste post hoc safe_driving × bus como está, declarado post hoc.

Mismas reglas que antes: sin commits, sin tocar `src/comun/`, `run.py`, el núcleo ni otros módulos; determinista; suite de M2 +
`test_cli` en verde. Reporte corto.
