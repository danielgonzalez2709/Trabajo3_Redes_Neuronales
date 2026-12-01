# JO-9 — cuarta vuelta al `implementador` (Sonnet), 2026-12-01: correcciones de revisión

Origen: revisor-spec (2.ª pasada, APROBADO CON MENORES: M1–M3) y revisor-calidad (CAMBIOS REQUERIDOS: B1 y N1–N8;
`alucinaciones/prompts/JO-9-revisor-calidad.md`). M1/N4 (`servido.test.ts`, título y redundancia con `validarMetaM2`) y el
comentario de `paridad_onnx.test.ts` ya los resolvió la sesión principal: no toques `app/`.

## Prompt

Cuarta vuelta de JO-9 (mismo repositorio, rama `dev/jose`, sin commits). Español neutro. Refactor SIN cambiar comportamiento:
las salidas de `app/public/model/m2/` y `results/data/m2/exportar/resumen.json` deben quedar byte a byte iguales (salvo tiempos
del resumen). Las pruebas actuales son la red; agrega pruebas solo donde se pide.

1. B1 (bloqueante, explicabilidad): parte `main` de `src/m2_conduccion/exportar.py` (l. ~233-373) en funciones con nombre:
   `_umbral_jo8`, `_escribir_ejemplos`, `_escribir_casos`, `_armar_meta`, `_armar_resumen` (o nombres equivalentes, claros);
   `main` queda como una secuencia corta de llamadas (≈ 25 líneas) en el orden del docstring; mueve `config_agrupacion` e
   `_imprimir` arriba con los auxiliares y deja `main` al final del archivo.
2. M2/N3: todo lo que puede fallar se comprueba ANTES de escribir nada en `carpeta_app`: en `validar()`, que el zip y
   `origen.csv` existen (mensaje con `scripts/descargar_m2.py`), y que `casos.n <= len(clases)`. Prueba nueva: con el zip
   ausente la etapa falla y `carpeta_app` (temporal) queda vacía/intacta.
3. M3/N5: cabecera de `configs/m2/exportar.yaml` con «Requisitos»: `models/m2/ajuste_fino.pt` (`scripts/descargar_pesos_m2.py`),
   el zip crudo en `data/raw/m2/` (`scripts/descargar_m2.py`), y `results/data/m2/{interpretabilidad,alertas}/resumen.json`
   (JO-7 y JO-8); y que `run.py export` también la ejecuta.
4. N6: `exportar_onnx` sin valores por defecto que dupliquen la config; el filtro de advertencias limitado por mensaje (no todo
   `UserWarning`); parte la l. ~115 de `opset_declarado`.
5. N7: reescribe la l. ~182 (`por_indice_clase`) de forma legible (`next(...)` o un diccionario armado en el bucle) y que el
   docstring diga «el primer ejemplo de cada clase elegida».
6. N8: confirma que `test_lo_versionado_en_la_app_si_es_el_modelo_real_es_coherente_con_su_resumen` solo compara huellas de lo
   servido con el resumen (no reexporta); si reexporta, cámbialo a solo huellas.
NO hagas N1 ni N2 (tocan `alertas.py`, `interpretabilidad.py`, `datos.py`): quedan como pendientes.

Corre: `.venv/bin/python run.py m2 --config configs/m2/exportar.yaml`; `git diff --stat app/public/model/m2` (debe estar igual
que antes de tu cambio: compara SHA-256 antes y después); `.venv/bin/python -m pytest tests/test_exportar_m2.py
tests/test_no_network.py -q`; `PATH=~/.nvm/versions/node/v22.16.0/bin:$PATH npm --prefix app test`.

Entrega: longitud de `main` y de cada función nueva, SHA-256 antes/después de `app/public/model/m2/*`, salidas de las órdenes.
