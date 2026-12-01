"""Copia al video individual de Daniel los fragmentos de código REALES que se muestran en pantalla.

Lee cada archivo del repositorio en el rango de líneas indicado y escribe video/public/individual/codigo.json. Si un
archivo cambia, se vuelve a correr y el video muestra el código vigente (nada se escribe a mano).
Uso: python video/scripts/codigo_individual.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "video" / "public" / "individual" / "codigo.json"

# id: (archivo, primera línea, última línea, líneas resaltadas)
FRAGMENTOS = {
    "residuo": ("src/m1_demanda/datos.py", 194, 201, [200, 201]),
    "anomalos_yaml": ("configs/m1/datos.yaml", 68, 77, [73, 75, 76]),
    "cam": ("app/lib/clasificar.ts", 52, 60, [56, 57]),
    "grad_cam": ("tests/test_juguetes_app.py", 297, 307, [301, 302, 303]),
    "h01": ("alucinaciones/registro.md", 17, 27, [22, 23]),
    "h01_salida": ("alucinaciones/evidencias/H-01_backspace/salida.txt", 1, 2, [1, 2]),
}


def leer(archivo: str, desde: int, hasta: int) -> list[str]:
    lineas = (RAIZ / archivo).read_text(encoding="utf-8").splitlines()
    if hasta > len(lineas):
        raise ValueError(f"{archivo} tiene {len(lineas)} líneas; se pidió hasta la {hasta}")
    return lineas[desde - 1:hasta]


def main() -> None:
    salida = {}
    for clave, (archivo, desde, hasta, resaltar) in FRAGMENTOS.items():
        salida[clave] = {"archivo": archivo, "desde": desde, "lineas": leer(archivo, desde, hasta), "resaltar": resaltar}
    # Las dos pruebas de H-01 se buscan por nombre (sus números de línea cambian cuando se agregan pruebas arriba).
    texto = (RAIZ / "tests" / "test_blog.py").read_text(encoding="utf-8").splitlines()
    inicio = next(i for i, l in enumerate(texto) if l.startswith("def test_fuentes_del_blog_sin_caracteres_de_control"))
    fin = next(i for i, l in enumerate(texto) if l.startswith("def test_la_marca_de_bibliografia_esta_bien_escrita")) + 3
    salida["h01_pruebas"] = {"archivo": "tests/test_blog.py", "desde": inicio + 1, "lineas": texto[inicio:fin],
                             "resaltar": [inicio + 1 + i for i, l in enumerate(texto[inicio:fin]) if "assert" in l and "archivos" not in l]}
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Escrito {SALIDA.relative_to(RAIZ)} con {len(salida)} fragmentos")


if __name__ == "__main__":
    main()
