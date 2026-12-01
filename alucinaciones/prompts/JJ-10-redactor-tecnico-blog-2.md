# JJ-10 — prompt literal al redactor-tecnico del blog, 2.ª vuelta (hallazgos de R1), 29-nov-2026

```text
R1 (auditor-entregables) no aprobó el blog 07 por dos huecos tuyos. Corrígelos en blog/secciones/07-m3-recomendacion.md (único
archivo; mismas reglas que antes: sin entrenar, sin commits, CRLF, cifras solo de results/):
B2. La tabla m3-resultados-grupo no trae la red. Agrega la columna «Red de dos torres» con NDCG@5 y Recall@10 por grupo («pocas» y
    «muchas»), media ± desviación, de results/data/m3/metricas_por_grupo.json (`modelos.red.<grupo>`), y ajusta su Fuente y, si
    hace falta, la frase que la cita (sin cambiar conclusiones; H-M3-9 ya usa estas cifras: compruébalas).
B3. La regla de comparación justa del enunciado pide «media, desviación estándar, mejor y peor valor de cada métrica». Hoy mejor y
    peor solo están para NDCG@5 en m3-sintesis. Agrega UNA tabla nueva, numerada, con título y fuente, citada en el texto donde se
    presentan los resultados de la red frente a las referencias (subsección «Red neuronal de dos torres», junto a
    m3-resultados-red), con el mejor y el peor valor entre las 30 semillas de cada métrica de prueba para los cuatro modelos:
    Precision, Recall y NDCG con K ∈ {1, 3, 5, 10}, cobertura@K y acierto por lugar con K ∈ {1, 3} (de summary.json,
    `modelos.<modelo>.metricas.<métrica>.mejor` y `.peor`; formato «mejor / peor», cuatro decimales). Si es muy ancha, pon una fila
    por métrica y K y una columna por modelo. Agrega en la Fuente de m3-resultados-k, m3-resultados-red y m3-resultados-grupo
    una nota de que el mejor y el peor están en esa tabla (y, para los grupos, agrega mejor/peor en la propia tabla de grupos si
    cabe; si no, en la nueva).
N5 (cosmético). El id m3-calificaciones se usa para una figura y una tabla: renombra la tabla a m3-calificaciones-frecuencia y
    actualiza sus citas.
Luego corre la construcción estricta (con -d a una carpeta temporal fuera del repo) y `.venv\Scripts\python -m pytest -q
tests/test_blog.py`, y devuelve la salida real, las tablas nuevas tal como quedaron y cualquier cifra que no coincidiera.
```
