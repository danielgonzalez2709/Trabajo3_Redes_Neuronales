# JO-8 — prompt de la sesión principal a `implementador` (Sonnet), ronda 2, 2026-11-30

Mensaje de José: «dale, aplicalas» (aplica los hallazgos 1, 2, 3, 4, 6, 9, 11 y 12 de revisor-calidad; el resto queda pendiente).

## Prompt

Aplica SOLO estos hallazgos de revisor-calidad a JO-8 (M2; rama `dev/jose`, cambios sin commit; no hagas commits). Idioma:
español neutro y profesional. Lee `CLAUDE.md` y `docs/spec/partes/jose.md` §3.4 (D1, D8–D12). Prueba primero cuando el
hallazgo cambie comportamiento (1 y 2).

1. `src/m2_conduccion/alertas.py` ~l.250, `_fila`: si ningún umbral coincide (`np.isclose(...).any()` falso), lanzar
   `ValueError` en vez de devolver la fila 0. Prueba que lo demuestre.
2. `alertas.py` ~l.296-298 (guarda D10): además de comparar `mejor_modelo`, comprobar que el argmax de
   `medias_validacion_f1_macro` del `resumen.json` de interpretabilidad es `modelo.nombre`; fallar si falta la clave. Prueba.
3. `tests/test_alertas_m2.py` ~l.281-295, `test_la_prueba_no_participa_en_la_eleccion_segun_las_salidas`: quitar las
   aserciones tautológicas (constantes que escribe el propio código, y el `or` redundante de la l.286); si no queda una
   comprobación real, eliminar la prueba.
4. `tests/test_alertas_m2.py` ~l.368-380: usar `interpretabilidad.medias_validacion` con `configs/m2/interpretabilidad.yaml`
   en lugar de reimplementar el criterio.
6. `alertas.py`: quitar el import sin uso `cfg_mod` (l.30), el parámetro sin uso `cfg_m` de `_resumen` (l.255 y su llamada
   l.329) y la clave `"costos"` que devuelve `politica` (l.152) si nadie la lee (compruébalo con rg).
9. `tests/test_alertas_m2.py` ~l.135-137: separar el caso de sensibilidad 0/0 del de especificidad; nombres y comentarios que
   digan exactamente lo que prueban.
11. `configs/m2/alertas.yaml` l.40: cambiar `[PROPUESTO]` por `[DECIDIDO, José, 30-nov, D12(b)]`. En
   `tests/test_interpretabilidad_m2.py` ~l.350-363 (`_cfg_criterio`): quitar la clave `"summary"` que el código ya no lee y lo
   que la borra en ~l.382, salvo que la prueba la use a propósito para demostrar que no se lee (en ese caso, renómbrala y
   coméntalo con claridad).
12. `alertas.py` ~l.130: quitar el `+ 1e-12` absoluto del empate; queda solo la tolerancia relativa de D12(a) (1e-9). Verifica
   que con costos 0 el empate sigue funcionando (prueba si no existe).

Después: volver a correr `.venv/bin/python run.py m2 --config configs/m2/alertas.yaml` y confirmar que `results/data/m2/alertas/`
solo cambia en tiempos (umbrales y cifras iguales: c=5 → 0,20; c=1 → 0,84; c=2 → 0,65; c=10 → 0,05). Luego
`.venv/bin/python -m pytest tests/test_alertas_m2.py tests/test_interpretabilidad_m2.py -q` en verde. No toques nada más.
Entrega breve: qué cambió por hallazgo, salida de pytest y si cambió alguna cifra.
