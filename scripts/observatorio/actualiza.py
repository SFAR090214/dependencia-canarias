"""Vigila las publicaciones de la Asociación Estatal de Directoras y Gerentes en Servicios Sociales
(Observatorio Estatal para la Dependencia, directoressociales.com).

La tarea diaria en la nube no tiene salida a ese dominio, así que esta Action deja en el repositorio
lo que necesita para revisarlo:
  observatorio/PUBLICACIONES.json   entradas del RSS y PDF subidos (título, fecha, enlace) y, de cada PDF,
                                    las frases que citan Canarias con su número de página.
No se guardan los PDF ni su texto completo. Las cifras que solo están en gráficos no se pueden extraer.

Solo escribe si hay algo nuevo o cambiado. Si una de las dos fuentes falla, termina con error (la Action
sale en rojo) después de guardar lo que haya podido leer de la otra.
"""
import datetime as dt
import email.utils
import html
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(os.environ.get("RAIZ_REPO", Path(__file__).resolve().parents[2]))
SALIDA = RAIZ / "observatorio" / "PUBLICACIONES.json"
COMMIT = RAIZ / "observatorio" / "commit.txt"
DOMINIO = "directoressociales.com"
RSS = f"https://{DOMINIO}/feed/"
MEDIOS = f"https://{DOMINIO}/wp-json/wp/v2/media?per_page=20&mime_type=application/pdf"
AGENTE = "Mozilla/5.0 (compatible; vigilancia-publicaciones/1.0)"
MAX_PDF = 40 * 1024 * 1024
CONTENIDO = "{http://purl.org/rss/1.0/modules/content/}encoded"


def descarga(url, intentos=3):
    # Las direcciones de los ficheros pueden llevar tildes o espacios
    url = urllib.parse.quote(url, safe=":/?&=%#+,;@()!~*'")
    for n in range(1, intentos + 1):
        try:
            pet = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(pet, timeout=60) as r:
                datos = r.read(MAX_PDF + 1)
            if len(datos) > MAX_PDF:
                raise ValueError("fichero demasiado grande")
            return datos
        except Exception as e:
            if n == intentos:
                raise
            print(f"  reintento {n} de {url}: {e}")
            time.sleep(10 * n)


def limpia(t):
    return re.sub(r"\s+", " ", html.unescape(t or "")).strip()


def lee_rss():
    entradas = []
    for it in ET.fromstring(descarga(RSS)).iter("item"):
        cuerpo = (it.findtext(CONTENIDO) or "") + (it.findtext("description") or "")
        pdf = re.findall(r'https?://[^"\'<>\s]+?\.pdf', html.unescape(cuerpo), flags=re.I)
        fecha = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
        entradas.append({
            "fecha": fecha.date().isoformat(),
            "titulo": limpia(it.findtext("title")),
            "url": it.findtext("link").strip(),
            "pdf": sorted(set(pdf)),
        })
    if not entradas:
        raise ValueError("el RSS no tiene entradas")
    return entradas


def lee_medios():
    lista = json.loads(descarga(MEDIOS))
    if not isinstance(lista, list) or not lista:
        raise ValueError("la API de ficheros no devuelve ninguna lista de PDF")
    return [{
        "fecha": m["date"][:10],
        "modificado": m["modified"],
        "titulo": limpia(m["title"]["rendered"]),
        "url": m["source_url"],
    } for m in lista]


def citas_canarias(url):
    """Frases del PDF que citan Canarias, con su página."""
    import pypdf
    lector = pypdf.PdfReader(io.BytesIO(descarga(url)))
    citas, con_texto = [], 0
    for n, pag in enumerate(lector.pages, 1):
        texto = limpia(pag.extract_text())
        con_texto += bool(texto)
        # Corta en punto seguido de espacio y mayúscula o guion, para no partir cifras ni abreviaturas
        for frase in re.split(r"(?<=[.;])\s+(?=[-–•A-ZÁÉÍÓÚÑ¿¡])", texto):
            if re.search(r"canari[ao]s?\b", frase, flags=re.I):
                citas.append({"pagina": n, "texto": frase[:500]})
    return {"paginas": len(lector.pages), "paginas_con_texto": con_texto, "citas_canarias": citas}


def main():
    previo = json.loads(SALIDA.read_text("utf-8")) if SALIDA.exists() else {"entradas": [], "pdf": []}
    entradas = {e["url"]: e for e in previo["entradas"]}
    pdfs = {p["url"]: p for p in previo["pdf"]}
    nuevos, fallos = [], []

    try:
        for e in lee_rss():
            if entradas.get(e["url"]) != e:
                nuevos.append(f"entrada «{e['titulo']}» ({e['fecha']})")
                entradas[e["url"]] = e
    except Exception as ex:
        fallos.append(f"RSS: {ex}")

    try:
        candidatos = lee_medios()
    except Exception as ex:
        candidatos = []
        fallos.append(f"API de ficheros: {ex}")
    # Un PDF enlazado en una entrada puede no salir en los 20 últimos ficheros subidos
    vistos = {c["url"] for c in candidatos} | set(pdfs)
    for e in entradas.values():
        for u in e["pdf"]:
            if u not in vistos and urllib.parse.urlparse(u).hostname in (DOMINIO, "www." + DOMINIO):
                vistos.add(u)
                candidatos.append({"fecha": e["fecha"], "modificado": "", "titulo": e["titulo"], "url": u})

    for c in candidatos:
        ant = pdfs.get(c["url"])
        if ant and "error" not in ant and all(ant.get(k) == v for k, v in c.items()):
            continue
        try:
            c.update(citas_canarias(c["url"]))
        except Exception as ex:
            c["error"] = f"no se pudo leer: {type(ex).__name__}"
        if c != ant:
            nuevos.append(f"PDF «{c['titulo']}» ({c['fecha']})")
            pdfs[c["url"]] = c

    COMMIT.unlink(missing_ok=True)
    if nuevos:
        def orden(d):
            return sorted(d.values(), key=lambda x: (x["fecha"], x["url"]), reverse=True)
        SALIDA.parent.mkdir(parents=True, exist_ok=True)
        SALIDA.write_text(json.dumps({
            "fuente": f"https://{DOMINIO}/",
            "ultimo_cambio": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "nota": "Solo cambia cuando hay publicaciones nuevas. Las cifras que solo están en gráficos no se extraen.",
            "entradas": orden(entradas),
            "pdf": orden(pdfs),
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        COMMIT.write_text(f"observatorio: {len(nuevos)} publicaciones nuevas o cambiadas\n", encoding="utf-8")
    print("\n".join(nuevos) if nuevos else "Sin publicaciones nuevas")
    for f in fallos:
        print("ERROR", f)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
