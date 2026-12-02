# AN-10 — verificación de `blog/secciones/12-caceria.md` (cazador-alucinaciones, Opus), 2026-12-01

Prompt: `alucinaciones/prompts/AN-10-cazador-alucinaciones.md`. Rama `dev/andres-an10` (árbol de trabajo con cambios sin commit);
`origin/main` = `21e0d17`. Sin internet: todo se contrasta con `alucinaciones/registro.md`, la evidencia que cita, `tests/`,
`results/` y git. No se editó el blog ni el registro. Los 13 candidatos de AN-9 no se tocaron.

Comandos reproducibles usados (desde la raíz):
- Enlaces: script que extrae cada `blob/main/<ruta>` del 12 y comprueba `os.path.exists`, `git ls-files` y `git cat-file -e origin/main:<ruta>`.
- `sh alucinaciones/evidencias/AN-2/verificar.sh` → «torch 2.15.0+cpu -> DEFECTO» (reproducido hoy) y `k.clamp(min=1e4)` en k = 1e4 da derivada 0,0 (1,0 en k > U).
- `python alucinaciones/evidencias/H-01_backspace/verificar.py` → `b'\n\x08ibliografia'` en `ba19487`, `b'\\bibliografia'` hoy.
- Recuento de `alucinaciones/evidencias/JO-3/auditor-fugas/pares_rafaga_10s.csv` con `csv` (columna `cruza`).
- Recálculo de los 8 de 20 con `alucinaciones/evidencias/JJ-4/hpo_ensayos_colapsado.json` (λ > (1 + α)·2,871).
- `interpretabilidad.medias_validacion(configs/m2/interpretabilidad.yaml)` → `{'ajuste_fino': 0.81551, 'cnn_propia': 0.44098, 'logistica': 0.52950}`.
- `pytest tests/test_fuga_m2_auditoria.py tests/test_alertas_m2.py::test_fuga_el_mejor_modelo_tambien_gana_por_validacion
  tests/test_veredictos_m1.py::test_h8_el_mase_de_prueba_no_decide_el_veredicto tests/test_blog.py::{test_fuentes_del_blog_sin_caracteres_de_control,test_la_marca_de_bibliografia_esta_bien_escrita}`
  → 7 pasadas, 1 saltada (la de ráfagas de `test_fuga_m2_auditoria.py:47`: «sin caché de características (no versionada)»; el `assert 9 == 0` no se pudo reproducir en este clon).

