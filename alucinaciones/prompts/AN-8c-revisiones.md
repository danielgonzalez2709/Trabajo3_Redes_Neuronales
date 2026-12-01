# AN-8c — prompts literales del orquestador (Opus 5.5), 2026-11-30

Reglas comunes: **AN-8** de M1, rama `dev/andres-an8`, último commit. Solo lectura del repositorio: no edites, no hagas commits, checkout, stash, reset ni merge; no corras `python run.py export` ni `run.py notebooks`. Python `.venv/bin/python`. Temporales con `mktemp -d`,
sin heredocs hacia `/tmp`. No corras la suite completa. No afirmes nada (sobre todo «la prueba X falla») sin ejecutarlo y pegar la salida. Fuentes: `alucinaciones/prompts/AN-8.md` (X1–X12 y F1–F4, que mandan), `AN-8a.md`, `AN-8b.md`, `docs/spec/SPEC.md` §4.1, §5.3, §5.4, §5.10 y Anexo
(«Todo debe correr en vivo», «Aplicación web», Sustentación), `docs/spec/partes/andres.md` §3.4b. Cambios: `git diff d4e4ab9 HEAD`.

## Al `revisor-spec`
X1–X12 y F1–F4 una por una: cumple / no cumple → archivo:línea; nada más ni menos. Además: la lista prohibida de §1 no cambió (`git diff d4e4ab9 HEAD --stat`); `app/public/model/m1/*.json` cumplen `validarPronosticos`, `validarOperacion` y `validarCoherenciaM1` (lee el validador, no solo las pruebas);
cada cifra del `aviso` es la de su archivo y la frase es verdadera y entendible; §5.10 (celda 1 parámetros, celda 2 config, predicción, cero lógica, < 2 min) en el notebook 02; los cambios en vivo del núcleo §4.1 sobre `demo.yaml`; los cambios en archivos de Camila y Daniel son los mínimos.
Entrega: APROBADO o RECHAZADO, bloqueantes y menores.

## Al `revisor-calidad`
Claridad para explicarlo y modificarlo en la sustentación (Andrés es principiante), una función = un paso, duplicación con lo existente, docstrings y comentarios ciertos, errores útiles, pruebas frágiles o que no pueden fallar, acoplamiento entre módulos de prueba, tiempo de las pruebas
(`test_demo_m1.py` ≈ 80 s), comportamiento en Windows (rutas, `\n`), qué pasa en el notebook si el profesor pide `modelo.tipo=lstm`, `semillas.n=2` o un cambio inválido. No propongas cambiar decisiones [DECIDIDO]. Ejecuta `pytest tests/test_exportar_pronosticos_m1.py tests/test_export_m1.py tests/test_demo_m1.py
tests/test_notebooks_redes_m1.py`. Entrega: APROBADO o RECHAZADO, bloqueantes y menores con archivo:línea y el cambio mínimo.

## Al `auditor-reproducibilidad` (tras aprobar los dos anteriores)
Solo puedes escribir en una carpeta de `mktemp -d` y en `alucinaciones/evidencias/AN-8/` (guiones y salidas, rutas relativas). (1) `git clone` local de la rama en esa carpeta; entorno nuevo con Python 3.12 y `pip install -r requirements.txt` (aquí sí hay internet); anota el tiempo. (2) En el clon y sin internet (`unshare -rn` si se puede;
si no, dilo): `python run.py export` y `git status` (¿`pronosticos.json` y `operacion.json` idénticos byte a byte? ¿y los de M3?); `python run.py m1 --config configs/m1/demo.yaml` (tiempo < 2 min, MASE, `git status` limpio); `configs/m1/demo_gru.yaml`; un cambio con `--set modelo.unidades=64`; notebook 02 con
`src.comun.notebooks.ejecutar` (tiempo, peso). Un solo proceso con torch a la vez. (3) `pytest` de `test_exportar_pronosticos_m1.py test_export_m1.py test_no_network.py test_demo_m1.py test_notebooks_redes_m1.py test_notebooks_m1.py test_juguetes_app.py` en el clon. (4) ¿Hay rutas absolutas, nombre de usuario o dependencias no declaradas
en lo versionado por AN-8? Entrega: REPRODUCIBLE o NO, tabla de tiempos, y diferencias con su evidencia. Borra el clon al terminar.
