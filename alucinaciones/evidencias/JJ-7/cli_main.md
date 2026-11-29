# JJ-7 — evidencia: `python -m src.m3_recomendacion.exportar --app <carpeta>` ignoraba las opciones

- **Código del implementador (Sonnet), `src/m3_recomendacion/exportar.py`, antes de la corrección:**

  ```python
  def main(argv: list[str] | None = None) -> int:
      """``run.py export`` (sin argumentos) escribe en las rutas por defecto; las opciones sirven para pruebas."""
      ...
      a = p.parse_args([] if argv is None else argv)      # ``run.py export`` llama main(None): no leer sys.argv
  ...
  if __name__ == "__main__":
      raise SystemExit(main())
  ```

  El bloque `__main__` llama `main()` → `argv=None` → `parse_args([])`: las opciones `--modelo`, `--datos`, `--app` y
  `--embeddings-2d` que el docstring anuncia se descartan en silencio y se escribe en las rutas versionadas.
- **Cómo se detectó:** el revisor-spec (R1) corrió `python -m src.m3_recomendacion.exportar --app <scratch> --embeddings-2d
  <scratch>` para probar el determinismo sin tocar el repositorio y la llamada sobrescribió los 4 JSON de
  `app/public/model/m3/` y `results/data/m3/embeddings_2d.json` (mismo contenido, por suerte: la exportación es determinista).
  Lo reportó como su hallazgo 1 (`alucinaciones/prompts/JJ-7-revisor-spec.md`).
- **Corrección (orquestador):** `raise SystemExit(main(sys.argv[1:]))`; `main(None)` sigue sin leer `sys.argv` (lo llama
  `run.py export`, cuyo `sys.argv` es el de run.py).
- **Verificación (orquestador, 2026-11-28):** con la corrección, `python -m src.m3_recomendacion.exportar --app <scratch>/app
  --embeddings-2d <scratch>/e2d.json` escribió solo en el scratch; las fechas de modificación de `app/public/model/m3/*.json` no
  cambiaron y los SHA-256 del scratch y del repositorio coinciden (`casos_paridad` 827a09c0…, `destinos` caf3b3f6…,
  `perfil_nuevo` 4c1d7c84…, `usuarios` b3ae4201…, `embeddings_2d` 4c42629b…). R1 lo confirmó en su 2.ª vuelta.
