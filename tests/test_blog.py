"""Pruebas del hook del reporte (blog/hooks/reporte.py; portado del Trabajo 2).

Cada regla del enunciado se prueba en las dos direcciones: el caso válido pasa y el caso que la viola FALLA
(figura sin fuente, figura huérfana, referencia inexistente, id repetido, cita fuera de references.bib).
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
BLOG = RAIZ / "blog"
BIB_PRUEBA = RAIZ / "tests" / "fixtures" / "referencias_prueba.bib"

_spec = importlib.util.spec_from_file_location("reporte", BLOG / "hooks" / "reporte.py")
reporte = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(reporte)
ErrorReporte = reporte.ErrorReporte

FIGURA = """::: figura mapa
Título: Un mapa
Fuente: Elaboración propia.
![alt](figures/x.png)
:::"""


# ---------------------------------------------------------------- figuras, tablas y referencias cruzadas
def test_html_incluido_no_lo_procesa_markdown(tmp_path):
    # Los fragmentos de Plotly traen líneas con sangría y JS: dentro de la figura (markdown="1") Markdown los
    # convertía en bloque de código y la figura salía en blanco. El HTML incluido debe llegar intacto.
    import markdown

    (tmp_path / "docs" / "figures").mkdir(parents=True)
    fragmento = '<div id="g"></div>\n        <script>\n        var a_b_c = 1 * 2 * 3;\n        </script>'
    (tmp_path / "docs" / "figures" / "g.html").write_text(fragmento, encoding="utf-8")
    texto = "Ver [[fig:g]].\n\n::: figura g\nTítulo: G\nFuente: F.\nincluir: figures/g.html\n:::"
    salida, _ = reporte.numerar_bloques(texto, raiz=tmp_path)
    html = markdown.markdown(salida, extensions=["md_in_html"])
    assert "<pre>" not in html and "<code>" not in html and "&lt;script" not in html
    assert "var a_b_c = 1 * 2 * 3;" in html


def test_numera_figuras_y_tablas_por_separado_y_en_orden():
    texto = (
        "Ver [[fig:a]], [[tab:t]] y [[fig:b]].\n\n"
        + FIGURA.replace("mapa", "a") + "\n\n"
        + "::: tabla t\nTítulo: T\nFuente: F.\n| x |\n|---|\n| 1 |\n:::\n\n"
        + FIGURA.replace("mapa", "b")
    )
    salida, numeros = reporte.numerar_bloques(texto)
    assert numeros == {"fig:a": 1, "tab:t": 1, "fig:b": 2}
    salida = reporte.resolver_referencias(salida, numeros)
    assert "[Figura 1](#fig-a)" in salida and "[Figura 2](#fig-b)" in salida and "[Tabla 1](#tab-t)" in salida


def test_formato_apa_numero_titulo_y_nota():
    salida, _ = reporte.numerar_bloques(FIGURA)
    assert '<strong>Figura 1</strong>' in salida
    assert "<em>Un mapa</em>" in salida
    assert "<em>Nota.</em> Elaboración propia." in salida
    assert 'id="fig-mapa"' in salida


@pytest.mark.parametrize("quitar, mensaje", [("Título: Un mapa\n", "Título"), ("Fuente: Elaboración propia.\n", "Fuente")])
def test_figura_sin_titulo_o_sin_fuente_falla(quitar, mensaje):
    with pytest.raises(ErrorReporte, match=mensaje):
        reporte.numerar_bloques(FIGURA.replace(quitar, ""))


def test_id_repetido_falla():
    with pytest.raises(ErrorReporte, match="repetido"):
        reporte.numerar_bloques(FIGURA + "\n\n" + FIGURA)


def test_figura_huerfana_falla():
    salida, numeros = reporte.numerar_bloques(FIGURA)
    with pytest.raises(ErrorReporte, match="nunca se citan"):
        reporte.resolver_referencias(salida, numeros)


def test_referencia_inexistente_falla():
    with pytest.raises(ErrorReporte, match="no existe"):
        reporte.resolver_referencias("Ver [[fig:fantasma]].", {})


# ---------------------------------------------------------------- inclusiones
def test_inclusion_y_archivo_inexistente(tmp_path):
    (tmp_path / "sec.md").write_text("contenido incluido", encoding="utf-8")
    assert reporte.expandir_inclusiones('a\n--8<-- "sec.md"\nb', tmp_path) == "a\ncontenido incluido\nb"
    with pytest.raises(ErrorReporte, match="no existe"):
        reporte.expandir_inclusiones('--8<-- "no.md"', tmp_path)


def test_inclusion_circular_falla(tmp_path):
    (tmp_path / "a.md").write_text('--8<-- "a.md"', encoding="utf-8")
    with pytest.raises(ErrorReporte, match="niveles"):
        reporte.expandir_inclusiones('--8<-- "a.md"', tmp_path)


# ---------------------------------------------------------------- citas APA 7
def test_citas_parentetica_narrativa_y_multiple():
    texto = "Uno [@kennedy1995]. Según @storn1997, dos. Tres [@clerc2002; @shi1998].\n\n\\bibliografia"
    salida = reporte.resolver_citas(texto, BIB_PRUEBA)
    assert "(Kennedy & Eberhart, 1995)" in salida
    assert "Storn & Price (1997)" in salida
    assert "(Clerc & Kennedy, 2002; Shi & Eberhart, 1998)" in salida
    listadas = re.findall(r'id="ref-([^"]+)"', salida)
    assert sorted(listadas) == ["clerc2002", "kennedy1995", "shi1998", "storn1997"]  # solo las citadas
    assert "https://doi.org/10.1109/ICNN.1995.488968" in salida


def test_cita_fuera_de_la_bibliografia_falla():
    with pytest.raises(ErrorReporte, match="no están en references.bib"):
        reporte.resolver_citas("Ver [@inventado2024].\n\\bibliografia", BIB_PRUEBA)


def test_citas_sin_marca_de_bibliografia_falla():
    with pytest.raises(ErrorReporte, match="bibliografia"):
        reporte.resolver_citas("Ver [@kennedy1995].", BIB_PRUEBA)


def test_la_marca_solo_cuenta_sola_en_su_linea():
    # El blog 11 menciona la marca en una tabla y en una lista: el hook la reemplazaba ahí también, metía la bibliografía
    # (un <div>) en medio de la tabla y el HTML de toda la página quedaba roto (el contenido salía del artículo).
    m = reporte.MARCA_BIBLIOGRAFIA
    fila, item = f"| x | la marca `{m}` |", f"- La marca `{m}` falló."
    texto = f"| a | b |\n|---|---|\n{fila}\n\n{item}\n\nUno [@kennedy1995].\n\n{m}\n"
    salida = reporte.resolver_citas(texto, BIB_PRUEBA)
    assert salida.count('class="apa-referencias"') == 1
    assert fila in salida and item in salida
    assert salida.rstrip().endswith("</div>")


def test_una_mencion_de_la_marca_no_reemplaza_a_la_marca():
    with pytest.raises(ErrorReporte, match="bibliografia"):
        reporte.resolver_citas(f"Ver [@kennedy1995]; la marca es `{reporte.MARCA_BIBLIOGRAFIA}`.", BIB_PRUEBA)


def test_sin_citas_la_mencion_de_la_marca_queda_y_la_marca_sola_se_borra():
    m = reporte.MARCA_BIBLIOGRAFIA
    assert reporte.resolver_citas(f"Texto con `{m}` dentro.\n{m}\n", BIB_PRUEBA) == f"Texto con `{m}` dentro.\n\n"


def test_correos_y_comentarios_no_son_citas():
    texto = "Contacto: alguien@unal.edu.co\n<!-- nota para autores: @storn1997 -->\n\\bibliografia"
    assert "storn" not in reporte.procesar(texto, bib=BIB_PRUEBA)


# ---------------------------------------------------------------- bibliografía y build completo
def test_toda_entrada_de_la_bibliografia_tiene_doi_o_url_y_clave_apellido_anio():
    bib = (BLOG / "references.bib").read_text(encoding="utf-8")
    if "@" not in bib:  # bibliografía vacía al inicio del Trabajo 3: nada que validar
        return
    entradas = re.split(r"\n(?=@)", bib[bib.index("@"):])
    for entrada in entradas:
        clave = re.match(r"@\w+\{([^,]+),", entrada).group(1)
        assert re.fullmatch(r"[a-z]+\d{4}[a-z]?", clave), clave
        assert re.search(r"^\s*(doi|url)\s*=", entrada, re.M), f"{clave} sin DOI ni URL oficial verificable"


SECCIONES = [
    "00-resumen", "01-introduccion", "02-fundamentos-comunes", "03-m1-datos-descriptivo", "04-m1-redes",
    "05-m1-operacion", "06-m2-conduccion", "07-m3-recomendacion", "08-app", "09-discusion", "10-etica",
    "11-uso-ia", "12-caceria", "13-reproducibilidad",
]
PLANTILLA = [
    "Ficha del conjunto", "Diccionario y calidad", "Variable objetivo", "Estructura y heterogeneidad",
    "Hipótesis explícitas", "Implicaciones para el modelado", "Veredicto de las hipótesis",
]


def test_existen_las_14_secciones_y_el_indice_las_incluye():
    indice = (BLOG / "docs" / "index.md").read_text(encoding="utf-8")
    for nombre in SECCIONES:
        assert (BLOG / "secciones" / f"{nombre}.md").is_file(), nombre
        assert f'--8<-- "secciones/{nombre}.md"' in indice, nombre
    assert indice.index(SECCIONES[0]) < indice.index(SECCIONES[-1])


def test_fuentes_del_blog_sin_caracteres_de_control():
    """H-01: un agente guardó `\\bibliografia` como `\\x08ibliografia` (backspace) y el build pasaba porque no había citas."""
    control = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
    archivos = [p for p in BLOG.rglob("*") if p.suffix in {".md", ".bib", ".yml", ".py", ".css", ".js"} and "site" not in p.parts]
    assert archivos
    malos = [str(p.relative_to(RAIZ)) for p in archivos if control.search(p.read_bytes())]
    assert malos == []


def test_la_marca_de_bibliografia_esta_bien_escrita():
    indice = (BLOG / "docs" / "index.md").read_bytes()
    assert b"\\bibliografia" in indice


@pytest.mark.parametrize("nombre", ["03-m1-datos-descriptivo", "06-m2-conduccion", "07-m3-recomendacion"])
def test_descriptivo_tiene_las_siete_subsecciones_en_orden(nombre):
    texto = (BLOG / "secciones" / f"{nombre}.md").read_text(encoding="utf-8")
    assert "### Análisis descriptivo" in texto
    cuerpo = texto.split("### Análisis descriptivo", 1)[1]
    subsecciones = re.findall(r"^#### (.+?)\s*$", cuerpo, re.M)
    assert subsecciones == PLANTILLA


def test_build_estricto_del_blog(tmp_path):
    proceso = subprocess.run(
        [sys.executable, "-m", "mkdocs", "build", "--strict", "-f", str(BLOG / "mkdocs.yml"), "-d", str(tmp_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert proceso.returncode == 0, proceso.stderr[-2000:]
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "Trabajo 3" in html and "Análisis descriptivo" in html
