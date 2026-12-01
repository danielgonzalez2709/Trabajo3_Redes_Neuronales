"""R2 (JJ-9), cazador-alucinaciones: abre la URL de cada entrada SIN DOI de blog/references.bib, informa código HTTP,
URL final, <title> y las metaetiquetas citation_* (autores, fechas, páginas, volumen) para contrastarlas con la entrada.
Uso: .venv\\Scripts\\python alucinaciones/evidencias/JJ-9/r2_urls.py > alucinaciones/evidencias/JJ-9/r2_urls_salida.txt
Consulta en vivo (2026-11-30)."""
import html
import re
import ssl
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "alucinaciones/evidencias/JJ-9")
from r2_dois import leer_bib, limpiar  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) verificador-bibliografia/1.0",
      "Accept-Language": "es,en;q=0.8"}


def abrir(url):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
            return r.status, r.geturl(), r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, url, "", b""
    except Exception as e:  # noqa: BLE001
        return None, url, repr(e), b""


def main():
    entradas = leer_bib("blog/references.bib")
    for clave, (tipo, c) in entradas.items():
        if c.get("doi"):
            continue
        url = c.get("url")
        print("=" * 100)
        print(f"{clave} (@{tipo}) url={url}")
        print(f"  BIB: author={limpiar(c.get('author',''))!r} year={c.get('year')} title={limpiar(c.get('title',''))[:160]!r}")
        print(f"  BIB: cont={limpiar(c.get('journal', c.get('booktitle','')))!r} vol={c.get('volume')} "
              f"num={c.get('number')} pages={c.get('pages')} howpublished={c.get('howpublished')!r}")
        st, final, ctype, body = abrir(url)
        print(f"  HTTP {st} final={final} tipo={ctype[:60]} bytes={len(body)}")
        if not body or "html" not in ctype.lower():
            continue
        t = body.decode("utf-8", "replace")
        m = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
        if m:
            print(f"  <title>={html.unescape(re.sub(r'\s+', ' ', m.group(1))).strip()[:200]!r}")
        metas = re.findall(r'<meta\s+(?:name|property)="(citation_[a-z_]+|og:title|dc\.[a-z.]+)"\s+content="([^"]*)"', t, re.I)
        metas += [(b, a) for a, b in re.findall(r'<meta\s+content="([^"]*)"\s+(?:name|property)="(citation_[a-z_]+|og:title)"', t, re.I)]
        vistos = set()
        for k, v in metas:
            if (k, v) in vistos or k.lower() in ("citation_reference",):
                continue
            vistos.add((k, v))
            print(f"    {k}={html.unescape(v)[:200]!r}")


if __name__ == "__main__":
    main()
