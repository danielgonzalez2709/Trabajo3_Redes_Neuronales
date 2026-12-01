# Prompt CA-10d — redactor-tecnico (Sonnet) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/redactor-tecnico.md` (léelo). Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales,
rama dev/camila, `.venv/bin/python`. **Prohibido git add/commit/push/stash/checkout.** No corras `run.py` ni la suite
completa. Edita SOLO `blog/secciones/05-m1-operacion.md` (y `blog/references.bib` si de verdad hace falta una entrada que ya
esté citada en el repo con fuente; nunca inventes una referencia).

## Tarea
Llenar los marcadores `<!-- pendiente: Camila (CA-6, …) -->` de la sección 05 (líneas ~329–430: flota de los 30 días,
nómina, temporada alta frente a semana normal, recomendación propia/arrendada/convenio, limitaciones con datos) con los
resultados de CA-6, y quitar los textos «resultado pendiente» que ya no aplican. Mantén estilo, notación y la sintaxis
de figuras (`::: figura`), tablas y citas (`[@clave]`) que ya usa el archivo y el resto del blog.

## Fuentes de los números (únicas; todo número del texto debe salir de aquí, cítalas en el pie)
`results/data/m1/negocio/resumen.json`, `flota_30d.csv`, `nomina_semanal.csv`, `temporada_alta.csv`, `sensibilidad.csv`;
`configs/m1/negocio.yaml`; `src/m1_demanda/negocio.py` (docstring). Figuras ya generadas:
`blog/docs/figures/m1/m1_flota_conductores_30d.png` (flota y conductores por día, q0.9) y
`blog/docs/figures/m1/m1_sensibilidad_flota.png` (sensibilidad ±10 %). Modelo = la red de `results/data/m1/mejor_red.json`
(GRU, elegida por MASE de validación de AN-4/AN-5); no describas la red: eso es de la sección 04 (Andrés).

## Decisiones de Camila [DECIDIDO] que el texto debe reflejar
- Horizonte = origen 2023-12-01, 30 días (2-dic a 31-dic de 2023), pronósticos de prueba. Variante principal q0.9
  (`operacion.cuantil`), `punto` como contexto.
- Temporada alta = días `fin_de_anio` del horizonte (10 al 31 de dic; Res. 264/2020 art. 8, ya citada en la sección).
  Semana normal = 20–26 nov de 2023 (sin festivo, puente ni vacaciones escolares en las 5 ciudades), pronosticada desde
  el origen 2023-11-17 porque el horizonte de diciembre no contiene ninguna semana normal (del 4 al 9 hay vacaciones
  escolares y el 8 es festivo). Adicionales = máximo frente a máximo (pico diario de vehículos; N\* de las semanas
  completas). TOTAL = suma de los máximos por corredor: sobreestima la flota simultánea si los picos no coinciden.
- Recomendación (cualitativa, sin costos en pesos: no hay fuente oficial de costos): flota propia = propia o vinculada
  hasta la capacidad máxima (≤ mínima + 20 %, Dec. 1079 art. 2.2.1.4.7.2); arrendada = servicio especial en alta demanda
  (art. 2.2.1.6.3.5 mod. Dec. 1048/2026; Res. 264/2020); convenio = figura estable (≤ 2 años, ruta completa). Usa las
  citas que ya están en la sección. Apóyala en los adicionales por corredor (q0.9 y punto) y en la sensibilidad. Di que
  es una recomendación condicionada a los supuestos, no una optimización de costos.

## Precisiones de los verificadores (obligatorias)
1. «Flota con la demanda q0.9 de cada día», NUNCA «flota con 90 % de confianza»: los cuantiles no se suman y el máximo
   de muchos días tiene otra probabilidad de excedencia.
2. Sensibilidad: `ocupacion_objetivo` y `capacidad_pasajeros` empatan por identidad (los despachos dependen del producto
   cap_ef·ρ_r y el tope min(1,·) no actúa: ρ_r máx. 0,903). `horas_operacion_h` solo COINCIDE con ellas en los máximos de
   vehículos (los redondeos anidados difieren ±1 en ~20 de 90 días): no la presentes como equivalencia. En conductores las
   horas dan 0 %. No digas que la ocupación es «el» parámetro más influyente sin mencionar el empate.
3. Ceros por escalones (`jornada_efectiva_h` −10 %, `umbral_segundo_conductor_h`, `tiempo_recorrido_h` +10 %): explica
   que las ecuaciones tienen pisos y techos y ±10 % no cruza el escalón; −10 % del recorrido sí lo cruza en Pasto–Ipiales.
   El +10 % del recorrido deja el ciclo de Bogotá–Cali en exactamente 2t (sin alistamiento): escenario poco coherente.
4. Dos escenarios quedan fuera de rango y no tienen totales: jornada efectiva +10 % (7,7·6 = 46,2 h > 42 h semanales) y
   tiempo de ciclo −10 % (19,8 h < 2·10 h en Bogotá–Cali). Dilo.
5. Limitaciones con datos: contraste ex post con la demanda observada del mismo horizonte (`contraste_observado`):
   en Bogotá–Sogamoso el q0.9 da 115 vehículos y lo observado exigía 139 (el punto, 80). Relaciónalo con la limitación
   de demanda censurada / cambio de régimen ya descrita en el blog (sin inventar cifras de cobertura que no estén en un
   archivo; si citas la cobertura del P90 de esa ruta, toma el número de `results/data/m1/summary.json` y cita el archivo).
6. No inventes nada. Si una frase necesita un dato que no está en los archivos, deja `TODO(dato-faltante)`.

Al final corre `.venv/bin/mkdocs build --strict -f blog/mkdocs.yml` (o el comando que use el repo; búscalo en
`blog/` o `tests/test_blog.py`) y `.venv/bin/python -m pytest -q tests/test_blog.py`. Reporta: marcadores llenados,
cada número usado con su archivo de origen, figuras y tablas nuevas con su número, `revisar:`/`TODO` que dejaste, salida
del build y de las pruebas.
