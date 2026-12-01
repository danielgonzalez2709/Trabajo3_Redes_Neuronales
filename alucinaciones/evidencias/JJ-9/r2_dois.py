"""R2 (JJ-9), cazador-alucinaciones: contrasta cada entrada con DOI de blog/references.bib con Crossref/DataCite
y comprueba que doi.org resuelve. Uso: .venv\\Scripts\\python alucinaciones/evidencias/JJ-9/r2_dois.py > r2_dois_salida.txt
Consulta en vivo (2026-11-30). No escribe nada en el repositorio fuera de la salida estándar."""
import json
import re
import sys
import urllib.request
import urllib.error

BIB = "blog/references.bib"
UA = {"User-Agent": "verificador-bibliografia/1.0 (uso academico)"}


def leer_bib(ruta):
    texto = open(ruta, encoding="utf-8").read()
    entradas = {}
    for m in re.finditer(r"^@(\w+)\{([^,]+),(.*?)^\}", texto, re.S | re.M):
        tipo, clave, cuerpo = m.group(1), m.group(2).strip(), m.group(3)
        campos = {}
        for c in re.finditer(r"^\s*(\w+)\s*=\s*\{(.*)\},?\s*$", cuerpo, re.M):
            campos[c.group(1).lower()] = c.group(2)
        entradas[clave] = (tipo, campos)
    return entradas


def get(url, accept=None):
    h = dict(UA)
    if accept:
        h["Accept"] = accept
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except Exception as e:  # noqa: BLE001
        return None, url, repr(e)


def resolver_doi(doi):
    # Solo la cabecera Location del handle: no seguimos al editor (muchos responden 403 a clientes automáticos).
    req = urllib.request.Request("https://doi.org/api/handles/" + doi, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.loads(r.read())
        urls = [v["data"]["value"] for v in d.get("values", []) if v.get("type") == "URL"]
        return d.get("responseCode"), urls
    except Exception as e:  # noqa: BLE001
        return None, [repr(e)]


def limpiar(s):
    s = re.sub(r"\\['\"`^~]\{?(\w)\}?", r"\1", s)
    s = s.replace("{", "").replace("}", "").replace("\\&", "&").replace("---", "—").replace("--", "–")
    return re.sub(r"\s+", " ", s).strip()


def main():
    entradas = leer_bib(BIB)
    print(f"Entradas en {BIB}: {len(entradas)}")
    for clave, (tipo, c) in entradas.items():
        doi = c.get("doi")
        if not doi:
            continue
        print("=" * 100)
        print(f"{clave} (@{tipo}) doi={doi}")
        code, urls = resolver_doi(doi)
        print(f"  doi.org handle responseCode={code} (1 = existe) -> {urls}")
        st, _, body = get("https://api.crossref.org/works/" + doi)
        fuente = "Crossref"
        if st != 200:
            st, _, body = get("https://api.datacite.org/dois/" + doi)
            fuente = "DataCite"
        print(f"  {fuente}: HTTP {st}")
        if st != 200:
            continue
        d = json.loads(body)
        if fuente == "Crossref":
            m = d["message"]
            autores = [(a.get("family"), a.get("given")) for a in m.get("author", [])]
            titulo = " | ".join(m.get("title", [])) + ((" : " + " | ".join(m.get("subtitle", []))) if m.get("subtitle") else "")
            cont = " | ".join(m.get("container-title", []))
            fecha = (m.get("published-print") or m.get("published") or m.get("issued") or {}).get("date-parts")
            print(f"  autores={autores}")
            print(f"  titulo={titulo!r}")
            print(f"  contenedor={cont!r} vol={m.get('volume')} num={m.get('issue')} pag={m.get('page')} "
                  f"art={m.get('article-number')} fecha={fecha} editorial={m.get('publisher')!r}")
            if m.get("editor"):
                print(f"  editores={[(a.get('family'), a.get('given')) for a in m['editor']]}")
        else:
            a = d["data"]["attributes"]
            print(f"  autores={[(x.get('familyName'), x.get('givenName'), x.get('name')) for x in a.get('creators', [])]}")
            print(f"  titulo={[t.get('title') for t in a.get('titles', [])]!r} anio={a.get('publicationYear')} "
                  f"editorial={a.get('publisher')!r} version={a.get('version')}")
        print(f"  BIB: author={limpiar(c.get('author',''))!r}")
        print(f"  BIB: title={limpiar(c.get('title',''))!r} year={c.get('year')} "
              f"journal/booktitle={limpiar(c.get('journal', c.get('booktitle','')))!r} vol={c.get('volume')} "
              f"num={c.get('number')} pages={c.get('pages')}")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
