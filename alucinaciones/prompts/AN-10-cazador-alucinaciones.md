# AN-10 — prompt a `cazador-alucinaciones` (Opus), 2026-12-01

## Prompt

Verifica `blog/secciones/12-caceria.md` (cacería consolidada, AN-10, rama `dev/andres-an10`): cada afirmación, cifra, ruta, enlace y cita
debe tener respaldo en `alucinaciones/registro.md` (entradas H-01…H-09, ya numeradas) y en la evidencia que ese registro cita
(`alucinaciones/evidencias/…`, `alucinaciones/prompts/…`, `tests/…`). No edites nada del blog ni del registro; documenta en
`alucinaciones/evidencias/AN-10/cazador.md` (puedes escribir solo ahí) un veredicto por hallazgo H-01…H-09 y por cada bloque («Criterio»,
«Patrones», «Verificaciones que salieron correctas»): afirmación, fuente donde consta, CORRECTO / INCORRECTO / SIN RESPALDO, y probable origen.
Comprueba en especial: (1) que cada enlace `blob/main/…` apunta a un archivo que existe en el repo (los de `alucinaciones/prompts/` y
`alucinaciones/evidencias/` del repo local; ojo: los archivos nuevos de AN-9 no estarán en `main` hasta fusionar el PR #42); (2) las cifras de
cada hallazgo contra la evidencia (p. ej. σ_max 2,871; 8 de 20 ensayos; máx |X| 6,45e-23; 129 pares y 37 train–prueba del CSV; 0,8155/0,5295/0,4410;
22 de 30 en r ≈ 0,163; 1,0027 en r = 0,2121 de `alucinaciones/evidencias/AN-9/vm_04_razon_costo_salida.txt`; los 4 hallazgos que dicen haber
nacido en el prompt del orquestador: H-01, H-04, H-05, H-06: ¿lo dice así el registro?); (3) la sección «Verificaciones que salieron correctas»:
cada una (JJ-9 R2 41 entradas, Bergsma/Hu/Rendle, JJ-1 R3 279/279, JO-1 39/39, JJ-10 36 y 72 celdas, CA-10g) consta en el registro o en su
evidencia; (4) que la tabla de cobertura y la afirmación «≥ 5 hallazgos, ≥ 3 categorías, ≥ 1 por módulo y por persona» sea cierta con los 9;
(5) las categorías del enunciado (Matemáticas, Código, Datos del mundo real, Bibliografía, Conceptos) y el módulo/persona de cada uno.
Hay 2 marcas `<!-- DISCREPANCIA -->` sin resolver (impacto de H-04; «20 %» de H-09): dilas en tu informe. No toques los 13 candidatos de AN-9.
Reporta al final una lista numerada de hallazgos con la corrección propuesta.
