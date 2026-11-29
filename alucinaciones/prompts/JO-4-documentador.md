# JO-4 — prompt literal de la sesión principal (Opus 5.5) al documentador, 2026-11-29

Cierra la tarea JO-4 (M2) en la documentación. Español neutro. No cambies nada fuera de lo listado ni inventes cifras: todas
están aquí y en `results/data/m2/summary.json` / `results/data/m2/referencia/`. Al final, un commit
`docs: JO-4 closed; MEMORIA, PLAN and hunt candidate` (sin atribución a IA, sin push).

1. `docs/spec/partes/jose.md` §4: estado de JO-4 → `✅ 29-nov`.
2. `docs/spec/PLAN.md`: JO-4 → ✅ (mismo formato que las demás tareas cerradas).
3. `docs/MEMORIA.md` (mantener ≤ 150 líneas; comprimir si hace falta):
   - Estado: línea de JO-4 terminado en `dev/jose` el dom 29, pendiente de PR: `python run.py m2 --config
     configs/m2/referencia.yaml` (`etapa: referencia`, `src/m2_conduccion/{referencia,experimento}.py`); ResNet-18 congelada
     (caché de JO-3) + escalador solo con train + logística multinomial; rejilla de C 1e-7…1e2 (10, ampliada porque con
     1e-4…1e2 el óptimo quedaba en el borde), C* = 1e-4 por F1 macro de validación (`c_en_borde` = false); prueba: exactitud
     0,543, F1 macro 0,521 (other_activities F1 0,20; safe_driving→texting_phone 86 confusiones); 2 565 parámetros
     entrenables; 10 configuraciones, ~250 s con la extracción; salidas `results/data/m2/summary.json` (`logistica`),
     `results/data/m2/referencia/`, `models/m2/logistica.npz`. Pruebas `tests/test_referencia_m2.py`; suite 810 en verde.
     Revisado por revisor-spec y revisor-calidad (aprobados con observaciones, aplicadas).
   - Decisiones vigentes: M2 [DECIDIDO por la sesión principal por delegación de José, 29-nov; `jose.md` §3.3] JO-4 D1–D6 (resumen
     en una línea).
   - Avisos: M2 (JO-4): la demo con `--set` pisa los resultados versionados; redirigir con `--set
     salida.carpeta=results/data/m2_demo/referencia --set salida.summary=results/data/m2_demo/summary.json --set
     salida.modelo=models/m2_demo/logistica.npz` o restaurar con `git checkout -- results/data/m2 models/m2`. El PR de JO-4
     debe incluir `configs/m2/referencia.yaml`, `results/data/m2/` y `models/m2/`.
   - Pendientes (José): PR de JO-4 (junto con JO-1/JO-2/JO-3 si siguen sin fusionar); siguiente tarea JO-5; mencionar en el
     blog que la logística es determinista (una corrida).
   - Cacería: 1 candidato de M2 de JO-4 (sin número, Código, menor; revisor-calidad Sonnet).
   - Bitácora (arriba): `2026-11-29 · José · JO-4 ✅: logística multinomial sobre ResNet-18 congelada (C* = 1e-4, F1 macro 0,521 en prueba), D1–D6; 1 candidato.`
4. `alucinaciones/registro.md`: agrega al final de los candidatos (antes de cualquier sección final, con el mismo formato
   `### H-?? (…)` de los existentes) este candidato:
   `### H-?? (JO-4) — «El --set busqueda.max_iter=2000 crea una clave ignorada sin error ni efecto»`
   - Quién: revisor-calidad (Sonnet), prompt `alucinaciones/prompts/JO-4-revisor-calidad.md`, hallazgo 1 de su respuesta.
   - Qué afirmó: que `--set busqueda.max_iter=2000` (ejemplo del README y de `configs/m2/referencia.yaml`) «crea una clave
     ignorada sin error ni efecto».
   - Qué es verdad: el cargador de configuración rechaza claves inexistentes (núcleo §4.1); la sesión principal ejecutó
     `run.py m2 --config configs/m2/referencia.yaml --set busqueda.max_iter=2000` y salió `run.py m2: error: Clave inexistente
     en la configuración: 'busqueda.max_iter'. Claves disponibles en busqueda: criterio, rejilla_c`.
   - Categoría: Código, menor. La conclusión práctica (el ejemplo estaba mal y rompería la demo) era correcta; lo falso es el
     mecanismo. Corregido en el commit `eac1dae` (ejemplo → `modelo.max_iter`).
   - Estado: candidato; lo decide el comité de la cacería.
