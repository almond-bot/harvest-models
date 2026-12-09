"""Stereolabs: ZED cameras, ZED Box compute, ZED Link capture cards, cables, mounts.

Two official, public sources:
  1. https://www.stereolabs.com/3dmodels  (table: range, device, dimensions, weight, .STEP)
     Some rows open a HubSpot lead form instead of a link (rendered as a <button>);
     those are form-gated and are NOT downloaded from this page.
  2. docs.stereolabs.com product "specifications" pages, whose "3D models" tables link the
     STEP files directly (no form). Used for every product it covers.
When both publish a file for a product, the docs file is primary (newest revisions live there)
and a byte-different 3dmodels file is kept alongside as an extra.
"""

from __future__ import annotations

import html
import re
import urllib.parse

from common import Extra, Item, fetch_text, slugify

MODELS_PAGE = "https://www.stereolabs.com/en-us/3dmodels"
DATASHEETS_PAGE = "https://www.stereolabs.com/en-us/datasheets"
DOCS_SITEMAP = "https://docs.stereolabs.com/sitemap.xml"

CATEGORY = {
    "stereo camera": "stereo-cameras",
    "monocular camera": "mono-cameras",
    "capture card": "capture-cards",
    "embedded pc": "compute",
    "gmsl2 cable": "cables",
    "usb cable": "cables",
}

# Names that differ between the two pages -> one canonical key.
ALIASES = {
    "zed x one gs 2 2 mm lens": "zed x one gs wide lens",
    "zed x one gs 4 6 mm lens": "zed x one gs narrow lens",
    "zed x one 4k 3 mm lens": "zed x one 4k wide lens",
    "zed x one gs and zed x one 4k no lens": "zed x one no lens",
    "zed box mini with wi fi and fan": "zed box mini",
    "mini carrier board without jetson module": "mini carrier board",
    "zed box wall mounts": "zed box orin wall mounts",
    "zed link mipi": "zed link mipi quad",
    # cables are keyed by connector file name (several cable products share one connector model)
    "usb cable right angled": "usb c cable right angled",
}


def norm(name: str) -> str:
    s = html.unescape(name).lower().replace("*", " ").replace("optics", "lens")
    s = re.sub(r"(?<=\D)(wide|narrow)\s*lens", r" \1 lens", s)
    s = re.sub(r"\b(no|without)\s+lens\b", "no lens", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    s = re.sub(r"\bzedx\b", "zed x", s)
    return ALIASES.get(s, s)


def _cells(tr: str) -> list[str]:
    return re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)


def _text(cell: str) -> str:
    t = re.sub(r"<br\s*/?>", " | ", cell)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return re.sub(r"\s+", " ", t).strip()


def parse_models_page(page: str) -> list[dict]:
    rows = []
    table = re.search(r"<table.*?</table>", page, re.S)
    if not table:
        raise RuntimeError("3dmodels page: no table found (layout changed?)")
    for tr in re.findall(r"<tr.*?</tr>", table.group(0), re.S):
        c = _cells(tr)
        if len(c) < 5 or "DEVICE" in _text(c[1]).upper():
            continue
        device = _text(c[1])
        # "ZED R GS<br>Wide lens" renders as "ZED R GSWide lens"; "ZED X | Narrow lens"
        links = [html.unescape(u) for u in re.findall(r'href="(https://cdn\.sanity\.io/files/[^"]+)"', c[4])]
        gated = not links and "<button" in c[4]
        rows.append({
            "range": _text(c[0]), "device": device, "dimensions": _text(c[2]), "weight": _text(c[3]),
            "links": links, "gated": gated,
        })
    return rows


def parse_docs_page(page: str) -> list[tuple[str, str]]:
    """(row name, STEP url) from a docs page's 3D-model tables."""
    out = []
    for tr in re.findall(r"<tr.*?</tr>", page, re.S):
        m = re.search(r'href="(https://cdn\.sanity\.io/files/[^"]+\.(?:step|stp|STEP|STP)/[^"]*)"', tr)
        if not m:
            continue
        c = _cells(tr)
        if c:
            out.append((_text(c[0]), html.unescape(m.group(1))))
    return out


def parse_datasheets(page: str) -> dict[str, str]:
    """normalised product name -> datasheet PDF url."""
    out = {}
    for u in set(re.findall(r'href="(https://cdn\.sanity\.io/files/[^"]+\.pdf/[^"]*)"', page)):
        u = html.unescape(u)
        title = urllib.parse.unquote(u.rsplit("/", 1)[-1])[:-4]
        title = re.sub(r"\s*-?\s*Datasheet.*$", "", title, flags=re.I)
        title = re.sub(r"\bCapture Card\b", "", title, flags=re.I)
        for alt in re.split(r"\s+-\s+", title):
            out[norm(alt)] = u
    return out


LENS_WORDS = {"wide", "narrow", "fisheye", "no", "lens"}


def base_name(key: str) -> str:
    return " ".join(w for w in key.split() if w not in LENS_WORDS)


