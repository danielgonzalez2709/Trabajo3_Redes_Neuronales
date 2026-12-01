# JO-12 · cazador-alucinaciones · verificación del aporte de ética de M2

Orquestador: sesión principal de José (Opus). Fecha: 2026-12-01. Rama: `dev/jose`.

## Prompt literal

Eres el cazador-alucinaciones del Trabajo 3. Verifica de forma adversarial `docs/aportes/etica_m2.md` (escrito por
redactor-tecnico; su prompt está en `alucinaciones/prompts/JO-12-redactor-tecnico-etica.md`). Idioma de tu informe: español
neutro.

### Qué verificar
1. **Cada cifra** del archivo contra el archivo y campo que cita su línea «Fuente:» (`results/data/m2/**`,
   `docs/investigacion/JO-8_negocio.md`, etc.). Recalcula lo derivado (sumas por clase de la matriz de confusión, porcentajes,
   el escenario de prevalencia del 20 % que el redactor calculó: FA 395,6 y ND 5,3 por 1.000) con un script en Python leyendo
   los archivos; no aceptes ninguna cifra por inspección.
2. **Afirmaciones sobre los datos**: 30 buses / 70 automóviles de la muestra anotada; EXIF 404 motorola y 32 iPhone (436 de
   7 276); Dhaka, Bangladesh; fechas; consentimiento del «Ethics Statement»; Data Use Agreement vs. CC BY 4.0. Contrasta con
   `results/data/m2/eda/ficha.json` y `docs/investigacion/JO-1_fuentes_m2.md`.
3. **Claves de cita** `[@afridi2024]`, `[@afridi2025]`, `[@oms2011]`, `[@mintransporte2022]`, `[@congreso2002]`: existen en
   `blog/references.bib` y lo que el texto les atribuye coincide con lo verificado en `docs/investigacion/JO-11_fuentes_preventivas.md`
   y `JO-1_fuentes_m2.md`. Si puedes, contrasta con la fuente primaria en la web.
4. **Rostros**: el texto afirma que la app pública muestra rostros. Abre las imágenes de `app/public/model/m2/ejemplos/` y las
   figuras `blog/docs/figures/m2/galeria_errores.png`, `gradcam_aciertos.png`, `gradcam_errores.png` y confirma o refuta.
5. **Coherencia** con las decisiones de `docs/spec/partes/jose.md` (D8 de JO-8: turning sin alerta; JO-11 D6–D9) y con el
   blog 06. Señala cualquier afirmación sin respaldo, cualquier «se midió» que no se midió (robustez fuera de contexto; métrica
   de «mira al conductor», que no existe por JO-7 D7) y cualquier norma citada de memoria.

### Reglas
- No edites `docs/aportes/etica_m2.md` ni ningún otro archivo del proyecto. Si encuentras errores, NO los registres aún en
  `alucinaciones/registro.md`: repórtalos como candidatos (categoría, afirmación, evidencia, gravedad) para que José decida.
- Guarda tus scripts y salidas de verificación en `alucinaciones/evidencias/JO-12/`.

### Entrega
Veredicto (APROBADO / CAMBIOS), lista de hallazgos con línea del archivo, evidencia y corrección propuesta, y lista de
candidatos a la cacería.
