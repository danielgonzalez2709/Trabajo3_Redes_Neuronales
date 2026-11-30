# JJ-6 — prompt literal del orquestador (Opus 5.5) al analista-experimentos (Sonnet), 2026-11-29

Eres el analista-experimentos de la tarea JJ-6 del Trabajo 3 (módulo M3, recomendación de destinos). Te dirige Juan José a
través de la sesión principal. Rama `dev/juanjose`. Idioma: español. Prueba primero, luego código.

## Reglas (obligatorias)
- NO hagas commits, push ni PR. Usa siempre `.venv\Scripts\python` (en Bash: `.venv/Scripts/python`, con
  `export PYTHONIOENCODING=utf-8`). Sin internet. La máquina tiene ~0,8 GB libres: un solo proceso con torch a la vez; no
  corras pytest y un experimento en paralelo.
- Archivos que PUEDES crear o tocar: `src/m3_recomendacion/negocio.py` (nuevo), `src/m3_recomendacion/experimento.py` (solo
  `main` y lo mínimo para la etapa), `configs/m3/base.yaml`, `configs/m3/demo.yaml`, `configs/m3/negocio.yaml` (nuevo),
  `src/viz/figs_m3.py`, `tests/test_negocio_m3.py` (nuevo) y, si una prueba existente lo exige, pruebas de M3
  (`tests/test_*_m3.py`). Salidas regeneradas: `results/data/m3/**`, `models/m3/*`, `blog/docs/figures/m3/*`.
- PROHIBIDO tocar: `run.py`, `src/comun/`, `requirements.txt`, `docs/spec/SPEC.md`, `app/`, `src/m3_recomendacion/exportar.py`
  (puedes importarlo), archivos de otros módulos, el blog (lo escribe otro agente) y `docs/`.
- Prohibido inventar datos, constantes o resultados. Toda cifra sale de un cálculo de tu código sobre `data/processed/m3/` o
  `results/data/m3/`. Si falta algo: `TODO(dato-faltante)` y repórtalo.
- Fuga (D9): ningún modelo ve interacciones de prueba; la simulación de usuarios nuevos no deja NADA de esos usuarios en train ni
  en validación; la tasa de conversión de la campaña sale de VALIDACIÓN, nunca de prueba. Toda estadística de interacciones que
  entre a un modelo o a una regla, solo con train (reducido en D26).
- La guarda `test_ningun_modelo_de_m3_lee_estadisticas_calculadas_con_todas_las_interacciones` de `tests/test_fuga_m3.py`
  recorre todo `src/m3_recomendacion/` buscando textos como `concentracion.json` o `results/data/m3/eda`. NO agregues
  `negocio.py` a sus excepciones: pon las rutas y los nombres de las salidas en la config (bloque `negocio`) para que la guarda
  siga vigilando `negocio.py`.
- Semillas con `src/comun/seeds.py` (`make_rng(base_seed, run_id)`); determinismo: misma config → mismos JSON (salvo tiempos).

## Contexto que debes leer (y nada más del proyecto)
- `docs/spec/SPEC.md`: §0, §3, §4.1, §5.7, §5.8, §5.9, §5.12 (contrato de `hipotesis.json`), §6 y, en el Anexo, «Módulo 3»
  (Tareas: 6. Evaluación; Preguntas de negocio; Figuras mínimas del módulo).
- `docs/spec/partes/juanjose.md` §3.1 (D3, D8–D10), §3.2 (D11, D14, D15), §3.3 (D12 y **D26–D30, la estructura y D26c**:
  son tu especificación; léelas literalmente) y §3.3b (D20–D24: modelo de la app, semilla 0, desempate).
- Código: `src/m3_recomendacion/{particion,metricas,referencias,red,contenido,experimento,exportar}.py`,
  `src/m3_recomendacion/eda_hipotesis.py` (`veredicto_de_prueba`, `veredicto_de_hipotesis`, `en_el_limite`) y
  `eda_estadistica.py` (Holm, bootstrap, permutación: reutiliza lo que haya), `configs/m3/{base,demo,hpo,eda}.yaml`,
  `src/viz/{figs_m3,estilo,paleta}.py`, `tests/test_fuga_m3.py`, `tests/test_metricas_m3.py`, `tests/test_export_m3.py`.
- Resultados: `results/data/m3/{summary.json,metricas_por_k.json,metricas_por_grupo.json,recomendaciones_prueba.parquet,
  embeddings_2d.json,particion/resumen.json,eda/hipotesis.json}`; `models/m3/{red.pt,red.json,mf_als.npz,mf_als.json}`.

