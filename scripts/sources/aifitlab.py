"""DAMIAO (DM) and MyActuator actuators listed on aifitlab.com (Shopify store).

Reads the public collection JSON (``/collections/<handle>/products.json``) and the CAD links
in each product description (STEP files and zips on cdn.shopify.com). When aifitlab has no
STEP for a DAMIAO product, falls back to DAMIAO's own public Gitee repository
(gitee.com/kit-miao/<model>, folder 3D模型). MyActuator's own site (myactuator.com) serves a
bot check to automated clients, so it is not used.
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse

from datetime import date
from pathlib import Path

from common import Extra, FetchError, Item, fetch_text, slugify

STORE = "https://aifitlab.com"
COLLECTIONS = ["damiao", "damiao-imu", "myactuator"]
GITEE_API = "https://gitee.com/api/v5/repos/kit-miao/{repo}/git/trees/master?recursive=1"
GITEE_RAW = "https://gitee.com/kit-miao/{repo}/raw/master/{path}"

CAD_RE = re.compile(r"\.(stp|step|zip)$", re.I)

# Files linked from the wrong product page (aifitlab copy/paste errors).
SKIP_FILES = {
    "DJI-Development_Board_Type_C": "aifitlab links a DJI RoboMaster development board model on the MyActuator "
                                         "USB-CAN / USB-UART / RJ45-EtherCAT module pages; not a MyActuator part",
}
# file stem -> (slug, mpn, name) when one product page carries several distinct models
FILE_PARTS = {
    "MyActuator_RMD_FL_38_08_Motor": ("rmd-fl-38-08", "RMD-FL-38-08", "MyActuator RMD-FL-38-08"),
    "MyActuator_RMD_FL_38_12_Motor": ("rmd-fl-38-12", "RMD-FL-38-12", "MyActuator RMD-FL-38-12"),
    "MyActuator_RMD_FL_50_08_Hall": ("rmd-fl-50-08", "RMD-FL-50-08", "MyActuator RMD-FL-50-08 (Hall)"),
    "MyActuator_RMD_FL_50_15_Hall": ("rmd-fl-50-15", "RMD-FL-50-15", "MyActuator RMD-FL-50-15 (Hall)"),
    "RMD_FL_70_10_Hall_stp": ("rmd-fl-70-10", "RMD-FL-70-10", "MyActuator RMD-FL-70-10 (Hall)"),
    "RMD_FL_70_16_Hall_stp": ("rmd-fl-70-16", "RMD-FL-70-16", "MyActuator RMD-FL-70-16 (Hall)"),
    "MyActuator_RMDX4_P12.5_10": ("rmd-x4-10", "RMD-X4-P12.5-10", "MyActuator RMD-X4-10"),
    "MyActuator-RMD-X4-10-L-STEP-1": ("rmd-x4-10-l", "RMD-X4-10-L", "MyActuator RMD-X4-10-L"),
    "DM-S2325-1EC": ("dm-s2325-1ec", "DM-S2325-1EC", "DAMIAO DM-S2325-1EC"),
    "dm-s2325-1ec_armature": ("dm-s2325-1ec-armature", "DM-S2325-1EC (armature)",
                              "DAMIAO DM-S2325-1EC armature variant"),
    "USBFDCAN": ("usb2canfd", "USB2CANFD", "DAMIAO USB to CAN FD module"),
    "USB_to_dual-channel_CAN_FD": ("usb2canfd-dual", "USB2CANFD-Dual", "DAMIAO USB to dual-channel CAN FD module"),
    "damiao_usbcan": ("usb2can", "USB2CAN", "DAMIAO USB to CAN module"),
    "dm_3507_3d": ("dm-j3507-2ec", "DM-J3507-2EC", "DAMIAO DM-J3507-2EC"),
}
# Extra files kept beside a product's primary model
EXTRA_FILES = {
    "8009_RAU_5005_20240809": "second STEP linked on the DM-J8009P-2EC page (2024-08-09 revision)",
}
# DAMIAO products with no STEP on aifitlab: Gitee repo + primary file + extras
GITEE_FALLBACK = {
    "damiao-dm-j6006-2ec-servo-motor": ("DM-J6006-2EC", "3D模型/DM-J6006-2EC_20240822_1.stp", []),
    "damiao-dm-j8006-2ec-v1-1-servo-motor": ("DM-J8006-2EC", "3D模型/（以2D为准）dm_j8006-2ec_V1.1-3d_20241127.stp", []),
    "damiao-dm-j8009-2ec-servo-motor": ("DM-J8009-2EC", "3D模型/dm8009-20240822.stp", [
        ("3D模型/DM8009 分体输出轴20240117.STEP", "split output shaft (分体输出轴), 2024-01-17"),
        ("3D模型/DM8009输出轴端盖0231219.STEP", "output shaft end cap (输出轴端盖), 2023-12-19"),
    ]),
    "damiao-dm-g8518-motor": ("DM-G8518", "3D模型/G8518-3d.STEP", []),
}

SPEC_KEYS = [  # (normalised key, regex on the spec label)
    ("rated_torque", r"^(rated|nominal) torque"),
    ("peak_torque", r"^(peak|max\.?|maximum) torque"),
    ("voltage", r"(nominal|input|rated|operating|supply)?\s*voltage$"),
    ("gear_ratio", r"(reduction|gear) ratio"),
    ("rated_speed", r"^(rated|nominal) speed"),
    ("no_load_speed", r"no[- ]load speed"),
    ("rated_current", r"^rated (phase )?current"),
    ("peak_current", r"^peak (phase )?current"),
    ("mass", r"weight|mass"),
    ("outer_diameter", r"outer diameter|^diameter"),
    ("height", r"^height|^length|thickness"),
    ("encoder", r"encoder (type|resolution)"),
    ("interface", r"control interface|communication|^interface|bus"),
    ("backlash", r"backlash"),
    ("output_bearing", r"output bearing"),
]


def spec_table(body: str) -> dict[str, str]:
    """First data column of every 2+ column row in the description tables."""
    out: dict[str, str] = {}
    for tr in re.findall(r"<tr.*?</tr>", body, re.S):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        if len(cells) < 2 or not cells[0] or cells[0].lower() in ("parameter", "parameters", "item"):
            continue
        vals = [c for c in cells[1:] if c]
        if not vals:
            continue
        key = cells[0].rstrip(":")
        uniq = list(dict.fromkeys(vals))
        out.setdefault(key, " / ".join(uniq))
    return out


def normalise_specs(raw: dict[str, str]) -> dict[str, str]:
    specs: dict[str, str] = {}
    for label, value in raw.items():
        low = label.lower().strip()
        for key, rx in SPEC_KEYS:
            if key not in specs and re.search(rx, low):
                specs[key] = value
                break
    return specs


def links(body: str) -> list[tuple[str, str]]:
    out = []
    for href, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S):
        out.append((html.unescape(href), re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text))).strip()))
    return out


def stem(url: str) -> str:
    name = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1])
    return name.rsplit(".", 1)[0]


def handle_base(handle: str) -> str:
    h = re.sub(r"^(damiao|myactuator)-", "", handle)
    h = re.sub(r"-(servo-)?motor$", "", h)
    return re.sub(r"-v1-1$", "", h)


def mpn_from_title(title: str, vendor: str) -> str:
    if vendor == "damiao":
        m = re.search(r"\bDM-[A-Z0-9]+(?:-[A-Z0-9]+)*", title.upper())
    else:
        m = re.search(r"\b(RMD-[A-Z0-9.]+(?:-[A-Z0-9.]+)*|RH-\d+|EPS-CEM-\d+|RB-C\d+)", title.upper())
    return m.group(0) if m else title


def pick_datasheet(pdfs: list[str]) -> str:
    def score(u: str) -> tuple:
        n = stem(u).lower()
        if "usb_to_canfd" in n or "protocol" in n:
            return (-1,)
        kind = (3 if "specification" in n else 2 if "information" in n else
                1 if "manual" in n else 0)
        ver = re.findall(r"v(\d+(?:\.\d+)?)", n)
        return (kind, float(ver[-1]) if ver else 0.0)
    ranked = sorted(pdfs, key=score, reverse=True)
    return ranked[0] if ranked and score(ranked[0])[0] > 0 else ""


SNAPSHOT = Path(__file__).with_name("aifitlab-snapshot.json")


def slim(p: dict) -> dict:
    """What discovery needs from a Shopify product: links and the spec table (not the whole page)."""
    body = p.get("body_html") or ""
    return {"handle": p["handle"], "title": p["title"], "vendor": p["vendor"],
            "product_type": p.get("product_type", ""), "links": links(body), "specs_raw": spec_table(body)}


def load_products() -> tuple[list[dict], str]:
    """Live collection JSON; if the store refuses (it rate-limits and then 403s automated
    clients), fall back to the snapshot saved by the last successful run. Never retried harder."""
    import os

    if not os.environ.get("AIFITLAB_SNAPSHOT"):
        try:
            products: list[dict] = []
            for c in COLLECTIONS:
                data = json.loads(fetch_text(f"{STORE}/collections/{c}/products.json?limit=250"))
                for p in data["products"]:
                    if p["vendor"].upper() in ("DAMIAO", "MYACTUATOR") and p["handle"] not in {x["handle"] for x in products}:
                        products.append(slim(p))
            SNAPSHOT.write_text(json.dumps({"fetched": date.today().isoformat(), "products": products},
                                           indent=1, ensure_ascii=False) + "\n")
            return products, "live"
        except FetchError as e:
            print(f"   aifitlab store unavailable ({e}); using {SNAPSHOT.name}", flush=True)
    snap = json.loads(SNAPSHOT.read_text())
    return snap["products"], f"snapshot {snap['fetched']}"


def discover() -> tuple[list[Item], list[dict]]:
    products, _origin = load_products()

    items: list[Item] = []
    skipped: list[dict] = []
    claimed: set[str] = set()
    # products whose handle matches a file best claim it first (a file linked on two pages)
    products.sort(key=lambda p: (p["handle"] != "myactuator-rmd-x4-10-l-motor", p["handle"]))
    for p in products:
        vendor = "damiao" if p["vendor"].upper() == "DAMIAO" else "myactuator"
        page = f"{STORE}/products/{p['handle']}"
        all_links = [tuple(x) for x in p["links"]]
        cad = [u for u, _ in all_links if CAD_RE.search(urllib.parse.urlsplit(u).path)]
        cad = list(dict.fromkeys(cad))
        pdfs = list(dict.fromkeys(u for u, _ in all_links if re.search(r"\.pdf$", urllib.parse.urlsplit(u).path, re.I)))
        wiki = list(dict.fromkeys(u for u, _ in all_links if "wiki.aifitlab.com" in u or "docs.openarm.dev" in u))
        raw = p["specs_raw"]
        specs = normalise_specs(raw)
        title = html.unescape(p["title"]).strip()
        base_mpn = mpn_from_title(title, vendor)
        kind = ("sensors" if "imu" in p["handle"] else
                "modules" if re.search(r"usb|rj45|module|cable|adapter|board|cerebellum", p["handle"]) else "actuators")
        datasheet = pick_datasheet(pdfs)
        docs = [u for u in pdfs if u != datasheet] + wiki

        primaries, extras = [], []
        for u in cad:
            s = stem(u)
            if s in SKIP_FILES:
                if p["handle"] not in {x.get("product") for x in skipped}:
                    skipped.append({"vendor": vendor, "name": title, "product": p["handle"],
                                    "reason": SKIP_FILES[s], "page": page})
                continue
            if s in EXTRA_FILES:
                extras.append(Extra(url=u, note=EXTRA_FILES[s]))
                continue
            if u in claimed:
                continue
            fp = FILE_PARTS.get(s)
            if fp and p["handle"] == "damiao-dm-jh14-2ec-motor" and s == "dm_3507_3d":
                continue  # DM-J3507 model mislinked on the DM-JH14 page
            primaries.append(u)

        source_terms = f"aifitlab-{vendor}"
        source_page, distributor = page, "aifitlab"
        if not primaries and p["handle"] in GITEE_FALLBACK:
            repo, path, extra_paths = GITEE_FALLBACK[p["handle"]]
            tree = json.loads(fetch_text(GITEE_API.format(repo=repo)))
            have = {t["path"] for t in tree.get("tree", [])}
            if path in have:
                primaries = [GITEE_RAW.format(repo=repo, path=urllib.parse.quote(path))]
                extras = [Extra(url=GITEE_RAW.format(repo=repo, path=urllib.parse.quote(ep)), note=note)
                          for ep, note in extra_paths if ep in have]
                source_terms, source_page, distributor = "gitee-damiao", f"https://gitee.com/kit-miao/{repo}", ""
                docs = docs + [f"https://gitee.com/kit-miao/{repo}"]

        if not primaries:
            if not any(x.get("product") == p["handle"] for x in skipped):
                has_glb = any(".glb" in u for u, _ in all_links)
                reason = ("no STEP/CAD link on the aifitlab product page"
                          + (" (only Shopify's web 3D viewer GLB)" if has_glb else ""))
                if vendor == "myactuator" and kind == "actuators":
                    reason += "; myactuator.com blocks automated clients with a bot check, so not followed"
                skipped.append({"vendor": vendor, "name": title, "product": p["handle"], "reason": reason,
                                "page": page})
            continue

        for u in primaries:
            claimed.add(u)
            s = stem(u)
            fp = FILE_PARTS.get(s)
            if fp:
                slug, mpn, name = fp
            elif len(primaries) == 1:
                slug, mpn, name = handle_base(p["handle"]), base_mpn, title
            else:
                slug, mpn, name = slugify(s), s, f"{title} ({s})"
            name = re.sub(r"\s+(Servo )?Motor$", "", name)
            items.append(Item(
                vendor=vendor, category=kind, slug=slugify(slug), name=name,
                manufacturer="DAMIAO" if vendor == "damiao" else "MyActuator",
                mpn=mpn, url=u, description=title,
                product_url=page, source_page=source_page, distributor=distributor,
                datasheet_url=datasheet, docs=docs, specs=specs, specs_raw=raw,
                terms=source_terms, extras=extras if u == primaries[0] else [],
                tags=[vendor, kind, p.get("product_type", "")],
            ))
    return items, skipped
