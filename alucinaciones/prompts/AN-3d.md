# AN-3d — prompt literal del orquestador al `implementador-experto` (mismo agente de AN-3a), 2026-11-29

Últimas correcciones de AN-3 (mismas reglas: sin commits, sin suite completa, pruebas primero, sin cambiar la sección 6 de `test_fuga_m1.py`):
1. **B8 [DECIDIDO, Andrés].** `weight_decay` no se aplica a `theta_ruta`: dos grupos de parámetros en `_crear_optimizador` (Adam y SGD). Pruebas: con
   pérdida que no depende de θ (Poisson) y weight_decay enorme, θ no cambia bit a bit y otro peso sí; los dos grupos cubren TODOS los
   parámetros sin repetir. Actualiza docstrings y el comentario de `base.yaml`.
2. **Prueba de R9 frágil** (`alucinaciones/evidencias/AN-3/auditor_6_salida_r9*.txt`): con lr 0,01 y 4 épocas la tramposa solo se delata en 15 de 20
   semillas. En `CFG_RED_CURVA` usa lr 0,03 y 25 épocas (19–20 de 20; semilla 2026 → (24, 5) y (24, 3)), solo para la tramposa de R9; que
   las otras tramposas sigan con la config rápida. `assert` de que la diferencia de épocas sea >= 2, no solo distinta, para que avise antes de
   volverse frágil. Como cambió el optimizador (punto 1), vuelve a medir. Reporta cuánto suma a la batería (tope ~30 s; si pasa, propón).
3. `test_serie_constante_desviacion_uno_y_log_escala_cero` depende del redondeo: que no exija `std > 0` para la serie; agrega un caso directo de
   `_estandarizacion` con escalas que difieren en el último bit (desviación entre 0 y `DESVIACION_MINIMA`).
4. `arquitectura()` corre un forward fuera de `hilos_fijos` (no cambia nada escrito): envuélvelo, y `perdida_de` también, para que el docstring de
   `hilos_fijos` sea verdad; o matiza el docstring si no es posible.
5. Menores de calidad: parte las líneas de más de 130 caracteres de `redes.py` y `ventanas.py`; fixture `con_hilos` → `cambiar_hilos`.
Entrega: cambios por punto, salida real de ventanas + redes + fuga con tiempos, y métricas de validación de MLP y GRU por defecto (carpeta temporal).
