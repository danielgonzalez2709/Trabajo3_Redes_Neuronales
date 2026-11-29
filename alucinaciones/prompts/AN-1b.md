# AN-1b — prompt literal al `implementador-experto` (Opus): correcciones tras revisor-calidad y auditor-fugas, 2026-11-29

Corrige AN-1. Mismas reglas de AN-1a (sin commits, sin tocar archivos ajenos, `referencia.py` intacto). Prueba primero en cada cambio de
conducta. Editas solo `src/m1_demanda/evaluacion.py`, `configs/m1/evaluacion.yaml`, `tests/test_evaluacion_m1.py`, `tests/test_fuga_m1.py`.

Conducta (D1 y A2 se podían saltar; evidencia del auditor-fugas en `alucinaciones/evidencias/AN-1/`):
1. `metricas`: `fin_escala` solo admite `fin_entrenamiento` (defecto) o `fin_busqueda`; otro → ValueError.
2. `metricas`: con `fin_busqueda` los orígenes de `pred` deben ser exactamente `origenes_validacion`; con `fin_entrenamiento`,
   exactamente `origenes_prueba`. Si no → ValueError que diga cuáles sobran o faltan. `evaluar_origen_rodante` no cambia.
   Las pruebas que usaban otros orígenes se adaptan construyendo su propia `Particion`, sin debilitar lo que comprueban.
Docstrings falsos (verificado: `ReentrenaEnCadaOrigen` escapa en `salida_2.txt`, línea 8): `tests/test_fuga_m1.py`, punto 1 («un modelo
que los estime con fechas > fin_entrenamiento queda descubierto») y `evaluacion.py` línea 16. Escribe qué detecta la perturbación y qué no.
Calidad:
3. Tipos en TODAS las firmas (parámetros y retorno), comprobado con `ast`; `modelo` con un `Protocol` `Pronosticador` local
   igual al del núcleo §5.3.
4. Docstrings completos (ecuación, NaN, errores, referencia o `TODO(cita)` o «definición: D# de andres.md») en mae, rmse, mase, cobertura;
   docstring en toda función privada que no lo tenga.
5. Importa de `referencia.py` `COLUMNAS_SERIE`, `COLUMNA_MASCARA` y `DIAS_SEMANA` en vez de redefinirlas (conserva el nombre
   `PERIODO_ESTACIONAL = DIAS_SEMANA`). Declara que 7 y 365 son definiciones fijas (D4/A4), no parámetros de ajuste.
   Renombra `_validar_tramos` (choca con el de referencia.py), `_tramo_contiguo` y `_preparar` a lo que hacen; parte `_validar_contrato`.
   NO renombres `yhat`/`qhat` (son de la interfaz).
6. Pruebas: asertos con mensaje exacto en vez de `match="m"`/`"q"`/`"media"`/`"serie"`; casos para dispersión con < 2 datos y para
   `_origenes_validacion`; ≥ 5 casos propios de `mae`. En la config, ruta relativa en el ejemplo de `--set`.

Las cinco salidas de `results/data/m1/evaluacion/` deben quedar byte a byte iguales (demuéstralo con SHA-256 antes y después).
Informe: qué cambió, rojo→verde real, pytest de los dos archivos + `test_referencia_m1.py`, SHA-256, y lo que no hiciste.
