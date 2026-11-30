# CA-10 (verificación) — Cifras, referencias y afirmaciones de los borradores del blog de Camila

Verificador: cazador-alucinaciones (Opus). Prompt: `alucinaciones/prompts/CA-10-verificacion.md`. Fecha: 2026-11-29.
Objeto: borradores de `redactor-tecnico` (prompts `CA-10a.md` y `CA-10b.md`):
`blog/secciones/03-m1-datos-descriptivo.md` (líneas 234–613, «Variable objetivo» a «Veredicto»), `blog/secciones/05-m1-operacion.md`,
`blog/secciones/10-etica.md` y 7 entradas nuevas de `blog/references.bib`. No se editó el blog, el código, las configs ni
`alucinaciones/registro.md`. `mkdocs build --strict` termina sin errores (salida a un directorio temporal).

Evidencia reproducible en `alucinaciones/evidencias/CA-10/`:

| Script | Salida | Qué comprueba |
|---|---|---|
| `verificar_03.py` | `verificar_03_salida.txt` | ceros, `sin_registro`, anómalos, tendencia MSTL, perfiles mensual y semanal, calendario, escala (sección 03) |
| `experimento_mstl_ruido.py` | `experimento_mstl_ruido_salida.txt` | fuerza anual con ruido blanco y periodicidad del componente anual (H-CA10-1) |
| `verificar_05.py` | `verificar_05_salida.txt` | vehículos por semana, máximos, sentido dominante, 23–31 dic, ejemplo (5a), variaciones de N* (sección 05) |
| `verificar_bus40.py` | `verificar_bus40_salida.txt` | «el máximo de BUS, 40, lo fija un solo día alto» |
| `mcnaughton1959_doi.bib`, `mcnaughton1959_crossref.json` | — | BibTeX oficial de doi.org y registro de Crossref |

Clasificación: correcta / incorrecta / imprecisa / desactualizada / no verificable. Severidad: alta (cambia una conclusión o
una afirmación ética), media (cifra o lectura engañosa), baja (redacción).

---

## 1. Resumen

- **Cifras:** se contrastaron unas 230 cifras de las tres secciones con `results/` y `data/`. **Todas las cifras de tablas
  coinciden con su archivo fuente** (redondeo correcto). Los problemas están en lecturas y generalizaciones, no en números copiados.
- **Bibliografía:** las 7 entradas son correctas. `mcnaughton1959` coincide campo por campo con el BibTeX de doi.org y con Crossref.
  Los títulos de las 6 normas coinciden literalmente con las copias oficiales de `alucinaciones/evidencias/CA-2/` y `CA-6/`.
- **Normativa:** todas las afirmaciones normativas de la sección 05 coinciden con `CA-2_verificacion.md` y `CA-6_verificacion.md`.
- **Dos candidatos a hallazgo** (ver §5):
  - **H-CA10-1** (M1, Matemáticas/Código, alta): la afirmación «con ruido blanco la fuerza anual daría cerca de 0,4» y la de que
    el componente anual «es periódico» son falsas para la configuración que se usa (`robust=True`). Además, la fuerza anual de
    0,84 de Sogamoso→Bogotá la produce un solo día atípico que absorbió el componente anual.
  - **H-CA10-2** (M2, Datos del mundo real, alta): la ética dice que el proyecto «trata la condición más restrictiva como la que
    manda» y que no redistribuye las imágenes. Pero el repositorio público versiona las 7 276 imágenes procesadas (D1 de José).
- **Hallazgos menores (no son candidatos):** 9 imprecisiones de redacción o lectura (§4).

## 2. Sección 03 (Variable objetivo → Veredicto) — verificaciones correctas

