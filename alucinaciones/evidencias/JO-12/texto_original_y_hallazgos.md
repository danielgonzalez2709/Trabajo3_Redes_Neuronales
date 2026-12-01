# JO-12 · texto original del redactor y hallazgos del cazador

Fragmentos literales de `docs/aportes/etica_m2.md` tal como los entregó redactor-tecnico (Sonnet), antes de la corrección. Los
leyó la sesión principal con `sed -n '115,119p;152,157p;178,191p'` el 1-dic-2026 y los corrigió antes del primer commit
(`e3cb6e2`), por eso no están en git. Hallazgos de cazador-alucinaciones (prompt `alucinaciones/prompts/JO-12-cazador-alucinaciones.md`).

## H-1 (Datos, menor) — lo declarado por la fuente presentado como hecho

Original, l. 117–118:
> conjunto hereda el optimismo) y el hecho de que solo hay dos teléfonos y un país. No se afirma ningún resultado fuera de este

Original, l. 180:
> cifras de este trabajo vienen de un conjunto de otro país con otros teléfonos (la cámara de la empresa se supone como la del

Por qué es un error: dos teléfonos y un país es lo que declara la fuente (`docs/investigacion/JO-1_fuentes_m2.md`); el EXIF solo
existe en 436 de 7 276 imágenes y el 91 % son de 640 × 480 sin EXIF (`results/data/m2/eda/ficha.json`, `conteos.exif`).
Corrección: «según declara la fuente … (no verificado para las imágenes de 640 × 480, que son la mayoría y no traen EXIF)».

## H-2 (Conceptos / normativa, menor) — atribución mezclada del PESV

Original, l. 189–190:
> políticas y capacitación [@oms2011]; el Plan Estratégico de Seguridad Vial exige a las empresas con flotas superiores a diez
> vehículos un programa de prevención de la distracción [@mintransporte2022]; y el Código Nacional de Tránsito prohíbe el uso del

Por qué es un error: la obligación de tener PESV para flotas de más de diez unidades es de la Ley 1503 de 2011, art. 12; el
programa de prevención de la distracción es un programa mínimo del Anexo de la Resolución 40595 de 2022
(`docs/investigacion/JO-11_fuentes_preventivas.md`, l. 41 y M-2/M-3).

## H-3 (Conceptos, menor) — generalización de Grad-CAM

Original, l. 153–154:
> el conjunto no trae anotación de dónde está el conductor, el teléfono o el fondo): en el ajuste fino los mapas de los aciertos se
> concentran en la zona del conductor (tronco, brazos, manos y cabeza) y en las imágenes de teléfono sobre la mano que lo sostiene; en

Por qué es un error: en `blog/docs/figures/m2/gradcam_aciertos.png` el mapa del ajuste fino de m2_01031 cae sobre el parabrisas.
Probable origen: el blog 06 (l. 789–791) hace la misma generalización sin excepción.

## Verificación de cifras
`verificar_etica_m2.py` → `salida_verificacion.txt`: 54 comprobaciones; la única «FALLA» (fuga 94,13 % frente a «94 %») es
redondeo correcto marcado por una tolerancia estricta del script.
