# AN-5b — prompt literal del orquestador (Opus 5.5) al `implementador-experto`, 2026-11-30 (correcciones antes de las revisiones)

El orquestador leyó todo `experimento.py`. Corrige (prueba primero), con las mismas prohibiciones de AN-5a (sin commits, sin prueba real):
1. **En vivo no se reanuda.** Hoy repetir la demo con `--set modelo.unidades=16` en la misma carpeta da error por T9: en la sustentación el cambio en vivo fallaría (núcleo §4.1). En vivo: si ya hay
   semillas en la carpeta se vuelven a correr y se sobrescriben (borrando antes las de otros modelos o `run_id` fuera de rango de ESA carpeta `_demo`, solo los archivos que este módulo escribe), y `solo_resumen` en vivo solo
   resume si la evidencia coincide. T9 completo queda para la corrida oficial. Prueba: dos demos seguidas con distinta red en la misma carpeta terminan y el summary es el de la segunda. Quita el consejo de usar otra subcarpeta.
2. **Un solo número de semillas.** En `demo.yaml` usa `semillas: {n: 2}` y `experimento.n_semillas: null`; `numero_de_semillas` = `n_semillas` si no es null, si no `semillas.n`, sin comparar con `base.yaml`. Así `--set semillas.n=30` también
   funciona en la demo. `python -m src.m1_demanda.redes --config configs/m1/demo.yaml` debe seguir igual.
3. **CPU en la evidencia:** agrega `torch.backends.cpu.get_cpu_capability()` (el resultado cambia con las instrucciones vectoriales, auditor AN-4) junto a `platform`, sin nombre de equipo.
4. **Familia y nombre de archivo:** si la ruta se llama `red_mlp.yaml` / `red_secuencial.yaml` y su `modelo.tipo` es de la otra familia, error claro.
5. Líneas a lo sumo de 130 caracteres, como el resto de M1.
Entrega: qué cambió, salida real de `pytest tests/test_experimento_m1.py`, y las mutaciones de los puntos 1–4 con su salida.
