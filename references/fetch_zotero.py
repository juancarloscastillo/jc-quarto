#!/usr/bin/env python3
"""
Descarga las colecciones de la biblioteca de grupo "jc-academic" de Zotero
(Web API) y escribe references/<coleccion>/<coleccion>.bib en un formato
equivalente al auto-export de Better BibTeX, que es lo que espera
bibtex2quarto.R:

  - el campo Extra de Zotero va en "annotation", escapado como BBT
    (\\_ \\# \\% \\{ ... y cada línea terminada en "\\\\")
  - meses escritos en español ("Agosto 2023", "Dic 2026") o como "09/2025",
    que el exportador estándar de Zotero no reconoce, se agregan como "month"

Uso (desde la raíz del repo):  python3 references/fetch_zotero.py
Variable opcional: ZOTERO_API_KEY (el grupo es público; con key no hay límites).
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request

GROUP_ID = 5921611
COLLECTIONS = {
    "publications": "YU2ISIUG",
    "presentations": "A64E6BI2",
    "thesis": "DSDPNEMC",
}
API = "https://api.zotero.org/groups/{g}/collections/{c}/items/top"
PAGE = 100

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"]
MONTH_WORDS = {
    # español (completo y abreviado)
    "enero": 1, "ene": 1, "febrero": 2, "feb": 2, "marzo": 3, "mar": 3,
    "abril": 4, "abr": 4, "mayo": 5, "may": 5, "junio": 6, "jun": 6,
    "julio": 7, "jul": 7, "agosto": 8, "ago": 8, "septiembre": 9,
    "setiembre": 9, "sept": 9, "sep": 9, "octubre": 10, "oct": 10,
    "noviembre": 11, "nov": 11, "diciembre": 12, "dic": 12,
    # inglés
    "january": 1, "jan": 1, "february": 2, "march": 3, "april": 4,
    "apr": 4, "june": 6, "july": 7, "august": 8, "aug": 8,
    "september": 9, "october": 10, "november": 11, "december": 12, "dec": 12,
}


# Líneas "Campo: valor" del Extra que Better BibTeX interpreta como datos de la
# referencia (y que por eso no aparecen en el texto del post).
# Clave en minúsculas -> campo BibTeX (None = solo se quita del Extra).
EXTRA_FIELDS = {
    "number": "number", "issue": "number", "volume": "volume",
    "pages": "pages", "page": "pages", "publisher": "publisher",
    "place": "address", "publisher-place": "address",
    "doi": "doi", "isbn": "isbn", "issn": "issn",
    "citation key": None, "original-date": None, "original date": None,
}


def split_extra(extra):
    """Separa del Extra las líneas que BBT trata como campos."""
    keep, fields = [], {}
    for line in extra.split("\n"):
        m = re.match(r"^([A-Za-z][A-Za-z -]*?):\s*(.+)$", line)
        if m and m.group(1).lower() in EXTRA_FIELDS:
            field = EXTRA_FIELDS[m.group(1).lower()]
            if field:
                fields[field] = m.group(2).strip()
            continue
        if re.match(r"^tex\.[\w-]+:", line):
            continue
        keep.append(line)
    return "\n".join(keep), fields


def fetch(collection_key):
    items, start = [], 0
    headers = {"Zotero-API-Version": "3"}
    if os.environ.get("ZOTERO_API_KEY"):
        headers["Zotero-API-Key"] = os.environ["ZOTERO_API_KEY"]
    while True:
        url = (API.format(g=GROUP_ID, c=collection_key)
               + f"?format=json&include=bibtex,data&sort=date&direction=desc"
               f"&limit={PAGE}&start={start}")
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as r:
                page = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 403 or "Zotero-API-Key" not in headers:
                raise
            # La key no tiene acceso al grupo: como el grupo es público, se
            # reintenta sin key.
            print("AVISO: ZOTERO_API_KEY sin acceso al grupo (403); "
                  "se continúa sin key.", file=sys.stderr)
            del headers["Zotero-API-Key"]
            continue
        items += page
        if len(page) < PAGE:
            return items
        start += PAGE


def find_field(bib, name):
    """Devuelve (inicio, fin) del campo `name = {...},?\n` respetando llaves."""
    m = re.search(r"^\t" + name + r" = \{", bib, re.M)
    if not m:
        return None
    i, depth = m.end(), 1
    while depth:
        ch = bib[i]
        if ch == "\\":
            i += 2
            continue
        depth += {"{": 1, "}": -1}.get(ch, 0)
        i += 1
    if bib[i:i + 1] == ",":
        i += 1
    if bib[i:i + 1] == "\n":
        i += 1
    return m.start(), i


def remove_field(bib, name):
    span = find_field(bib, name)
    return bib if span is None else bib[:span[0]] + bib[span[1]:]


def add_field(bib, line):
    """Inserta un campo antes del cierre de la entrada."""
    body = bib.rstrip()
    assert body.endswith("}")
    body = body[:-1].rstrip()
    if not body.endswith(","):
        body += ","
    return body + "\n\t" + line + "\n}"


def escape_extra(text):
    """Escapa el Extra como lo hace Better BibTeX."""
    text = text.replace("\r\n", "\n").strip("\n")
    text = re.sub(r"([\\{}#%&_$])", r"\\\1", text)
    return "\\\\\n".join(text.split("\n"))


def month_from_date(date):
    s = date.strip().lower()
    m = re.match(r"^(\d{1,2})/(\d{4})$", s)            # 09/2025
    if m and 1 <= int(m.group(1)) <= 12:
        return int(m.group(1))
    for word in re.findall(r"[a-záéíóú]+", s):           # Agosto 2023, Dic 2026
        if word in MONTH_WORDS:
            return MONTH_WORDS[word]
    return None


def convert(item):
    bib = item["bibtex"].strip()
    data = item["data"]

    # Extra -> annotation (el exportador estándar lo pone en "note" y pierde
    # las líneas en blanco)
    bib = remove_field(bib, "note")
    extra, extra_fields = split_extra(data.get("extra", ""))
    extra = extra.strip()
    if extra:
        bib = add_field(bib, "annotation = {" + escape_extra(extra) + "}")
    for field, value in extra_fields.items():
        if not re.search(r"^\t" + field + r" = ", bib, re.M):
            bib = add_field(bib, field + " = {" + value + "}")

    # Mes que Zotero no pudo interpretar
    if not re.search(r"^\tmonth = ", bib, re.M):
        mo = month_from_date(data.get("date", ""))
        if mo:
            bib = add_field(bib, f"month = {MONTHS[mo - 1]}")

    # Caracteres que el exportador escribe como macros LaTeX
    bib = (bib.replace("{\\textless}", "<")
              .replace("{\\textgreater}", ">")
              .replace("{\\textbar}", "|"))
    return bib


def main():
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    for name, key in COLLECTIONS.items():
        items = fetch(key)
        out = f"references/{name}/{name}.bib"
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n\n".join(convert(i) for i in items) + "\n")
        print(f"{name}: {len(items)} referencias -> {out}")


if __name__ == "__main__":
    sys.exit(main())
