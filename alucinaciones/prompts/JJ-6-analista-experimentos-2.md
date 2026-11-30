# JJ-6 — 2.º prompt literal del orquestador (Opus 5.5) al analista-experimentos (Sonnet), 2026-11-29

Correcciones de JJ-6 tras las revisiones (auditor-fugas: SIN FUGA; verificador-matematico y revisor-spec: APROBADO CON
OBSERVACIONES). Mismas reglas del primer encargo (`alucinaciones/prompts/JJ-6-analista-experimentos.md`): sin commits ni push,
`.venv\Scripts\python`, un solo proceso con torch a la vez (el sistema ya mató un proceso por falta de memoria: NO lances nada en
segundo plano en paralelo), prueba primero, sin tocar `run.py`, `src/comun/`, `app/`, `exportar.py`, el blog ni `docs/`.
`tests/test_fuga_m3.py` tiene una sección nueva del auditor-fugas (F9, pruebas `test_jj6_*`): no la cambies salvo que una prueba
tuya lo exija.

Cambios en `src/m3_recomendacion/negocio.py` (y su config y pruebas en `tests/test_negocio_m3.py`), sin cambiar ninguna cifra ya
calculada salvo las nuevas:
1. **Campaña, supuestos (auditor H2):** en `SUPUESTOS_CAMPANA` la validación influyó en la parada temprana **y en la búsqueda de
   hiperparámetros** de la red (20 ensayos por NDCG@5 de validación).
2. **Usuarios nuevos, nota (auditor H3):** declarar que la configuración final de la red salió de una búsqueda que vio el train y la
   validación de esos usuarios (información de segundo orden, nunca su prueba).
3. **Hipótesis, nota (auditor O3):** el efecto mínimo 0,003 se decidió el 29-nov, con los resultados de prueba de JJ-5 ya conocidos;
   se ancla al azar analítico y se reporta también el criterio propio.
4. **Concentración, modelo de la app (verificador §1):** además de la media entre semillas, un bloque `semilla_app` (semilla 0)
   por modelo y K (al menos K = 1 y 5): cuota recomendada por lugar, sobrecarga frente a prueba y a train y lugares por encima de
   cada holgura. Y para la red, la fracción de semillas en que algún lugar supera cada holgura.
5. **Acierto por lugar condicionado (verificador §5):** en `acierto_por_lugar_k3_segun_lugares_distintos`, junto a la línea base
   incondicional, el esperado condicional = media sobre las listas de Σ (cuota de prueba de los lugares cubiertos por el top-3)
   (≈ j/5), declarado como «si el lugar de prueba fuera independiente de la lista»; y el total esperado de cada modelo (para la red,
   el verificador obtuvo 0,2313 frente a 0,2308 observado).
6. **Campaña, intervalo predictivo (verificador §3):** mantener el intervalo actual rotulándolo «IC 95 % del valor esperado N·p
   (Wilson × N)» y agregar un intervalo predictivo 95 % de las conversiones del grupo de N = 200 (beta-binomial con la posterior
   Beta(x + 1/2, n − x + 1/2) de Jeffreys, por simulación con semilla declarada en la config), para el grupo objetivo, el grupo al
   azar y las conversiones incrementales (el verificador obtuvo ≈ [20; 64], [22; 49] y ≈ [−14; +27]: compáralo). Agrega también una
   frase en la `nota`: aun calibrado, σ(máx s) no sería la probabilidad del evento, que es un LUGAR (máximo sobre ~200 ids).
   Actualiza `campana_m3.png` para mostrar el predictivo (y que el pie diga qué es cada barra).
7. **H-M3-7 (verificador §4):** en `hipotesis_modelado.json` (y su `resultado` en `hipotesis.json`): número de semillas en que la red
   supera a la popularidad en NDCG@5 (el verificador obtuvo 24 de 30) y el error estándar entre semillas de la diferencia; y
   sensibilidad del veredicto al efecto mínimo (qué daría con mínimo 0,001 ≈ desviación de la red: el verificador obtuvo
   «indeterminada» → no concluyente). En H-M3-9 no repitas la advertencia de `en_el_limite` si no discrimina (igual que en H7).
8. **Prueba del mutante vivo M8 (auditor H5):** una prueba sintética en `tests/test_negocio_m3.py` donde el destino excluido sea el
   máximo del lugar, que falle si los «no vistos» de validación excluyen también validación o prueba (D10: en validación solo se
   excluye train).

Luego, en este orden y sin paralelo: pruebas nuevas en rojo → código → verde;
`.venv\Scripts\python run.py m3 --config configs/m3/negocio.yaml` (pega la salida y el tiempo; las cifras anteriores no deben
cambiar: compruébalo con `git diff` sobre `results/data/m3/negocio/*.json`); `.venv\Scripts\python run.py figures` (luego revierte
con `git checkout` las figuras de otros módulos o de JJ-2/JJ-5 que cambien solo por el entorno, como hiciste antes);
`.venv\Scripts\python -m pytest -q tests/test_negocio_m3.py tests/test_fuga_m3.py -m "not lento"`; y por último, solo, la prueba
lenta de determinismo `-m lento -k "determinista"` de `test_negocio_m3.py`. Informe: cambios, salidas reales pegadas y las cifras
nuevas (1 línea cada una).