Hechos medidos que ya conoces (compruébalos con tu código, no los copies): 606 usuarios de prueba (280 «pocas», 326 «muchas»),
326 de validación, 141 sin interacciones; 1 066 / 326 / 606 interacciones; 345 destinos sin train; los 1 000 ids son 5 lugares
(un `tipo` por lugar: goa_beaches=Beach, jaipur_city=City, kerala_backwaters=Nature, leh_ladakh=Adventure,
taj_mahal=Historical); solo 3 combinaciones de preferencias; la red (semilla 0) pone el 5 % de su top-5 en jaipur_city; el top-3
de la red cubre 1,16 lugares distintos en promedio (aleatorio 2,44); NDCG@5 en prueba: red 0,00256, popularidad 0,00161,
MF 0,00240, aleatorio 0,00291 (esperado 0,00295).

## Estructura de la etapa (decidida)
- `experimento.main(cfg)`: si `cfg["experimento"]["ejecutar"]` (nuevo bloque en `base.yaml`, `true`) corre el experimento actual
  sin cambios; después, si `cfg["negocio"]["ejecutar"]`, llama `negocio.main(cfg)`. `base.yaml`: `negocio.ejecutar: true`;
  `demo.yaml` (hereda de `hpo.yaml`; comprueba la cadena de herencia): `negocio.ejecutar: false` (la demo debe seguir en < 2 min);
  `configs/m3/negocio.yaml`: `hereda: base.yaml`, `experimento.ejecutar: false`, `negocio.ejecutar: true` → corre SOLO el negocio
  sobre los modelos y resultados guardados (después de comprobar que la huella de la partición de `summary.json` y de
  `recomendaciones_prueba.parquet` coincide con la recalculada; si no, error claro).
- Reutiliza los modelos y resultados guardados (red de `models/m3/red.pt` vía `exportar.cargar_modelo`, MF de
  `models/m3/mf_als.npz`, `recomendaciones_prueba.parquet`); SOLO D26 reentrena (popularidad, contenido y red con el train
  reducido).
- Salidas en `<salida.carpeta>/negocio/` (nombres en la config): `usuarios_nuevos.json`, `concentracion.json`, `campana.json`,
  `usuarios_ejemplo.json` y `hipotesis_modelado.json` (las 3 hipótesis cerradas); y la actualización de H-M3-7..9 dentro de
  `results/data/m3/eda/hipotesis.json` (ruta en la config; H-M3-1..6 quedan idénticas; valida con
  `src/comun/eda.validar_hipotesis` o la función equivalente que exista). `m3-eda` no se toca: si alguien lo vuelve a correr, H7–H9
  vuelven a `pendiente` hasta correr `run.py m3 --config configs/m3/negocio.yaml`; deja ese aviso en un comentario de la config.
  Cada JSON lleva `evidencia` (la de `summary.json`), `nota` con definiciones y supuestos, y la config usada.
- Imprime un resumen corto por consola y el tiempo de la etapa. Objetivo: la etapa completa en ≲ 2–3 min en CPU (mídelo).

## Qué calcular (D26–D30; detalle obligatorio)
**D26 — usuarios nuevos.** Para r = 0…29 (`negocio.usuarios_nuevos.repeticiones`, 30): con `make_rng(base_seed, r)` elige 100
(`negocio.usuarios_nuevos.n_usuarios`) de los 606 usuarios de prueba, sin reemplazo. `inter_reducido` = `inter` sin NINGUNA fila
de esos usuarios en train ni en validación (sus filas de prueba sí quedan, para evaluar; los modelos descartan prueba al
entrar). Estrategias: (a) `referencias.MODELOS["popularidad"]` ajustada con `inter_reducido`; (b) `MODELOS["red"]` con la config
final (`base.yaml`, sin búsqueda), ajustada con `inter_reducido`, semilla de la corrida de la repetición; los nuevos quedan sin
entrada en `mapa_usuarios` → índice 0 (comprúebalo en una prueba); (c) contenido: puntaje = [tipo del destino ∈ tipos emparejados
con las preferencias del usuario] (dominante) + popularidad de train reducido (desempate), empates restantes al azar con el mismo
rng del arnés (`metricas.rankear_usuarios`); el emparejamiento es el de `configs/m3/eda.yaml`
(`emparejamiento_preferencia_tipo`): cópialo al bloque `negocio` y agrega una prueba de que ambos son iguales; preferencias de
`contenido.py` / `usuarios.parquet`; (d) `MODELOS["aleatorio"]`. Candidatos = TODO el catálogo (1 000) para los nuevos; relevante
= su interacción de prueba. Métricas con `metricas.metricas_por_usuario` / las funciones existentes, K ∈ `evaluacion.k`:
precision, recall, ndcg, acierto, cobertura (de las listas de esos 100), acierto por lugar (K ∈ {1, 3}) y su línea base. Reporta
por estrategia media ± desviación (ddof = 1) entre repeticiones, mejor y peor; el esperado analítico del azar con 1 000 candidatos
(`metricas.esperado_*`) y el error muestral binomial de una repetición, sqrt(p0(1 − p0)/100) con p0 = esperado del acierto@K.
Reporta también cuántas interacciones de train y validación se quitaron por repetición (media, mínimo, máximo), la fracción de
nuevos con objetivo frío en el train reducido y el número de listas distintas por estrategia. Registra el tiempo.

