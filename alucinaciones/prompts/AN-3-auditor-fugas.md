# AN-3 — prompt literal al `auditor-fugas` (Opus), 2026-11-29

Auditoría adversarial de AN-3 (rama `dev/andres`; sin commits; Python: `.venv/bin/python`; sin internet). Lee: `docs/spec/SPEC.md` §0.9,
§5.1–§5.3; `docs/spec/partes/andres.md` §3.0–§3.4 (tu lista de AN-1 está en §3.1); `src/m1_demanda/{ventanas,redes,evaluacion}.py`,
`configs/m1/{base,demo}.yaml`, `tests/test_{fuga,ventanas,redes}_m1.py`. Intenta ROMPERLO:
1. Tu lista de §3.1 punto por punto: fábricas en `FABRICAS`, origen = `fin` en las dos fases, `fin` inmutable y usado para cortar, caja blanca
   de ventanas, nada antes de 2021-06-01, rellenos solo con el pasado, `eval()` al pronosticar, sin cachés globales ni lecturas de
   disco, una sola `Particion` desde la config.
2. B1 (k₀), B2 (respaldo) y la estandarización de log-escala: ¿solo datos <= `fin`? ¿Al entrenar se usa alguna vez el respaldo?
3. `curva_de_aprendizaje`: ¿entra algo > `fin_entrenamiento`? ¿algún objetivo de validación influye en pesos, k₀ o normalización (y no
   solo en la elección de la época)? ¿el orden o la validación consumen números aleatorios (R10)? ¿`main` puede tocar la prueba, también
   con `--set` (p. ej. `datos.fin_busqueda`, `particion.validacion.ultimo_origen`)?
4. Regla 0.9: vacaciones en TRAIN y en el decodificador; `especial` de la ventana; el calendario de los objetivos > `fin`.
5. Bit a bit: dos procesos distintos, `pronosticar` repetido, otro orden de orígenes, filas de la serie desordenadas, global RNG alterado entre
   `ajustar` y `pronosticar`, 1 y 4 hilos de torch (reporta lo que pase; no es fuga pero importa para AN-5).
6. Mutaciones en copia temporal (en tu scratchpad o `mktemp -d`): quitar cada corte por `fin`, ignorar `conocible_desde`, rellenar hacia
   atrás, usar el respaldo al entrenar, estandarizar con validación, `train()` al pronosticar. ¿Las pruebas fallan de verdad? Tramposos NUEVOS
   que escapen a la batería.
Puedes AGREGAR pruebas solo a `tests/test_fuga_m1.py` (en verde y rápidas: la batería ya subió de 46 a 128 s; no la alargues más de ~15 s); no
edites nada más. No corras la suite completa (`test_no_network.py` reescribe archivos ajenos). Scripts y salidas en
`alucinaciones/evidencias/AN-3/`, que se puedan volver a correr desde la raíz. Salida: tabla riesgo | evidencia | veredicto | corrección;
bloqueante o no; CANDIDATO A HALLAZGO solo con evidencia; lista breve de lo que AN-4 y AN-5 deben cumplir. No uses comandos que esperen
entrada por teclado.
