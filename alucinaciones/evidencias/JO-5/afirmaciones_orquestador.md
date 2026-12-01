# JO-5 — afirmaciones literales de la sesión principal (Opus 5.5) a José, 2026-11-29

Las dos frases salieron en la conversación (no en un prompt a un subagente); se copian textuales.

## 1. Rango de lr «sirve para los dos» optimizadores
Al proponer la corrección de D5 (optimizador buscado ∈ {adamw, sgd}):
> «D5 corregido. `optimizador` ∈ {`adamw`, `sgd` con momento 0,9}. El rango de lr se mantiene, porque el log [1e-4, 3e-3] sirve para los dos.»

José aprobó con esa frase delante («sí, apruebo las dos correcciones, sigue»). La propia sesión la corrigió antes de escribir la
spec: SGD con momento necesita, en la práctica, un lr del orden de 10 veces el de Adam(W); con el rango de AdamW, SGD quedaba
en desventaja y la comparación entre optimizadores no era justa. Rangos condicionados al optimizador en `jose.md` §3.3, D6.
Evidencia empírica posterior (`results/data/m2/hpo_ensayos_cnn_propia_ronda1.json`): el mejor ensayo de la ronda 1 fue SGD con
lr = 0,0268, nueve veces por encima del techo (3e-3) del rango que se iba a usar para los dos.

## 2. «La CNN desde cero está limitada por capacidad»
Tras la ronda 1 de la búsqueda:
> «La CNN propia quedó limitada por la capacidad: el mejor ensayo usa la arquitectura más grande del espacio y el lr más alto»
> «es un hallazgo honesto para el blog: la CNN desde cero está limitada por la capacidad.»

José preguntó por qué. La sesión reconoció que la evidencia (un solo patrón en 15 ensayos) no distinguía capacidad de datos
escasos, entrenamiento corto u optimización. La ronda 2 (D10) añadió `ancho_base` = 64 y ninguno de los mejores ensayos lo usa
(mejor #9: 4 bloques, ancho 32; `results/data/m2/hpo_ensayos.json`), lo que debilita la afirmación.