**D27 — concentración.** Desde `recomendaciones_prueba.parquet`, por modelo, semilla y K ∈ `evaluacion.k`: cobertura, Gini y HHI
(con `metricas.exposiciones`, `gini_exposiciones`, `hhi_exposiciones`; una prueba comprueba que coinciden con `summary.json`) y
cuota de las exposiciones del top-K que va al 1 %, 5 % y 10 % de destinos más populares según `particion.popularidad_train`
(fracciones en la config). Pertenencia fraccional en el corte con empate: si el corte cae dentro de un grupo de g destinos con el
mismo conteo y quedan c cupos, cada uno pesa c/g; reporta para cada corte el conteo del corte, g y c. Reparto por lugar de las
recomendaciones (cada usuario reparte 1 unidad entre sus K recomendaciones, 1/K cada una) frente a la demanda observada por lugar:
primaria = interacciones de prueba de esos mismos 606 usuarios; sensibilidad = train. Sobrecarga relativa por lugar = cuota
recomendada / cuota observada (media ± desviación entre semillas), para K = 1 y K = 5 (`k_defecto` de la app) como mínimo.
Capacidad: sin cifras físicas. Holgura paramétrica `negocio.concentracion.holguras` (p. ej. [1,0; 1,2; 1,5], declarada como
SUPUESTO): capacidad de un lugar = holgura × demanda observada; reporta qué lugares quedarían por encima y en qué fracción de las
semillas. Agrega lo que necesite la figura (cuota de exposiciones por grupo de popularidad de train: 0, 1, 2, 3, 4, ≥ 5
interacciones, frente a la fracción del catálogo en cada grupo). Mide también «lugares distintos en el top-3» por modelo (media
entre semillas y usuarios) y el acierto por lugar con K = 3 condicionado al número de lugares distintos (1, 2, 3): es la evidencia
de por qué la red queda por debajo del azar en K = 3 (0,2308 frente a 0,4883).

**D28 — campaña.** Modelo = la red de la app (`exportar.cargar_modelo`, semilla 0, sin reentrenar). Criterio de elección del
lugar (no usa resultados de validación ni de prueba): el lugar con menor cociente (cuota del top-5 de la red en prueba, semilla 0)
/ (cuota de la demanda de train). Puntaje de un usuario para el lugar = max s_ui sobre los ids del lugar no vistos: para la
población objetivo (los 999 usuarios), «no vistos» = fuera de su train ∪ validación (como la app); para la estimación en
validación, fuera de su train (D10). N = ceil(0,20 × 999) (fracción en la config). Tasa = proporción de los usuarios del 20 %
superior de los 326 de validación (ceil(0,20 × 326)) cuya interacción de validación es de ese lugar; IC de Wilson 95 %;
conversiones esperadas = tasa × N con su intervalo (límites de Wilson × N). Grupo al azar = tasa base (los 326 de validación) ×
N, con su Wilson. Reporta la diferencia (lift) con un IC (p. ej. bootstrap sobre usuarios de validación, declarado) y el
desempate de puntajes iguales (declarado). Explica en `nota` por qué no se usa σ(puntaje) (negativos muestreados: no calibrada).
Supuestos en una lista explícita: conversión = siguiente interacción del usuario con ese lugar; horizonte = una interacción por
usuario («este mes»); la campaña no tiene efecto propio; validación solo tiene usuarios con ≥ 3 interacciones (la población
objetivo incluye «pocas» y los 141 sin historial) y validación influyó en la parada temprana de la red (tasa algo optimista).
Comprobación opcional en prueba (claramente separada y rotulada como comprobación, no como estimación): la misma tasa medida en
el 20 % superior de los 606 de prueba.