def datasheet_for(key: str, category: str, sheets: dict[str, str]) -> str:
    if category == "cables":
        want = "gmsl2 cables" if key.startswith("gmsl") else "usb cables"
        return sheets.get(want, "")
    b = base_name(key)
    for alias in (b, b.replace("zed box orin", "zed box"), b.replace("zed box xavier", "zed box xavier nx")):
        if alias in sheets:
            return sheets[alias]
    return ""


def pretty(key: str, fallback: str) -> str:
    return fallback.replace("*", "").strip()


def discover() -> tuple[list[Item], list[dict]]:
    page = fetch_text(MODELS_PAGE)
    rows = parse_models_page(page)
    sheets = parse_datasheets(fetch_text(DATASHEETS_PAGE))

    sitemap = fetch_text(DOCS_SITEMAP)
    doc_urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", sitemap)
                if re.search(r"/docs/products/.+/specifications$", u)
                or re.search(r"/docs/products/accessories/cables/[^/]+$", u)]
    docs: dict[str, dict] = {}
    for u in doc_urls:
        for name, link in parse_docs_page(fetch_text(u)):
            key = file_key(link) if "/cables/" in u else norm(name)
            docs.setdefault(key, {"name": name, "url": link, "page": u})

    meta: dict[str, dict] = {}
    expanded = []
    for r in rows:
        if r["range"].lower().endswith("cable"):
            for u in r["links"]:  # one pseudo-row per connector model
                expanded.append({**r, "device": file_key(u), "links": [u], "cable": r["device"]})
        else:
            expanded.append(r)
    rows = expanded
    for r in rows:
        meta.setdefault(norm(r["device"]), r)

    items: list[Item] = []
    skipped: list[dict] = []
    seen_urls: set[str] = set()
    keys = list(dict.fromkeys([*docs.keys(), *[norm(r["device"]) for r in rows]]))
    for k in keys:
        d, r = docs.get(k), meta.get(k)
        page_links = list(r["links"]) if r else []
        primary_url = d["url"] if d else (page_links[0] if page_links else "")
        if not primary_url:
            skipped.append({"vendor": "stereolabs", "name": clean(r["device"]) if r else k,
                            "reason": "3dmodels page offers this model only behind a HubSpot lead form "
                                      "(not submitted) and the docs site does not link it",
                            "page": MODELS_PAGE})
            continue
        if primary_url in seen_urls:
            continue
        seen_urls.add(primary_url)
        name = clean(d["name"] if d else r["device"])
        if category_hint(r, d) == "cables":
            name = cable_name(k, d, r)
        rng = (r["range"].lower() if r else "")
        category = CATEGORY.get(rng, "")
        if not category:
            u = (d or {}).get("page", "")
            category = category_hint(r, d)
        if not category:
            category = ("cables" if "/cables/" in u else "compute" if "zed-box" in u
                        else "capture-cards" if "zed-link" in u else "mono-cameras" if "zedxone" in u
                        else "stereo-cameras")
        if "wall mount" in k or "bracket" in k:
            category = "mounts"
        extras = []
        for u in page_links:
            if u != primary_url and u not in seen_urls:
                extras.append(Extra(url=u, note="version linked on stereolabs.com/3dmodels; differs from the "
                                                "docs file (typically a FreeCAD re-export with solids merged)"))
                seen_urls.add(u)
        specs = {}
        if r:
            if r["dimensions"] and r["dimensions"] != "-":
                specs["dimensions"] = r["dimensions"].split("|")[0].strip()
            if r["weight"] and r["weight"] != "-" and "soon" not in r["weight"].lower():
                specs["mass"] = re.split(r"\||(?<=g)\s*(?=\d)", r["weight"])[0].strip()
            specs["product_range"] = r["range"]
        items.append(Item(
            vendor="stereolabs", category=category, slug=slugify(k), name=name,
            manufacturer="Stereolabs", mpn=name, url=primary_url,
            description=f"Stereolabs {name} ({(r or {}).get('range', category.replace('-', ' '))})",
            product_url=(d or {}).get("page") or MODELS_PAGE,
            source_page=(d or {}).get("page") or MODELS_PAGE,
            datasheet_url=datasheet_for(k, category, sheets),
            specs=specs, terms="stereolabs", extras=extras,
            tags=["stereolabs", "zed", category],
        ))
    return items, skipped


def clean(name: str) -> str:
    name = name.replace("*", "").strip()
    name = re.sub(r"\s*\|\s*", " - ", name)
    return re.sub(r"(?<=[A-Za-z0-9])(Wide|Narrow) lens", r" - \1 lens", name)


def file_key(url: str) -> str:
    return norm(urllib.parse.unquote(url.rsplit("/", 1)[-1]).rsplit(".", 1)[0])


def category_hint(r, d) -> str:
    if r and r["range"].lower().endswith("cable"):
        return "cables"
    return "cables" if d and "/cables/" in d["page"] else ""


def cable_name(key: str, d, r) -> str:
    if d:
        if key.startswith("gmsl"):
            return f"GMSL2 cable connector - {clean(d['name'])}"
        return clean(d["name"])
    return clean(urllib.parse.unquote((r["links"][0]).rsplit("/", 1)[-1]).rsplit(".", 1)[0])
