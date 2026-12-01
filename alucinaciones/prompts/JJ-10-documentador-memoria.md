# JJ-10 — prompt literal al documentador (MEMORIA), 30-nov-2026

```text
Eres el documentador de JJ-10 (M3). Repositorio C:\Repositorios\Trabajo3_Redes_Neuronales, rama dev/juanjose. NO hagas commits.
ÚNICO archivo que editas: docs/MEMORIA.md (≤ 150 líneas). No borres nada de otros integrantes; solo actualiza lo de Juan José /
M3 y agrega una línea arriba en la bitácora. No inventes: usa solo lo de abajo.
Hechos de JJ-10 (29–30-nov, dev/juanjose, sin PR todavía; los commits los hace Juan José):
- Estado (nueva viñeta «M3 cierre (JJ-10)»): blog 07 final con «Discusión y aprendizajes de M3» (respuesta: la red no aporta
  acierto medible; Recall@10 0,0098 ± 0,0034 frente a 0,0100 del azar; 52 192 parámetros, 7 veces la MF, y 100,08 s, 3,4 veces;
  concentra como la popularidad; el aporte es el método) y 12 aprendizajes; tablas nuevas m3-sintesis y m3-mejor-peor, la red en
  m3-resultados-grupo; rutas fuera de las frases; quedan 3 `revisar` (canal y momento del caso de uso; efectos mínimos de JJ-2;
  diagnósticos y semilla de JJ-3). notebooks/05_m3.py + .ipynb (36,4 s; compara con results/data/m3/summary.json vía
  src/m3_recomendacion/notebook.py). Demo 22–33 s; los 4 --set cambian la red. `en_el_limite` ya no se aplica a H-M3-7..9
  (negocio.py, eda.yaml, hipotesis.json y hipotesis_modelado.json regenerados; veredictos iguales). docs/aportes/etica_m3.md
  (para Camila) y docs/aportes/hallazgos_m3.md (para Andrés: 20 candidatos de M3, 8 Matemáticas / 5 Código / 4 Datos / 3 Conceptos
  / 0 Bibliografía; recomienda licencias JJ-1b, MF colapsada JJ-4 y regla de veredicto JJ-2). README de M3 actualizado.
  Revisores: auditor-entregables (2 vueltas, APROBADO; B1 referencias → JJ-9), revisor-spec APROBADO (4 menores), cazador (3
  vueltas, APROBADO). Suite: 2 352 pasadas, 4 saltadas, 1 fallida (la de M1 solo en Windows).
- Decisiones vigentes: agrega a «M3 negocio» el bloque [DECIDIDO, Juan José, 29-nov] de juanjose.md §3.3 (lo [PROPUESTO] de JJ-6
  queda decidido; comprobación de la campaña en prueba solo chequeo secundario; quinto usuario de relleno; «contenido +
  popularidad» como decisión de diseño; en_el_limite no aplica a H-M3-7..9 y se reporta la sensibilidad; dos cifras del acierto por
  lugar de la MF con K = 3) y quita de la línea [PROPUESTO, pendiente de Juan José] la parte de JJ-6.
- Avisos: `run.py figures` regenera con otro tamaño las 4 figuras del descriptivo de M3 y cambia la de M2 (frontera_duplicados) y
  las de results/figures/m1/ aunque los datos no cambien: se restauraron con git checkout; no versionarlas sin revisar.
  Las cifras del bootstrap pareado del blog 07 (1,25 y 1,54 errores estándar) salen de alucinaciones/evidencias/JJ-10/, no de
  results/.
- Pendientes de Juan José: PR de JJ-6 + JJ-10; decidir los 3 `revisar` del blog 07, los 5 de etica_m3.md y el menor 4 de R2 (blog
  y ética describen la forma de los correos, «nombre + dominio»: ¿solo conteos, D6?); si las cifras del bootstrap pareado deben
  pasar a results/ (etapa de negocio); JJ-9 (referencias: Hu 2008, Rendle 2009, Romano 2006, Bergsma 2013, Optuna/TPE, Gini/HHI,
  Holm, NDCG/Recall/cobertura, t-SNE, Wilson, Jeffreys); hardware de los tiempos (TODO(dato-faltante)). Quita de pendientes lo de
  JJ-6 ya decidido.
- Cacería: 5 candidatos «H-?? (JJ-10)» (uno repite el de JJ-5 de los fríos; uno lo introdujo el propio cazador) — agrégalos a la
  viñeta de candidatos M3.
- Bitácora (arriba): «2026-11-30 · Juan José · JJ-10 ✅: cierre de M3 (discusión y aprendizajes del blog 07, notebook 05, demo con
  los 4 --set, en_el_limite fuera de H-M3-7..9, ética para Camila y hallazgos para Andrés); R1–R3 aprobados; 5 candidatos.»
Comprueba al final que el archivo tiene ≤ 150 líneas y devuelve el diff resumido.
```