**D29 — cinco usuarios.** Selección determinista con criterio escrito en el JSON (p. ej. codicioso por roles, desempate por id
menor): entre los cinco deben estar las 3 combinaciones de preferencias, uno con muchas interacciones (el de más interacciones),
uno con una sola, uno de los 141 sin historial y uno de prueba cuyo destino de prueba sea frío (sin train). Para cada uno:
id, preferencias, número de interacciones, historial (train ∪ validación: nombre, tipo, lugar, origen), destino de prueba si lo
tiene (nombre, lugar, frío o no), top-5 de la red EXACTAMENTE como la app (mismos puntajes y desempate de `exportar.py`; una
prueba lo compara con `app/public/model/m3/usuarios.json`), top-5 de la mejor referencia (la de mayor NDCG@5 medio en prueba sin
contar el aleatorio, leída de `summary.json`; para un usuario sin train, la popularidad; declara el desempate), si cada top-5
acertó el destino de prueba y el lugar (o «no aplica»), y hechos medidos para la explicación: fracción del top-5 cuyo tipo
empareja con sus preferencias frente a la del catálogo (0,4 con 2 preferencias), lugares distintos del top-5, si el top-5 repite
lugares del historial. Campo `explicacion` breve generado a partir de esos hechos (sin interpretar más allá de ellos).

**D30 — H-M3-7, H-M3-8, H-M3-9.** Por usuario de prueba, la métrica media sobre las 30 semillas (de `recomendaciones_prueba.parquet`
con las funciones de `metricas.py`). Regla de JJ-2 (`veredicto_de_prueba`, alfa y `tolerancia_limite` de `configs/m3/eda.yaml`)
con efecto mínimo de NDCG@5 (y de acierto) = 0,003 (en la config del negocio, con comentario «≈ NDCG@5 esperado del azar,
[DECIDIDO, Juan José, 29-nov]»). p por permutación (B = `n_permutaciones` de eda.yaml), IC 95 % por bootstrap de usuarios
(`n_bootstrap`), Holm sobre la familia de las pruebas de H7–H9 (familia «modelado», separada de la confirmatoria de JJ-2).
- H-M3-7 («la red no supera a la popularidad por más que la variabilidad»): efecto = NDCG@5 red − popularidad, pareado por usuario
  (permutación por cambio de signo), alternativa «mayor». Inversión: si la prueba «cumple» → H-M3-7 refutada; si «refuta» →
  confirmada; «indeterminada» → no concluyente.
- H-M3-8 (acierto por lugar ≫ por destino_id): efecto = acierto_por_lugar@K − acierto@K, K ∈ {1, 3}, por modelo, alternativa
  «mayor». Se confirma por construcción (5 clases frente a 1 000): dilo en `resultado`. La comparación informativa es frente a la
  línea base del azar: reporta para cada modelo y K ∈ {1, 3} acierto por lugar − línea base con su IC, y la explicación de K = 3
  para la red con la medida de lugares distintos de D27.
- H-M3-9 («pocas» < «muchas» en popularidad y en la red): efecto = NDCG@5 muchas − pocas, grupos independientes (permutación de la
  etiqueta de grupo), alternativa «mayor», una prueba por modelo. Combina con `veredicto_de_hipotesis`. Si la regla de JJ-2
  (disyuntiva: «confirmada si alguna cumple») choca con el enunciado conjuntivo («tanto en … como en …»), dilo en `resultado`.
- Además, para cada hipótesis, el veredicto según su criterio propio de `evidencia_esperada` de JJ-2, y si coincide o no.
- Escribe `resultado`, `veredicto`, `evidencia` (archivos y claves) y `figura_o_tabla` de las tres con el texto de JJ-6, sin
  cambiar `enunciado` ni `justificacion`. `evidencia_esperada`: agrega al final una frase «Criterio aplicado en JJ-6 (D30): …»
  sin borrar lo prerregistrado.