## (1) Enlaces `blob/main/…`
24 rutas distintas. Las 24 existen en el árbol local y están versionadas. 23 existen en `origin/main`; la única que falta es
`alucinaciones/evidencias/AN-9/vm_04_razon_costo_salida.txt` (H-06), esperado hasta fusionar el PR de AN-9 (#42). Tres enlaces
apuntan a carpetas con `blob/` (`alucinaciones/prompts`, `JO-3/auditor-fugas`, `JJ-1b/licencia_citar`): GitHub redirige a `tree/`,
funcionan. `tests/test_alertas_m2.py` contiene `test_fuga_el_mejor_modelo_tambien_gana_por_validacion` (l. 409).
Cosmético: en H-06 (l. 119-120) quedan dos paréntesis de enlace seguidos, «(… [recálculo](…))([evidencia](…))».

## (2) Veredicto por hallazgo

| N.º | Afirmación del 12 | Dónde consta | Veredicto | Notas / probable origen |
|---|---|---|---|---|
| H-01 | Prompt con λ 1e-3–1e2; ensayo 3 (λ = 29,542) sin advertencia; «no se explica» del redactor; pérdida (1 + α)·1 066; σ_max 2,871; 8 de 20, los 5 mejores; λ ≤ 5,0 < 5,742; 0 degenerados | `prompts/JJ-4-implementador.md` l. 190; `evidencias/JJ-4/colapso_mf.md`; `hpo_ensayos_colapsado.json` (recalculé: ensayos 1, 3, 6, 11, 12, 14, 16, 18; los 5 mejores 3, 14, 18, 11, 6); `mf_als_colapsado.json` (pérdida final 2 396,78 = 2,24839·1 066); `results/data/m3/hpo_ensayos.json` (σ 2,871018, cota 5,742036, `n_degenerados` 0); `configs/m3/hpo.yaml` l. 25 (max 5,0) | CORRECTO | Origen en el prompt del orquestador: lo dice el registro («Origen en el prompt del orquestador (Opus)»). max\|X\| 6,45e-23 no está en el 12 (solo en el registro, medido por la sesión principal; el `.npz` colapsado no se conserva). |
| H-02 | `clamp` con derivada 0 en k = U; −2,6856e-02 frente a −1,0000e-05 con y = μ = 2 500; signo invertido en (60, 50) y (8 000, 5 000); `verificar.sh` termina en «DEFECTO»; 405 / 27 y 6 → 0 atribuidos al informe | `evidencias/AN-2/verificar_umbral.txt` y `02_umbral_y_afirmaciones.txt` (60/50: −1,74e-05 vs +1,96e-07; 8000/5000: −0,1945 vs +0,0177); reproducido hoy | CORRECTO | 405/27 y 6→0: el 12 ya los marca como cifras del registro sin evidencia (honesto). La prompt `AN-2a.md` existe. |
| H-03 | 9 pares < 3 s, 129 ≤ 10 s cruzando, 37 train–prueba, coseno 0,85–0,949; `assert 9 == 0`; D9 → 0 cruzan | `pares_rafaga_10s.csv`: 129 con `cruza`, 9 con gap < 3 s (10 con ≤ 3,0), 37 train↔prueba, coseno 0,8509–0,9487, d_H ≥ 4; `results/data/m2/particion/resumen.json` (`pares_que_cruzan_splits` 0); prompt l. 40 (D5) sin mención de ráfagas | CORRECTO | `assert 9 == 0` solo consta en el registro y en el docstring de la prueba (l. 10); no reproducible sin la caché. «Justo debajo del umbral» es exacto para el máximo (0,949), no para 0,85 (redacción heredada del registro). |
| H-04 | Selección por F1 de prueba propuesta por la sesión principal; lo detectó `auditor-fugas` en JO-8; por validación gana el mismo (0,8155 / 0,5295 / 0,4410) | `prompts/JO-7.md` l. 7 y 37; registro H-04; `medias_validacion` recalculada hoy (0,81551 / 0,52950 / 0,44098); `jose.md` l. 266 | CORRECTO en cifras; impacto: DISCREPANCIA abierta | El registro (l. 1128) lo clasifica «Conceptos …, menor»; el 12 lo numera 4.º «por impacto», por encima de H-05/H-06 (medio-alto). Ver hallazgo 1. Origen en la sesión principal: el registro lo dice (D1 «redactado por la sesión principal (Opus)»). |
| H-05 | Prompt contradictorio (MASE de prueba como evidencia de H-M1-8 y «nada de prueba entra»); `combinar()` leía la prueba; 9,9 → no concluyente; prueba 5,0 → 0,1 | `prompts/CA-10e.md` l. 23 y 27-28; `evidencias/CA-10e/ca10e_h8_prueba_decide.out` («apoya -> confirmada» / «mixta -> no concluyente»); `.py` l. 8 (solo `red_gru`, 52001-52356); `tests/test_veredictos_m1.py:285` (pasa) | CORRECTO | Imprecisión menor: el 12 pone «nada de prueba decide» en boca del docstring y del blog 03; según el registro el docstring decía que la prueba «no cambia el veredicto» y la frase literal es la del blog 03. Origen en el prompt de la orquestadora: el registro lo dice. |
| H-06 | «La red mejora la frontera operativa»; 19 de 30 en el P90 de la regresión; 22 de 30 en r ≈ 0,163; 1,003 en r ≈ 0,212 y 0,998 en r = 0,215 con la opción fija; 30/30 en r = 0,047, 0,1 y 1 | `evidencias/AN-7/valor_pronostico_m1_v1_c7738a9.md` l. 62; `AN-7/verificador_recalculo_salida.txt` (I12: 19 de 30; I1b: min 22 en r = 0,163; §5: mejor = 30 en r*, 0,1 y 1; I14: razón 0,998 en r = 0,215); `AN-9/vm_04_razon_costo_salida.txt` (máx 1,0027 en r = 0,2121; 0,9981 en 0,215) | CORRECTO en cifras; origen IMPRECISO en «Patrones» | El registro dice «Lo redactó la sesión orquestadora (Opus)»: es la respuesta de la orquestadora, no un prompt suyo a un subagente (`AN-7.md` es el prompt de Andrés a la orquestadora; `AN-7a.md` al implementador dice «Sin conclusiones de negocio»). Además el diseño «tres valores de r» viene de G8 del prompt humano (`AN-7.md` l. 51-52). Ver hallazgo 2. La razón máx. de AN-7 (opción fija, I1b) es 0,999; el 1,003 solo se reproduce con AN-9 (el comentario del 12 lo declara). |
| H-07 | Orquestadora escribió «coinciden en pedir que se cite»; implementador lo copió; revisor-spec lo vio; CC0 0 apariciones; MIT solo el aviso; solo «Usage» con «cite»; prueba contra «piden citar»/«permiten» | `evidencias/JJ-1b/licencia_citar/{README.md,salida.txt}`; `verificar_R3_salida.txt` («CC0 (código legal): … []», MIT única condición, «RESUMEN: 279 OK, 0 FALLA»); `prompts/JJ-1a.md`, `JJ-1b-implementador.md` | CORRECTO | Salvedad de archivos no versionados ya escrita. |
| H-08 | Prompt «solo con los datos y URL de `data/fuentes.md`»; título inventado sin año; 4 URL 200 con sus títulos y «08 de marzo de 2024»; 0 apariciones; corregido a `Calendario académico 2021`, 2024 | `prompts/CA-10c.md` l. 48; `git show d2867a6:blog/references.bib` (título inventado, sin `year`); `evidencias/JJ-9/mineducacion_divipola.txt`; `blog/references.bib` actual (l. 203-210) | CORRECTO | — |
| H-09 | `"\b"` = 0x08; `ba19487` con `\n\x08ibliografia`; agente reportó «sin WARNING ni ERROR»; build falló con «citas sin marca de bibliografía»; hook solo exige marca con citas; 2 pruebas | `verificar.py`/`salida.txt` (reproducido); `git show ba19487:blog/hooks/reporte.py` l. 151-157; `tests/test_blog.py` l. 183 y 192 (pasan) | CORRECTO en lo esencial; 2 citas SIN RESPALDO en la evidencia | (a) «sin WARNING ni ERROR» solo consta en el registro: no hay copia del informe del agente en `prompts/` ni en `evidencias/`. (b) El mensaje real del hook es «hay citas pero falta la marca \bibliografia para la lista de referencias», no «citas sin marca de bibliografía» (paráfrasis entre comillas, heredada del registro). (c) `DA-1b.md` no menciona la marca: pide portar `docs/index.md` (l. 13), que la contiene. Ver hallazgo 3. |

## Bloques

| Bloque | Afirmación | Fuente | Veredicto | Notas |
|---|---|---|---|---|
| Introducción | El enunciado pide «al menos cinco hallazgos genuinos», ≥ 3 categorías, ≥ 1 por módulo, 6 puntos | Anexo `SPEC.md` l. 838-866 | IMPRECISO (menor) | «genuinos» es del núcleo §9 (l. 440), no del Anexo; el Anexo dice «incorrecto, impreciso, desactualizado o subóptimo». Lo demás, correcto. |
| Criterio | «El registro tiene unos 80 candidatos» | `registro.md`: 67 entradas `### H-…` (sin la plantilla), varias agregadas (AN-2/3/4/5 ×3, AN-6 ×4, AN-9 ×13) → ≈ 77 sin AN-9 y ≈ 90 con AN-9 | SIN RESPALDO directo (aproximado) | El registro no da un total. Proponer «entre 75 y 90 (según cómo se cuenten los agrupados)» o un conteo exacto. |
| Criterio | Tres preguntas; fuera los menores; siguen sin número | registro (Cobertura l. 11) | CORRECTO | — |
| Tabla y l. 29-31 | M1 4, M2 2, M3 2, común 1; Mat 1, Código 3, Datos 2, Bib 1, Conc 2; 5 personas; detectores e impactos | registro l. 8-10 y campos «Módulo / categoría / quién» de cada entrada | CORRECTO salvo H-04 | Impactos coinciden con el §8 de cada entrada (H-01 «mayor impacto», H-02 «alto», H-03 «alto», H-05/H-06 «medio-alto», H-07 «medio», H-08 «bajo-medio», H-09 «medio»). H-04: DISCREPANCIA. |
| l. 29 | «La numeración va por impacto» | — | IMPRECISO | H-04 (efecto nulo, «menor» en el registro) va antes que H-05 y H-06. |
| Patrones 1 | Nacieron en el prompt de la orquestadora (H-01, H-04, H-05, H-06); «los subagentes ejecutaron lo que se les pidió» | registro H-01 (sí), H-04 (sí, D1 de la sesión principal), H-05 (sí, «contradicción del prompt de la orquestadora»), H-06 («lo redactó la sesión orquestadora») | IMPRECISO para H-06 | En H-06 no hay subagente: el error está en el texto que escribió la propia orquestadora. Además en H-05 el subagente (analista) sí escribió la frase falsa; no solo «ejecutó». |
| Patrones 2 | «Los atraparon verificadores que recalculan, no los revisores que leen» | tabla del propio 12 y registro H-07 | IMPRECISO | H-07 lo sospechó primero el `revisor-spec` (lector) y H-09 lo destapó un build; H-04 lo detectó el auditor al auditar, el contrafactual solo midió el efecto. |
| Patrones 3 y 4 | «Las pruebas pasan no basta» (H-02, H-09); H-04 efecto nulo | registro | CORRECTO | — |
| Verificaciones: JJ-9 R2 | «las 41 entradas de `blog/references.bib`»; 11 DOI + 30 URL; Bergsma 42(3) 323–328, Hu DOI 10.1109/ICDM.2008.22, Rendle 2009; «incompletos, no equivocados» | `evidencias/JJ-9/r2_cazador.md` l. 7-8, 51, 160-167 | CORRECTO en el fondo; DESACTUALIZADO en la forma | R2 revisó las 41 entradas que había el 30-nov; hoy `references.bib` tiene 49 en `main` y 56 en esta rama. Decir «las 41 entradas que tenía … en la revisión R2 (30-nov)». |
| Verificaciones: JJ-1 R3 | 279 de 279 con código independiente | `JJ-1b/verificar_R3_salida.txt` («RESUMEN: 279 OK, 0 FALLA»); registro l. 1253 | CORRECTO | — |
| Verificaciones: JO-1 | 39 de 39; 0 afirmaciones incorrectas de IA | `JO-1/verificar_datos_salida.txt` («39 de 39 comprobaciones IGUALES»); registro l. 1296 | CORRECTO (con matiz) | El mismo informe halló una imprecisión que José registró después como candidato «H-?? (JO-1)» (registro l. 1297-1298); conviene decir «0 incorrectas (una imprecisa, registrada como candidato menor)». |
| Verificaciones: JJ-10 | 36 celdas de `m3-sintesis` y 72 de `m3-mejor-peor` | registro l. 1353-1355; `JJ-10/tabla_mejor_peor_salida.txt` («mismatches 0»), `cazador_R3.md` l. 41 | CORRECTO | Las 36 solo constan en el registro (sin script propio); las 72 tienen script. |
| Verificaciones: CA-10g | McNaughton (1959) correcta; Crossref; 200 000 semanas sin fallos; correspondencia día ↔ trabajo… | registro l. 1238-1245; `CA-10g/mcn_salida.txt` («casos 200000, fallos 0») | CORRECTO | — |
| «Enunciado permite documentar lo verificado» | — | Anexo l. 867-868 | IMPRECISO (menor) | El Anexo lo pide como alternativa «si no logran encontrar los hallazgos requeridos»; documentarlas igual es válido, pero no es un permiso general. |

## (4) Cobertura
Con los 9: ≥ 5 hallazgos (9), ≥ 3 categorías (5 de 5), ≥ 1 por módulo (M1 4, M2 2, M3 2) y ≥ 1 por persona (Juan José 2,
Andrés 2, José 2, Camila 2, Daniel 1): **CORRECTO**, siempre que se acepten como genuinos H-04 (efecto nulo, pero salida
incorrecta de una IA con prompt y prueba) y H-09 (error de escritura de código de la IA más un informe que afirmó sin probar).
Ambos tienen prompt literal y evidencia reproducible. Si se descartaran los dos, la meta se seguiría cumpliendo (7; 5 categorías
salvo Código que queda en 2; 3 módulos; pero Daniel quedaría sin hallazgo, y la meta del núcleo «≥ 1 por persona» fallaría).

## (5) Categorías del enunciado
Las cinco del Anexo coinciden con las usadas. Asignaciones coherentes con las definiciones del Anexo: H-01 Matemáticas (pérdida y
derivación), H-02/H-05/H-09 Código (implementación; H-05 el registro lo deja «Código (Conceptos; moderada)»), H-03/H-07 Datos
(características del conjunto; licencia), H-08 Bibliografía, H-04/H-06 Conceptos («desempeño frente a métodos clásicos» en H-06;
H-04 es una fuga de selección, que el Anexo lista bajo Código: «fugas de información». Defendible en Conceptos porque el error es
la idea, no la implementación; anotarlo si el docente lo objeta).

## Marcas `<!-- DISCREPANCIA -->` sin resolver
1. Impacto de H-04 (l. 50 del 12; registro l. 1146): la selección decía «Alto (conceptual; efecto nulo)», el registro «menor». El
   12 deja «Conceptual; efecto nulo en los resultados». La evidencia apoya «menor / efecto nulo»: el contrafactual da el mismo modelo.
2. «20 %» de H-09 (l. 156 del 12; registro l. 43): el 20 % del núcleo (l. 875) es el reporte técnico completo; retirar la cifra es
   correcto. Además, el argumento que la acompañaba en el registro §8 («con la primera cita, todas las referencias APA … habrían
   dejado de imprimirse») tampoco es exacto: con citas y sin marca, el hook de `ba19487` lanza `ErrorReporte` (l. 156-157) y el
   build falla; las referencias no desaparecen en silencio. Así fue como se detectó.
