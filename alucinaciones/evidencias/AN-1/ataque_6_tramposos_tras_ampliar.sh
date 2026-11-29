#!/bin/sh
# Auditor AN-1: las pruebas de detección añadidas (sección 4 de test_fuga_m1.py). Uso: desde la raíz.
.venv/bin/python -m pytest -q -v tests/test_fuga_m1.py -k "detecta or huecos or disco or temporada or toda_vacacion or config_de_las or calendario_real"
