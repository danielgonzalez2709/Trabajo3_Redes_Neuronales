# AN-3 — prompt literal al `documentador` (Haiku), 2026-11-29

Actualiza SOLO `docs/MEMORIA.md` al cerrar AN-3 (Andrés). Cambio MÍNIMO con Edit: no reformules, no reordenes ni reajustes líneas que no sean las
indicadas; no se puede perder ningún dato de otros integrantes; el archivo debe quedar en <= 150 líneas (`wc -l`; hoy tiene 150, así que cada línea
nueva exige alargar una existente de Andrés en vez de agregar otra). Hechos (no inventes otros):
1. Estado, línea «M1 (Andrés): AN-1 ✅ …»: agrega al final de ese punto «AN-3 ✅ (`ventanas.py`, `redes.py`, guía `README_redes.md`): MASE de validación GRU 1,067 y
   MLP 1,102 (optimista) frente a regresión 1,221 e ingenuo 1,368; P90 de 11001-15759 ≈ 0,50.»
2. Decisiones, línea «M1 [DECIDIDO, Andrés, 28–29-nov …]»: agrega «Redes: R1–R12 y B1–B8 (`andres.md` §3.3): modelo global con embedding, k₀ por ruta desde
   train y sin weight decay, parada temprana fuera de `ajustar()`, `hilos: 1`.»
3. Avisos, línea «M1 (Andrés → Camila)…»: agrega «AN-4: `n_jobs=1` y `particion_oficial`. Daniel/Juan José: la suite reescribe `app/public/model/m3/*.json` (`test_no_network` corre
   `export` sin redirigir).» y quita de esa línea «AN-3: cada red en `FABRICAS` de `test_fuga_m1.py`.» (ya hecho).
4. Pendientes, punto de Andrés: agrega «confirmar candidatos de AN-3; AN-4 (búsqueda) y AN-5».
5. Cacería, «Candidatos de M1»: agrega «AN-3 (Código: «bit a bit en CPU»; 3 menores)».
6. Bitácora: en la línea de Andrés del 2026-11-29 agrega «; AN-3 ✅ (redes y pruebas contra fuga)».
Al final muestra `git diff --stat docs/MEMORIA.md` y `wc -l`. No uses comandos que esperen teclado.