## Figuras (G3), en `src/viz/figs_m3.py`, leyendo SOLO `results/data/m3/` (JSON; el parquet solo si es imprescindible)
Con `aplicar_estilo`, `guardar_figura`, `paleta`, los colores y nombres de modelo que ya existen, comas decimales, pie con la
fuente y `NOTA_DATOS`. `run.py figures` (llama `generar()` sin argumentos) debe producir también las nuevas:
1. `metricas_k_m3.png`: Precision, Recall y NDCG en función de K (1, 3, 5, 10) para los 4 modelos (media ± desviación entre
   semillas) con el esperado analítico del azar (de `metricas_por_k.json`).
2. `concentracion_m3.png`: (a) cobertura@K de cada modelo; (b) cuota de las exposiciones del top-K (K = 5 o 10, declarado) por
   grupo de popularidad de train frente a la fracción del catálogo en ese grupo (o curva de cuota acumulada frente a los destinos
   ordenados por popularidad de train), por modelo.
3. `embeddings_2d_m3.png`: EXACTAMENTE las coordenadas de `results/data/m3/embeddings_2d.json` (no recalcules t-SNE), coloreadas
   por lugar/tipo, destinos sin train (`con_train` falso) con otro marcador; leyenda con el número de destinos de cada grupo.
4. `usuarios_nuevos_m3.png`: acierto@10 (y NDCG@10) por estrategia entre las 30 repeticiones, con el esperado del azar y la banda
   del error muestral.
5. `campana_m3.png`: tasa del grupo objetivo frente a la tasa base con IC de Wilson y las conversiones esperadas.
Agrega una prueba de humo que genere las figuras nuevas en `tmp_path` desde los JSON reales (o fixtures pequeños).

## Pruebas (G1) en `tests/test_negocio_m3.py`, ANTES del código
1. La simulación de usuarios nuevos no deja ninguna interacción (train ni validación) de esos usuarios en `inter_reducido`; sus
   filas de prueba se conservan; la red ajustada con el train reducido les asigna índice 0; invariancia: cambiar las
   interacciones de train/validación de los nuevos en `inter` original no cambia ninguna métrica de D26 (mutación).
2. Concentración y cuota top-x % contra un cálculo a mano en un ejemplo pequeño, incluido un corte con empate (pertenencia
   fraccional); Gini/HHI/cobertura iguales a `summary.json` en los datos reales.
3. Tasa de conversión, Wilson e intervalo de conversiones contra un ejemplo pequeño calculado a mano; la tasa usa solo
   validación (una mutación de las interacciones de prueba no la cambia).
4. La elección de los 5 usuarios cumple D29 (cobertura de roles y de las 3 combinaciones) y el top-5 de la red coincide con
   `app/public/model/m3/usuarios.json`.
5. D30: la inversión de H-M3-7 y la combinación de H-M3-9 contra casos sintéticos; H-M3-1..6 de `hipotesis.json` no cambian.
6. Determinismo: dos corridas con la misma config dan los mismos JSON (sin tiempos). Usa fixtures pequeños (`tests/fixtures/m3/`
   existe) o una config reducida (pocas repeticiones, `n_usuarios` chico) para que las pruebas no lentas tarden poco; marca
   `@pytest.mark.lento` lo que reentrene la red completa.

## Ejecución y entrega
1. Pruebas nuevas en rojo → código → verde. 2. `.venv\Scripts\python run.py m3 --config configs/m3/negocio.yaml` (solo
negocio, mide el tiempo). 3. `.venv\Scripts\python run.py m3 --config configs/m3/base.yaml` (experimento + negocio; mide el
tiempo; los resultados del experimento deben ser iguales a los versionados salvo tiempos: compruébalo con `git diff --stat` y
revisa que solo cambien tiempos en `summary.json`). 4. Demo `configs/m3/demo.yaml` (< 2 min). 5. `run.py figures`.
6. `.venv\Scripts\python -m pytest -q -m "not lento"` (todo verde salvo
`test_eda_m1.py::test_rutas_por_defecto_son_relativas_a_la_raiz_del_repo_no_al_cwd`, que falla solo en Windows y no es tuya).
Entrega un informe con: archivos creados/modificados; salidas reales (pegadas) y tiempos; para cada pregunta de negocio la
respuesta corta con su cifra clave; los 5 usuarios en una línea cada uno; veredictos de H-M3-7..9 (regla de JJ-2 y criterio
propio); toda decisión que hayas tenido que tomar y no esté en D26–D30 (márcala [PROPUESTO por el analista]); y cualquier
contradicción con la spec o con lo medido. No escribas en el blog.
