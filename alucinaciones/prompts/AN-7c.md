# AN-7c — prompt literal del orquestador (Opus 5.5) al `implementador` (continuación de AN-7a), 2026-12-01

Corrige lo que pidió `revisor-calidad` en la copia `…/Trabajo_3/t3-an7` (mismas reglas de AN-7a: solo esa copia, sin commits, sin `run.py figures`, sin suite completa). **No abras `m1_valor_curva_costo.png`** (Andrés negó su lectura). No toques `docs/`, `alucinaciones/` ni los resultados salvo regenerarlos.
1. (Bloqueante) `valor_pronostico.main` es demasiado larga: pártela en funciones de módulo de un solo paso (p. ej. `cargar_entradas`, `calcular_series`, `comparar_redes`, `armar_resumen`, `escribir_salidas`), sin closures; `main` debe leerse como la lista de pasos (≤ ~30 líneas). Ninguna función > ~45 líneas.
2. `NamedTuple Punto(sobrantes, sin_atender_B)` en vez de tuplas con `[0]`/`[1]`, y `costo_de(r, punto)`; un solo helper para el costo de un `Resultado`. Sin lambdas con `# noqa: E731`.
3. `figs_m1_valor.py`: un booleano explícito en vez de usar el ancho de línea como bandera; en `fig_curva_costo`, deja margen arriba (p. ej. `ax.margins` o `ylim` ampliado) para que las etiquetas r* no toquen el borde.
4. Pruebas: la de figuras comprueba además que el PNG es válido y que los textos esperados están en la figura (títulos, «supuesto, sin cifra oficial», r*); la de «generado» usa una lista de claves prohibidas en vez de una subcadena.
5. No cambies ningún resultado ni formato de salida: corre el módulo en `mktemp -d`/`valor_pronostico` y demuestra con `cmp` que los 6 archivos son idénticos byte a byte a los versionados. Regenera las figuras con `python -c "from src.viz import figs_m1_valor as f; print(f.generar())"`.
6. Nota: tu duda 1 era incorrecta: `src/comun/cli.py:_figures` recorre todos los `src/viz/figs_*.py`; quita cualquier frase del código o las pruebas que diga lo contrario.
7. `pytest tests/test_valor_pronostico_m1.py tests/test_no_network.py -q` y pega la salida. Borra `/tmp/prof.out`, que creaste tú. Informe conciso.

## Corrección (enviada tras el lanzamiento)
Punto 7: no borrar `/tmp/prof.out`; Andrés no lo ha pedido.