| Afirmación (líneas) | Fuente | Resultado |
|---|---|---|
| Tabla m1-objetivo completa: totales, medias, medianas, mín., máx., ceros, sin registro, con despachos; total 16 218 405; 84/82/2 (259–265) | `objetivo_por_ruta.csv` | correcta (la media excluye los días `sin_registro`: 3 851 073 / 1 069 = 3 602,5) |
| 84 ceros en 6 570 (1,3 %); 82 `sin_registro` todos en mayo de 2021; R1 en Bogotá→Cali 2021-05-03 y Sogamoso→Bogotá 2023-05-21; 29 anómalos (273–276) | `serie_marcada.parquet` (`verificar_03`) | correcta (con el matiz M-2) |
| Factor 2,5 entre rutas: medias de 1 426 a 3 603 (270–271) | `objetivo_por_ruta.csv` | correcta (2,526) |
| 944 observaciones por ruta en la descomposición (295) | `descomposicion_resumen.csv` | correcta |
| Medias jun–dic 2023 (4 296 … 1 702), razón 2,5, diferencia de 626 entre Bogotá→Cali y Cali→Bogotá (298–302) | `hallazgos.json`, `escala_entre_rutas` | correcta (2,524; 625,6) |
| Tabla m1-tendencia y rangos del texto: 9,2–71,0 %; 83,4–125,8 %; −11,2 %, −4,7 %, −0,5 %, +51,5 % (307–325) | `tendencia_anual.csv` | correcta |
| Tabla m1-semanal: días pico y valle, razones y pico/valle (1,16; 1,17; 1,52; 1,28; 1,38; 1,32) (334–351) | `perfil_semanal.csv` | correcta |
| Tabla m1-descomposicion: fuerzas y razón máx./mín. (373, 386–391) | `descomposicion_resumen.csv`; recalculado con `eda.descomposicion` | correcta (se reproduce exactamente) |
| Tendencia de Bogotá→Cali entre 8,1 y 8,3 en log(1 + y) (378) | `descomposicion.parquet` | correcta (8,104–8,309) |
| 2,6 ciclos anuales, 2 o 3 puntos por día del año (375) | 944 / 365 | correcta |
| Tabla m1-mensual; diciembre > 1 en 11 de 12 (excepción Ipiales→Pasto 2023, 0,99); enero de 0,77 a 1,20; correlaciones (407–426) | `perfil_mensual.csv`, `hallazgos.json` | correcta |
| Tabla m1-transito y texto: 52,9–72,7 %, < 6 %, 12 de 18; salto 1 352 → 2 735 (2,02), origen 1 020 → 1 048 (1,03), despachos 223,6 → 228,3, MICROBUS 35 → 298 (435–456) | `transito_por_ruta_anio.csv`, `hallazgos.json` | correcta |
| Clases: bus > 85 % en las rutas con Bogotá (mínimo 85,6 %, Bogotá→Cali 2021); MICROBUS 64,5 % y 61,1 %; CAMPERO 32,6 %; CAMIONETA 31,4 %; MICROBUS en Bogotá→Cali 11,9 → 8,7 → 0,0 (0,016) % (471–476) | `clases_por_ruta_anio.csv`, `hallazgos.json` | correcta |
| Tabla m1-calendario; n = 47, 101, 224–231, 14; festivo < 1 en 4 de 6; promedio ponderado 0,95; puente 0,95–1,11 (494–507) | `efectos_calendario.csv`, `hipotesis.json` | correcta (0,945 ponderado por `n_dias`) |
| `fin_de_anio` = 10-dic a 15-ene, Res. 264/2020 art. 8 (543) | `data/fuentes.md`; `CA-6_verificacion.md` V-7 | correcta |
| «La fuente no trae filas con `pasajeros` nulo» (246) | `DA-2_fuentes_m1.md` §1.4 | correcta |
| Tablas m1-implicaciones y m1-veredicto: cifras (563–603) | `implicaciones.json`, `hipotesis.json` | correctas (diciembre promedio 1,11–1,52; enero 0,88–1,16, recalculados) |

## 3. Sección 05 (operación) — verificaciones correctas

