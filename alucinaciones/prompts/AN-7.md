# AN-7 — prompt literal de Andrés a la sesión orquestadora (Opus 5.5), 2026-12-01

Mensaje que lo acompaña: «Listo, te comparto el prompt del AN-7»

---

Soy Andrés (M1: redes, evaluación y valor del pronóstico). Actúa como el **orquestador** de mi sesión según el
protocolo de `CLAUDE.md`. Vamos con **AN-7** (negocio 3: valor del pronóstico) de `docs/spec/partes/andres.md` §3.5. Soy
principiante: explícame en español, con palabras simples, cada decisión antes de implementarla y al cerrar cada paso. **La
prioridad es la calidad**: no recortes pruebas ni revisiones. La entrega es hoy, así que avísame si algo bloquea.

## 0. Preparación
1. AN-4 y AN-5 ya están en `main` (PR #24). Es posible que otras sesiones mías estén trabajando AN-8 (`dev/andres-an8`) y AN-6
   (`dev/andres-an6`, en otra copia): **no cambies de rama en esas carpetas**. Crea una copia de trabajo aparte, con ruta corta
   (aviso de Windows de la MEMORIA), por ejemplo:
   `git fetch origin main` y `git worktree add C:\proy\t3-an7 -b dev/andres-an7 origin/main`.
   Trabaja solo en esa carpeta y usa el Python del `.venv` de la carpeta principal (dime la ruta exacta que usarás antes de
   empezar). Nada de `push` hasta que yo lo diga.
2. **Antes de enviar cualquier prompt a un subagente**, guarda este prompt literal en `alucinaciones/prompts/AN-7.md`
   (protocolo, paso 3) y luego cada prompt que mandes, igual que en AN-4, AN-5, AN-6 y AN-8.
3. Lee completos: `docs/spec/SPEC.md` (incluido el Anexo: M1, «Preguntas de negocio» 1–4 —sobre todo la 3— y «Limitaciones que
   deben discutir»), `docs/spec/partes/andres.md` (§1, §3.4b y §3.5), `docs/spec/partes/camila.md` §3.3 y §3.6 (CA-6: usa los
   mismos pronósticos; sus salidas van en `results/data/m1/negocio/`), núcleo §5.3, §5.4 y §5.9, `docs/MEMORIA.md`,
   `src/m1_demanda/operacion.py` completo (docstring con las ecuaciones (1)–(5b), `calibrar`, `parametros_desde_config`,
   `dimensionar`, `_filas_de_ida`, `ocupacion_ruta`, `main`) y su prueba `tests/test_operacion_m1.py`, `configs/m1/operacion.yaml`
   con sus notas (`cuantil`, `costo_pasajero_sin_atender`, `costo_vehiculo_dia_sobrante`), `src/m3_recomendacion/negocio.py` y
   `tests/test_negocio_m3.py` (solo como patrón de una etapa de negocio con pruebas; **no importes nada de M3**),
   `src/viz/figs_m1_operacion.py` (patrón de figuras de M1 y nombres/colores de ruta), `src/comun/results.py` y
   `tests/test_no_network.py` (`figuras_a_temporal`).
4. Mira los datos reales antes de proponer nada: `results/data/m1/{mejor_red,summary}.json`, `referencia/presupuesto.json`, las
   columnas de `pred_test_*.parquet` y de `semillas/pred/red_{gru,mlp}_seed0.parquet`, y `results/data/m1/operacion/resumen.json`.
5. Lee la guía `guia_AN-7.md` que te pego al final (o que te doy aparte): trae un cálculo rápido de prueba y las decisiones
   G1–G12 propuestas. G1, G4, G7 y G8 ya están decididas (§0b). **Explícame las demás en palabras simples, con tu
   recomendación, y espera a que yo las decida** antes de escribir código. Si algo de la guía o de este prompt contradice el Spec, lo que decidí en AN-4/AN-5, lo que decidió Camila o el
   código, **detente y pregúntame**.

## 0b. Decisiones ya tomadas [DECIDIDO, Andrés, 1-dic] (impleméntalas tal cual; no me las vuelvas a preguntar)
- **G4 · Pasajeros sin atender.** Principal = definición **B**: Σ max(0, f·y − despachos × cap_ef × ρ_r), en pasajeros que suben
  en origen (f·y), con ρ_r = `ocupacion_ruta(ocupacion_objetivo, multiplicador_ocupacion)`, f = `fraccion_origen` y cap_ef =
  `capacidad_efectiva` leídos de la salida de `dimensionar()` y de las funciones de Camila (nada copiado a mano). Aparte, como
  dato secundario, la definición **A** «pasajeros sin silla» (bus lleno: despachos × cap_ef, sin ρ_r). En `andres.md` §3.5 se
  aclara que B es la fórmula «Σ max(0, y − capacidad)» de la spec con las unidades bien puestas.
- **G1 · Modelos.** Mejor red = `mejor_red.json["modelo"]` (hoy `red_gru`; leída, no escrita en el código). Mejor referencia =
  **regresión con calendario**. En el texto se dice que las referencias no tuvieron búsqueda ni selección en validación
  (0 configuraciones en `referencia/presupuesto.json`) y que la regresión le gana al ingenuo en todas las métricas de prueba;
  **no** se dice que se eligió con validación. La tabla principal es mejor red vs. regresión × punto vs. P90; además se calculan
  P50, P75, P95, la MLP y el ingenuo para la frontera.
- **G7 · Frontera.** Figura con vehículos-día sobrantes en x y pasajeros sin atender (B) en y; cada modelo es una línea que une sus
  5 opciones (punto, P50, P75, P90, P95). La comparación entre la red y la regresión se hace con la frontera (a igual cobertura),
  no solo P90 contra P90, porque el P90 de la GRU sobrecubre (0,968 frente a 0,877).
- **G8 · Semillas.** Todo se repite con las **30 semillas** de la GRU y de la MLP (`semillas/pred/red_{gru,mlp}_seed<k>.parquet`):
  media ± desviación (ddof = 1), mejor y peor, y en cuántas de 30 semillas la red tiene menor costo que la regresión para tres
  valores de r (el r* de la regresión, 0,1 y 1). La semilla 0 es la de la app y no es de las mejores (MASE 1,116 frente a 1,057
  de media): no se usa sola para concluir.

Las demás (G2, G3, G5, G6, G9, G10, G11, G12) siguen [PROPUESTO]: explícamelas y espera mi respuesta.

## 1. Reglas que no se negocian
- **No toques** nada de AN-4/AN-5/AN-6/AN-8 ni de Camila: `src/m1_demanda/{evaluacion,perdidas,ventanas,redes,hpo,experimento,
  operacion,referencia,exportar*}.py`, `configs/m1/` (salvo tu nueva `valor_pronostico.yaml`), `data/processed/m1/*`,
  `results/data/m1/**` (salvo tu nueva carpeta `valor_pronostico/`), `results/data/m1/negocio/` (es de CA-6), `models/m1/*`,
  `app/**`, `notebooks/**`, `run.py`, `src/comun/`, `src/viz/figs_m1_{datos,operacion,redes}.py`. Se importan y se leen, no se
  modifican.
- AN-7 **no entrena, no recarga `.pt`, no importa torch y no recalcula ninguna métrica de AN-5**. Solo lee los `pred_test` y
  usa `dimensionar()` de Camila tal cual.
- Los parámetros de operación se obtienen exactamente como en `run.py m1-operacion` (`calibrar` con train +
  `parametros_desde_config`): nada copiado a mano. Si la calibración necesita archivos que no tienes, dime cuáles y el comando que
  los genera.
- No inventes cifras, costos ni textos: todo sale de los archivos. Los costos no tienen fuente oficial: se tratan como una razón r
  que varía, nunca como un valor real. Si falta algo: `TODO(dato-faltante)` y me lo dices.
- **No corras `python run.py figures`** (reescribe las figuras de M2, M3 y de Camila). Genera solo las tuyas con
  `python -c "from src.viz import figs_m1_valor as f; print(f.generar())"`. Antes de cada commit, `git status`: si cambió algo
  que no es tuyo, `git checkout -- <eso>` y dímelo.
- Prueba primero, luego código. Commits frecuentes en `dev/andres-an7`.

## 2. Lo que hay que construir (cuando yo decida G1–G12)
Archivos: `src/m1_demanda/valor_pronostico.py` (`main(cfg) -> int`, ejecutable con
`python -m src.m1_demanda.valor_pronostico --config configs/m1/valor_pronostico.yaml`), `configs/m1/valor_pronostico.yaml`
(rutas de entrada, modelos, opciones, rejilla de r, carpeta de salida), `tests/test_valor_pronostico_m1.py`,
`src/viz/figs_m1_valor.py` (`generar(carpeta_resultados=None, carpeta_figuras=None) -> list[Path]`) y
`docs/aportes/valor_pronostico_m1.md`.

1. **Pruebas primero** (`tests/test_valor_pronostico_m1.py`), con casos hechos a mano y parámetros pequeños falsos:
   - sin atender (definición B y A) y sobrantes/faltantes de un corredor de 2 días calculados a mano;
   - los vehículos del corredor se cuentan **una vez** por corredor y día (no dos);
   - si el plan = la demanda real, sobrantes = faltantes = 0 y sin atender (B) = 0;
   - el cruce r* exacto coincide con el cambio de opción en la rejilla;
   - el costo es monótono en r y la opción más barata para r → 0 es la de menos vehículos;
   - pronósticos negativos se recortan a 0 y se cuentan;
   - la mejor red sale de `mejor_red.json` (cambia el archivo falso y comprueba que cambia);
   - no se escribe en `results/data/m1/negocio/` ni en nada fuera de `valor_pronostico/`; el módulo no importa torch;
   - con los archivos reales: la suma de `y` de la tabla coincide con la de los parquet; el `resumen.json` guarda el SHA-256 de
     `operacion.yaml`, de cada parquet usado y de `mejor_red.json`.
2. **Cálculo** según G1–G9 decididas. Salidas en `results/data/m1/valor_pronostico/`: `tabla.csv` (modelo, opción, sin atender
   B y A, sobrantes, faltantes, vehículos-día del plan; total, promedio por plan y por tramo), `por_origen.csv`, `curva_costo.csv`,
   `semillas.csv`, `resumen.json` (incluye los r* exactos, el origen 2023-12-01 aparte, el número de valores negativos recortados y
   las huellas). Dime el tiempo de corrida.
3. **Figuras** (`blog/docs/figures/m1/m1_valor_curva_costo.png` y `m1_valor_frontera.png`): títulos y ejes en español, coma
   decimal, cifras leídas de los archivos, estilo común (`src/viz/estilo.py`, `paleta.py`). En la curva, el r por defecto de
   `operacion.yaml` marcado como «supuesto, sin cifra oficial» y los r* como líneas verticales. Abre cada PNG (léela como imagen) y
   revisa que nada se corte ni se tape.
4. **Texto para el blog** (`docs/aportes/valor_pronostico_m1.md`): la tabla principal (red vs. referencia × punto vs. P90), los
   bloques `::: figura m1-valor-<nombre>` con el formato del blog 07, la respuesta a las 4 preguntas del enunciado en lenguaje de
   negocio (con las cifras leídas de `resumen.json`) y las limitaciones (costos sin fuente oficial; demanda censurada por la
   oferta; solo abordajes en terminal; las fechas se repiten entre orígenes; la opción recomendada se elige mirando la prueba, lo
   que es optimista). **No edites** `blog/secciones/04-*` (es AN-9).
5. Corre también `tests/test_operacion_m1.py`, `tests/test_no_network.py` (que `figuras_a_temporal` capture tus figuras) y al
   final la suite completa de pytest; si falla algo que no es tuyo, dime cuál y no lo arregles.

## 3. Revisión (protocolo, pasos 5–8)
1. `revisor-spec` (Anexo: pregunta de negocio 3 completa; `andres.md` §3.5; G1–G12; nada más ni menos) → corrige y repite si
   falla.
2. `revisor-calidad` → ídem.
3. `verificador-matematico` (el verificador de AN-7 en la spec): recalcula de forma independiente, con un script propio, las
   definiciones de sin atender (A y B), sobrantes y faltantes para al menos 2 orígenes y 2 modelos, los r* exactos y la
   monotonía de la curva; revisa que el texto del blog no use q* = c_c/(c_c + c_s) como resultado. Guarda su script en
   `alucinaciones/evidencias/AN-7/`.
4. Todo error de un subagente que se detecte (fórmula, unidad, cifra, archivo equivocado) → candidato en
   `alucinaciones/registro.md` con su evidencia en `alucinaciones/evidencias/AN-7/`.

## 4. Cierre
- `andres.md` §3.5: G1–G12 como [DECIDIDO, Andrés, 1-dic], la aclaración de unidades de «pasajeros sin atender» y la tabla
  principal con los resultados; AN-7 ✅ en §4 y en `PLAN.md`.
- `documentador` actualiza `docs/MEMORIA.md` (estado, aviso: «AN-7 usa `operacion.yaml`: si Camila lo cambia, volver a correr
  `valor_pronostico`»; bitácora).
- Prepárame un mensaje corto para Camila (CA-6 usa los mismos pronósticos: que sepa dónde están las cifras de punto vs. P90 y que
  no se dupliquen) y el texto del PR hacia `main` con la plantilla del repo: qué se calculó, que no cambia ningún resultado de
  AN-5, que `andres.md`/`PLAN.md`/`MEMORIA.md` pueden chocar con los PR de AN-6 y AN-8 (conflicto de texto) y el aviso para AN-9
  de dónde está el texto. No hagas push ni abras el PR hasta que yo lo diga.
- Al terminar, borra la copia de trabajo solo si yo lo pido (`git worktree remove`).

---

## Respuestas de Andrés antes de empezar (2026-12-01)
Ya decididas en el prompt (§0b): G1, G4, G7 y G8. Las demás, por tema:

| Decisión | Respuesta |
|---|---|
| G2 y G3: 40 planes de 30 días (total, promedio por plan, por tramo, y aparte 2023-12-01); las fechas se repiten entre planes y se dice en el pie | Sí a las dos |
| G5 y G6: sobrantes y faltantes por corredor y día; costo = r × sin atender (B) + sobrantes; r* exacto | Sí, con las precisiones: `flota_por_corredor` (pública) en vez de `_filas_de_ida`; con r → 0 gana la opción con menos **sobrantes** (el prompt decía «menos vehículos»); los faltantes no entran al costo; si una opción domina, no hay cruce |
| G9: ¿justifica la red su complejidad? | Sí, separando el costo de elegir la red (búsqueda) del de mantenerla (un entrenamiento), con las 30 semillas |
| G10–G12: archivos propios, nada de Camila, texto en `docs/aportes/` | Sí, con `por_ruta.csv` (B y A por ruta) |
