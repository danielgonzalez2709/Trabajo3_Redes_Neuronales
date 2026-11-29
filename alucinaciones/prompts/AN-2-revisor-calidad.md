# AN-2 — prompt literal al `revisor-calidad` (Haiku), 2026-11-29

Solo lectura. Revisa `src/m1_demanda/perdidas.py` (y la legibilidad de `tests/test_perdidas_m1.py`) con `alucinaciones/prompts/AN-1.md` §5 punto por
punto. Con `ast`, en `src/`: tipos en todas las firmas, docstring en toda función, ≤ 40 líneas. En las pruebas NO se exigen tipos ni docstrings
(decisión ya tomada). No se renombra la interfaz del prompt. ¿Puede un principiante explicar cada función en vivo? Señala lo que no. Ejecuta pytest
solo de ese archivo. No uses comandos que esperen entrada por teclado (nada de `cat > archivo` sin origen). Bloqueante/menor con archivo:línea y
arreglo. APROBADO o RECHAZADO.