| Afirmación (líneas) | Fuente | Resultado |
|---|---|---|
| Ecuaciones (1)–(5b) y N*: coinciden con el encabezado y las funciones de `src/m1_demanda/operacion.py` (32–122) | código | correcta (la verificación matemática es del verificador-matematico) |
| cap_ef de 40 en Bogotá→Cali y 14,5 en Pasto→Ipiales (41–42) | `resumen.json` | correcta |
| ρ global deja las rutas entre 46,5 y 135,0 % (57–58, 184, 192) | `resumen.json` | correcta |
| v = 18/22 = 0,818; 1,22 días; redondear a 1 baja la flota ~18 % (67–69, 274) | aritmética (`verificar_05`) | correcta (18,2 %) |
| Bogotá–Cali: t = 10, k = 2, h = 5, L = 1; Sogamoso: L = 1; Pasto: L = 4; 71 despachos el 2022-12-01 → P = 142, C_serv = 284 (102–105, 343–344) | `operacion.yaml`, `dimensionamiento_ejemplo.csv` | correcta (y vehículos = 87) |
| ρ* = 0,6063 → 0,61; con todo el train, 0,5396 (149) | `resumen.json` | correcta |
| Tabla m1-calibracion completa (158–163) y lecturas (166–170) | `resumen.json`, `calibracion` | correcta |
| Tabla m1-validacion y viñetas (184–198) | `resumen.json` | correcta |
| Tope ρ_r ≤ 1 que se activa con ρ = 0,8 en Pasto–Ipiales (56) | 0,8 · 1,346 = 1,08; 0,8 · 1,324 = 1,06 | correcta |
| Ley 2101 de 2021 art. 3 (47 → 46 → −2 por año → 42), cortes del 15-jul (213–217) | `CA-2_verificacion.md` §1 | correcta |
| Ley 2466 de 2025 art. 11: citas literales «ocho (8) horas al día» y «de cinco (5) a seis (6) días… día de descanso»; rige desde el 25-jun-2025; entre 2021 y 2025 no hay tope diario (218–221) | ídem §2, §7 | correcta |
| Res. 315/2013 art. 6 y su vigencia (art. 9.2.1 de la Res. 20223040045295; art. 3.1.1 del Dec. 1079) (85–86, 222–226) | ídem §3 | correcta |
| Sin norma de horas de conducción; Res. 40595/2022; Dec. 1393/1970 art. 56 y CSJ 2004 sin vigencia verificada (227–233) | ídem §4, §5 | correcta |
| Grupos A/B/C del Dec. 1079 arts. 2.2.1.4.7.3–4 (compilan el Dec. 171/2001); no dice si incluye al conductor (234–238) | ídem §6 | correcta |
| J_ef · (7 − s) = 7 · 6 = 42 ≤ 42; 8 · 6 = 48 si la pausa cuenta (240–243) | aritmética; `operacion.yaml` | correcta |
| Tabla m1-parametros (258–270), incluidos el 9,18 % de ausentismo y las capacidades | `operacion.yaml`, `resumen.json`, `CA-2_normativa_operacion.md` §5 | correcta |
| «El máximo de BUS, 40, lo fija un solo día alto» (276) | `verificar_bus40`: 1 sola fila (Pasto→Ipiales, 2021-10-31, 40 pasajeros en 1 despacho); la siguiente es 38; p99 = 30,7 | correcta (más precisa que la nota del YAML) |
| Máximos 123/112/41 vehículos, 629/467/135 de nómina diaria, 490/364/105 en servicio (291–293) | `resumen.json`, `flota_por_corredor.csv` | correcta |
| Tabla m1-semanas-ejemplo (302–304) | `flota_por_corredor.csv`, `nomina_semanal.csv` | correcta |
| Bogotá–Cali: 53, 59 y 49 vehículos el 24, 25 y 31 frente a 112 el 23; la demanda cae esos días en los tres corredores (313–314) | `verificar_05` | correcta |
| 103,1 % (22 493 frente a 21 825); 99,2–106,2 %; 113,4 % (315–317) | `resumen.json` | correcta |
| +10 % en ρ → −9,1 % (334); +24,5 %, +6,7 %, +1,9 % (353–354) | aritmética | correcta |
| Marco legal de propia, arrendada y convenio: 3 % de la capacidad mínima, 20 %, arts. 2.2.1.4.7.1/7.2/8.3, 2.2.1.6.3.5 (mod. Dec. 1048/2026 art. 7), Res. 264/2020 arts. 3–8, periodos de alta demanda, art. 2.2.1.4.6.8, vigencia inferida de la Res. 264 (363–381) | `CA-6_verificacion.md` V-1, V-3, V-3b, V-4, V-6, V-7, V-8 | correcta (ya incorpora las correcciones V-1 y V-3b) |
| Cita literal de la descripción de `pasajeros` (408) | `diccionario.json`; `DA-2_fuentes_m1.md` §1.3 | correcta |
| Limitaciones: sentido dominante 29/22/13 de 31 días (empates a favor de la ida); f de 0,32 a 1,00 (401–402) | `verificar_05`; `resumen.json` | correcta (son despachos **modelados**, ver M-6) |
| Atribución de la construcción envolvente a McNaughton (1959) (124–128) | Fuentes secundarias: [notas de Sgall](https://iuuk.mff.cuni.cz/~sgall/ps/hong.pdf), [Shakhlevich (NYU)](https://web-static.stern.nyu.edu/om/faculty/pinedo/scheduling/shakhlevich/handout07.pdf), [Annals of OR 2008](https://ideas.repec.org/a/spr/annopr/v159y2008i1p183-21310.1007-s10479-007-0266-1.html) | correcta según fuentes secundarias (P\|pmtn\|Cmax: cota max(máx p_j, Σp_j/m) y regla envolvente). El artículo de 1959 no se leyó (pago). La analogía es válida: máquinas = 7 − s días de trabajo, horizonte = n conductores, trabajo = día d con C_serv(d) unidades. Matiz en M-9 |

## 4. Imprecisiones (no son candidatos: lectura o redacción del redactor, o heredadas de un JSON)

| Id | Archivo:línea | Afirmación | Qué dice la evidencia | Clasificación / severidad | Corrección propuesta |
|---|---|---|---|---|---|
| M-1 | `05-m1-operacion.md:309-312` | «Los picos están en las semanas de fin de año, y la última semana, incompleta, es la que más exige»; «el mismo patrón… Pasto–Ipiales (108 a 110)» | La última semana es la que más exige solo en Bogotá–Sogamoso (539). En Bogotá–Cali su cota (383) queda por debajo de 400 (19–25 dic). En Pasto–Ipiales el pico de N* (116) y de vehículos (41) cae el 12–18 dic. «108 a 110» oculta ese 116 (`nomina_semanal.csv`, `verificar_05`) | imprecisa (generalización) / media | «En Bogotá–Sogamoso la última semana es la que más exige…; en Bogotá–Cali el pico es la semana del 19 al 25 (400) y en Pasto–Ipiales la del 12 al 18 (116)» |
| M-2 | `03-m1-datos-descriptivo.md:275-276` | «Las demás marcas… (29 días anómalos en total) no son ceros: son caídas robustas» | 2 de los 29 anómalos son justo los dos ceros con despachos (`verificar_03`: «anómalos con pasajeros == 0: 2») | imprecisa / baja | «De los 29 días anómalos, 27 no son ceros; todos están marcados como caída robusta» |
| M-3 | `03-m1-datos-descriptivo.md:567` (implicación 5) | «Razón del tránsito de 2,02 entre octubre y diciembre de 2022» | Se compararon mayo–oct 2022 y dic 2022–may 2023 (`hallazgos.json`, `salto_transito`). El error viene de `implicaciones.json` («entre 2022-10 y 2022-12»), que genera `eda.py` | imprecisa / baja | «…entre mayo–octubre de 2022 y diciembre de 2022–mayo de 2023»; corregir también el texto que genera `eda.py` |
| M-4 | `03-m1-datos-descriptivo.md:507` | «El puente, que agrupa los días que rodean un festivo» | Según `data/fuentes.md`, el puente es sáb–dom–lun festivo (o vie–sáb–dom), así que **incluye** el festivo. Además, `hipotesis.json` (H-M1-2) lo define como «festivo trasladado a lunes», lo que no coincide con `fuentes.md` | imprecisa / baja | «El puente, el fin de semana largo que incluye el festivo (definición del equipo, `data/fuentes.md`)»; alinear el enunciado de H-M1-2 en `eda.py` |
| M-5 | `03-m1-datos-descriptivo.md:271-272` | «las de Bogotá con Cali o Sogamoso entre 2 600 y 3 600» | Bogotá→Cali tiene 3 602,5 | imprecisa / baja | «entre 2 600 y 3 610» o «alrededor de 2 600 a 3 600» |
| M-6 | `05-m1-operacion.md:413-415` | «La asimetría es real: … los despachos de ida del mes de ejemplo suman 4 656 frente a 3 602 de regreso» | Son despachos **modelados**. Los observados de ORIGEN son 4 106 frente a 3 632 (`resumen.json`, `reproduccion_despachos_ejemplo`). La ida está sobreestimada (113,4 %), así que la cifra exagera la asimetría | imprecisa / media | «Los despachos de ORIGEN observados en diciembre de 2022 suman 4 106 de ida frente a 3 632 de regreso (el modelo da 4 656 y 3 602)» |
| M-7 | `05-m1-operacion.md:331-333` | «…los despachos y los vehículos son proporcionales a la demanda, a f y al tiempo de ciclo, e inversamente proporcionales a… las horas de operación» | Por (2), los despachos no dependen de T_ciclo ni de H. Solo los vehículos (4) dependen de ellos | imprecisa / baja | Separar: despachos ∝ f·D/(cap_ef·ρ_r); vehículos, además, ∝ T_ciclo/H |
| M-8 | `10-etica.md:65` | Spearman −0,011 citado de `results/data/m3/eda/concentracion.json` | El ρ de Spearman está en `pruebas_hipotesis.json` / `hipotesis.json` (H3_spearman_popularidad), no en `concentracion.json`. Gini 0,383 frente a 0,386 sí está ahí | imprecisa (cita) / baja | Citar `hipotesis.json` (H-M3-3) para el Spearman |
| M-9 | `05-m1-operacion.md:127-128` | «…y cada conductor termina con s días libres distintos» | Si Σ(n − C_serv(d)) > s·n, el reparto envolvente da a algunos conductores más de s días libres. La factibilidad no cambia | imprecisa / baja | «…con al menos s días libres distintos» |

Afirmaciones **no verificables** que se presentan como hechos (todas tienen ya un `revisar`):

- `10-etica.md:63`: «El modelo sí usa género, número de adultos y número de niños». En el repo, `src/m3_recomendacion/contenido.py`
  tiene una opción `usar_demografia`, pero no hay resultado que diga si el modelo final la usa. La sección 07 (línea 13) advierte
  que es diseño del equipo. Mantener el `revisar` para Juan José.
- `03-m1-datos-descriptivo.md:362`: «grado 0» se aplica a **los dos** componentes estacionales (`stl_kwargs` comunes), no solo al
  anual. Es trivial, pero conviene decirlo bien al corregir H-CA10-1.

## 5. Candidatos a hallazgo (plantilla de `alucinaciones/registro.md`; no se editó el registro)

### H-CA10-1 — «Con ruido blanco la fuerza anual daría ~0,4» y «el componente anual es periódico» (MSTL de M1)
- **Módulo / categoría / quién lo encontró:** M1 / **Matemáticas** (Andrés decide si va en Código, porque el error está en un
  comentario de código que el blog repite) / cazador-alucinaciones (Opus), verificación CA-10, 29-nov-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-4a.md` (analista-experimentos, Sonnet, 26-nov-2026: «descomposición STL o MSTL
  con periodos 7 y 365 … justifica cómo los tratas») y `alucinaciones/prompts/CA-4b.md` (correcciones de la misma tarea). El
  comentario entró en el commit `3a1c6ee` (26-nov-2026), que reúne las dos corridas. Ningún prompt guardado dicta «0,4»,
  «periódico» ni `seasonal_deg` (búsqueda en `alucinaciones/prompts/`). **Falta confirmar con Camila cuál de las dos corridas lo
  escribió y si la orquestadora lo editó**: no hay respuesta guardada de CA-4. El redactor de CA-10a (`CA-10a.md`) lo copió al blog
  atribuyéndolo («según el comentario de `eda.descomposicion`»).
- **2. Respuesta relevante de la IA:** docstring de `eda.descomposicion` (`src/m1_demanda/eda.py:349-353`): «El componente anual es
  PERIÓDICO (`VENTANAS_MSTL`, grado 0) … la "fuerza anual" sale sesgada hacia arriba (con ruido blanco y sin ciclo anual, ~0,4)».
  En el blog: `03-m1-datos-descriptivo.md:361-362` («El componente anual se estima como periódico»), `:374-376` («con ruido blanco
  y sin ciclo anual daría cerca de 0,4») y los pies de figura `:396` y `:402` («El componente anual es periódico»).
- **3. Cómo se sospechó:** el «~0,4» es justo la cuenta teórica para un componente periódico **sin** pesos robustos
  (1 − (1 − 1/2,6) ≈ 0,38), pero la llamada usa `robust=True`. Una media periódica de 2–3 puntos tampoco debería dar una fuerza
  anual de 0,84 en una sola ruta.
- **4. Evidencia:** `alucinaciones/evidencias/CA-10/experimento_mstl_ruido.py` → `experimento_mstl_ruido_salida.txt`
  (statsmodels 0.15.0). Reproduce la llamada exacta (periodos 7 y 365, `windows=(11, 100001)`, `iterate=2`, `seasonal_deg=0`)
  sobre ruido blanco de 944 días, con 20 semillas:
  - con `robust=True` (la del código), la fuerza anual media es **0,154** (entre 0,073 y 0,216);
  - con `robust=False`, es 0,390 (entre 0,333 y 0,436): el «~0,4» vale solo sin pesos robustos;
  - en los datos reales, el componente anual guardado (`descomposicion.parquet`) **no es periódico en 5 de 6 rutas**:
    max|a(t) − a(t + 365)| llega a 8,176 en log(1 + y) en Sogamoso→Bogotá;
  - el 2023-05-21 de esa ruta (0 pasajeros con 214 despachos, marcado como anómalo) quedó **dentro del componente anual**
    (anual = −8,195, residuo ≈ −0,01), mientras el mismo día de 2022 vale −0,019;
  - si se quitan los días en que el componente anual se aparta de su valor del año anterior o siguiente, la fuerza anual de
    Sogamoso→Bogotá baja de **0,836 a 0,377**. En las demás rutas el efecto es menor (por ejemplo, Bogotá→Cali pasa de 0,487 a
    0,427). Solo 11001-15759, la única ruta sin anómalos en la ventana, queda exactamente periódica;
  - un STL simple sobre la misma entrada, con `seasonal_deg=0` y `robust=False`, da un componente periódico; con `robust=True`, no.
    La periodicidad se rompe por los pesos robustos.
- **5. Corrección:**
  - en `eda.py` y en el blog, cambiar «~0,4» por «con ruido blanco y esta configuración (robusta), ~0,15; sin pesos robustos,
    ~0,4»;
  - quitar «periódico», o reportar que con pesos robustos el componente anual absorbe días atípicos;
  - leer la fuerza anual de 0,84 de Sogamoso→Bogotá como efecto de un día atípico (2023-05-21), no como estacionalidad;
  - opciones para el código: tratar los días marcados como faltantes antes de MSTL, como ya se hace con `sin_registro`, o usar
    `robust=False` con el periodo anual;
  - regenerar `descomposicion_resumen.csv` y la tabla m1-descomposicion. La conclusión cualitativa del blog («no leer la fuerza
    anual como estacionalidad confirmada») sigue en pie, pero por otra razón.
- **6. Lección aprendida:** una cifra de referencia («con ruido blanco daría X») es una afirmación empírica, y sale de correr la
  misma llamada, con los mismos parámetros, sobre ruido. Lo mismo vale para una propiedad («periódico»): se comprueba sobre la
  salida (a(t) = a(t + 365)), no se deduce de los parámetros. Los pesos robustos de STL cambian ambas cosas.
- **Estado:** candidato. Prompt identificado (CA-4a/CA-4b), falta confirmar la corrida. Lo numera y decide Andrés.

### H-CA10-2 — «El proyecto trata la condición más restrictiva como la que manda» (imágenes de M2)
- **Módulo / categoría / quién lo encontró:** M2 / **Datos del mundo real** (manejo y licencia del conjunto; Andrés puede
  preferir Conceptos) / cazador-alucinaciones (Opus), verificación CA-10, 29-nov-2026. Dirige: Camila (consolida la ética).
- **1. Prompt literal:** `alucinaciones/prompts/CA-10b.md` (redactor-tecnico, Sonnet, 29-nov-2026). Pedía leer
  `docs/spec/partes/jose.md` y escribir «todo con base en lo que el repo documenta: **prohibido inventar** … afirmaciones sobre los
  conjuntos».
- **2. Respuesta relevante de la IA:** `blog/secciones/10-etica.md:46`: «hasta que una persona decida, el proyecto trata la condición
  más restrictiva como la que manda. No se redistribuyen las imágenes originales ni se intenta identificar a nadie». Tabla
  `:86`, mitigación: «Tratar la condición más restrictiva; no redistribuir ni reidentificar».
- **3. Cómo se sospechó:** la spec de José que el prompt mandaba leer dice lo contrario: «D1. Se versionan las **7 276 imágenes
  legibles** procesadas en `data/processed/m2/imagenes/` (~112 MB)» y «Pendiente de ética (JO-11)» (`docs/spec/partes/jose.md`,
  §3.1, líneas 59–68).
- **4. Evidencia:**
  - `git ls-files data/processed/m2 | wc -l` → 7 278 (7 276 JPEG de 224×224 más `indice.csv` y `origen.csv`), presentes en
    `origin/main`. Commits `3531620` (JO-1b, 27-nov) y `da5dbee`;
  - `gh repo view --json visibility` → `PUBLIC`;
  - la condición más restrictiva es la del `DATA USE AGREEMENT.docx` de Zenodo: «Recipient shall not redistribute, sell, or
    otherwise share the Dataset with third parties without explicit written permission from DIU» (`JO-1_fuentes_m2.md`, F-10 y
    C-6);
  - publicar el conjunto completo redimensionado en un repositorio público no es aplicar esa condición.
  - Lo que es literalmente cierto: no se publican las imágenes **originales** de alta resolución.
- **5. Corrección:** describir lo que se hace: «El repositorio, que es público, versiona las 7 276 imágenes redimensionadas a 224×224
  (decisión D1 de José, porque el Anexo exige los datos procesados en el repositorio). Eso es compatible con CC BY 4.0, pero no
  con el Data Use Agreement si este aplica a quien descarga de Mendeley. La decisión está pendiente (JO-11)». En la tabla,
  cambiar la mitigación y dejar el estado en «Decisión humana pendiente». Avisar a José: si se decide la lectura restrictiva,
  habría que retirar las imágenes del repo y de su historial.
- **6. Lección aprendida:** una mitigación ética es una afirmación sobre lo que el proyecto **hace**, y se verifica contra el estado
  del repositorio (`git ls-files`, visibilidad) y contra las decisiones escritas del dueño, no contra lo que «debería» hacerse.
  El redactor convirtió una recomendación prudente en un hecho.
- **Estado:** candidato (prompt literal guardado; respuesta = el archivo actual). Lo numera y decide Andrés. Antes de contarlo,
  conviene confirmar con José si piensa retirar las imágenes; si lo hace, la frase pasaría a ser cierta.

## 6. Bibliografía (7 entradas nuevas de `blog/references.bib`)

| Clave | Contraste | Resultado |
|---|---|---|
| `mcnaughton1959` | BibTeX de `https://doi.org/10.1287/mnsc.6.1.1` (negociación de contenido) y API de Crossref: autor McNaughton, Robert; *Scheduling with Deadlines and Loss Functions*; Management Science 6(1), 1–12; 1959 (oct.); DOI 10.1287/mnsc.6.1.1 | correcta |
| `congreso2021` | Título y «Diario Oficial No. 51.736 de 15 de julio de 2021» literales en `evidencias/CA-2/ley_2101_2021_senado.txt`; URL del Senado y consulta del 26-nov (CA-2 §1) | correcta |
| `congreso2025` | Título (con su «se modifica parcialmente normas», literal) y «Diario Oficial No. 53.160 de 25 de junio de 2025» en `ley_2466_2025_senado.txt` | correcta |
| `mintransporte2013` | Título y «Diario Oficial No. 48.697 de 7 de febrero de 2013» en `res_315_2013_colpensiones.txt`; URL SISJUR i=51704 (CA-2 §3) | correcta |
| `mintransporte2020` | Título literal en el OCR de `evidencias/CA-6/res_264_2020_mintransporte.txt` (p. 1); URL de bogota.gov.co; sin fecha del acto (no legible, CA-6 V-7) | correcta (falta la fecha: ya tiene un `TODO(cita)` en `05:381`) |
| `presidencia2015` | Título literal y «Última fecha de actualización: 21 de septiembre de 2025» en `fp_decreto1079.txt`; URL Función Pública i=77889 | correcta. La misma página dice también «24 de febrero de 2023» (inconsistencia de la fuente, CA-6 V-11) |
| `presidencia2026` | Título literal en `sisjur_decreto1048_2026.txt`; fecha 5-ago-2026 según CA-6 (OCR «-5AGO2026») | correcta |

## 7. Cobertura de la cacería (con estos candidatos)

Hallazgos numerados y confirmados: 0 (según `docs/MEMORIA.md`). Candidatos, por la tabla de `registro.md` más los de esta nota:

| Módulo | Matemáticas | Código | Datos del mundo real | Bibliografía | Conceptos |
|---|---|---|---|---|---|
| M1 | candidatos (AN-1/AN-2) + **H-CA10-1** | candidatos (CA-3d, AN-1, AN-2) | — | — | CA-6a (CA6-1) |
| M2 | — | JO-1 | JO-3a, JO-3c + **H-CA10-2** | — | JO-3b (sin prompt) |
| M3 | JJ-2, JJ-3, JJ-4, JJ-5 | JJ-2, JJ-4, JJ-5, JJ-7 | JJ-1b (2), JJ-3 | — | JJ-2, JJ-5 |
| Común | — | H-01 | — | — | — |

La categoría **Bibliografía sigue vacía**: las 7 entradas de esta tarea son correctas. Con los candidatos actuales hay potencial
para ≥ 3 categorías y ≥ 1 por módulo, pero depende de que Andrés numere y confirme.
