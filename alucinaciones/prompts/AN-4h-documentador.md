# AN-4h — prompt literal del orquestador (Opus 5.5) al `documentador`, 2026-11-30

Actualiza SOLO `docs/MEMORIA.md` (≤ 150 líneas; hoy 146) por el cierre de AN-4. No hagas commits ni toques otros archivos. Fuente: `docs/spec/partes/andres.md` §3.4 y la tabla de tareas.
1. Estado, línea de M1 (Andrés): agrega AN-4 ✅ (`run.py m1-hpo`, `results/data/m1/hpo_ensayos.json`, `configs/m1/red_{mlp,secuencial}.yaml`): MLP 2×32 1,104 ± 0,013 y GRU 2×32 1,065 ± 0,021 de MASE de
   VALIDACIÓN (5 semillas; optimista, no se compara con las referencias); P50 cubre 0,39/0,32. AN-5 en curso.
2. Decisiones de Andrés: «AN-4: S1–S12 y C1–C3 (`andres.md` §3.4): 25 + 25 ensayos TPE, ganadora por media de 5 semillas, épocas por semilla; AN-5: T1–T10 y E1–E3 (§3.4b)».
3. Avisos: no tocar `src/m1_demanda/{hpo,redes,ventanas,perdidas,evaluacion}.py` ni `configs/m1/{evaluacion,base,hpo}.yaml` (su huella está en `hpo_ensayos.json`; una prueba lo vigila). Quita los avisos ya resueltos: la suite ya no
   reescribe los JSON de M3 (PR #17) y «AN-4: n_jobs=1 y particion_oficial».
4. Pendientes, punto 5 (Andrés): confirmar los candidatos de AN-1 a AN-4; AN-5; TODO(cita).
5. Cacería: en candidatos de M1 agrega AN-4 (3 menores, Código) y la carpeta de evidencias `AN-{1,2,3,4}`.
6. Bitácora: una línea nueva arriba, 2026-11-30 · Andrés · AN-4 ✅.
Copia las cifras tal cual; no redactes nada técnico nuevo. Devuelve el número de líneas final.
