"""Shared helpers for the harvest-models collectors (stdlib only).

- polite HTTP: one request at a time, a per-host delay, a generic descriptive User-Agent,
  retries with backoff, and an on-disk cache for pages and downloads
- a minimal TOML writer matching Harvest's ``part.toml`` (one level of tables)
- the per-vendor terms-of-use summary written into every part.toml
- the catalog layout: link-only vendor parts (files under the git-ignored ``downloads/``), and the
  Harvest category of each vendor sub-category
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOWNLOADS = ROOT / "downloads"  # vendor files fetched by collect.py (git-ignored: never committed)
SIM = ROOT / "sim"  # simulation models: sim/<manufacturer>/<family>/{model.py, pins.py, part.toml}


def part_tomls() -> list[Path]:
    """The 3D parts' part.toml files: <vendor>/<category>/<slug>/part.toml, sim/ excluded."""
    return sorted(t for t in ROOT.glob("*/*/*/part.toml") if t.relative_to(ROOT).parts[0] != "sim")


def sim_tomls() -> list[Path]:
    """The simulation models' part.toml files: sim/<manufacturer>/<family>/part.toml."""
    return sorted(SIM.glob("*/*/part.toml"))
HEADER = "# Harvest part (written by harvest-models/scripts/collect.py; re-run to refresh)"
# Vendor sub-category (folder name) -> Harvest category (docs/parts.md in Harvest)
CATEGORY_MAP = {
    "stereo-cameras": "camera", "mono-cameras": "camera", "capture-cards": "electronics", "compute": "compute",
    "mounts": "structural", "cables": "cable", "actuators": "actuator", "modules": "electronics",
    "sensors": "sensor", "socket-head-cap-screws": "fastener", "button-head-screws": "fastener",
    "flat-head-screws": "fastener", "set-screws": "fastener", "nuts": "fastener", "washers": "fastener",
    "coupling-nuts": "fastener",
}
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) harvest-models-catalog/0.1 (CAD catalog collector)"
CACHE = Path(os.environ.get("HARVEST_MODELS_CACHE", Path.home() / ".cache" / "harvest-models"))
COLLECTOR_VERSION = "1"

# Seconds between requests to the same host. Belmetric's robots.txt asks automated agents
# for Crawl-delay: 10, which we honour for every request.
HOST_DELAY = {
    "belmetric.com": 10.0,
    "www.belmetric.com": 10.0,
    "aifitlab.com": 5.0,  # Shopify storefront JSON answers 429 when hit faster
}
DEFAULT_DELAY = 1.5
_last: dict[str, float] = {}


class FetchError(RuntimeError):
    pass


def _wait(host: str) -> None:
    delay = HOST_DELAY.get(host, DEFAULT_DELAY)
    dt = time.monotonic() - _last.get(host, 0.0)
    if dt < delay:
        time.sleep(delay - dt)
    _last[host] = time.monotonic()


def quote_url(url: str) -> str:
    """Percent-encode spaces/brackets/non-ASCII in a URL path while keeping existing escapes."""
    p = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(urllib.parse.unquote(p.path), safe="/:@!$&'()*+,;=-._~")
    return urllib.parse.urlunsplit((p.scheme, p.netloc, path, p.query, p.fragment))


def fetch(url: str, *, max_bytes: int = 1024**3, retries: int = 3) -> tuple[bytes, str]:
    """GET ``url`` politely. Returns (body, final_url). Raises FetchError on HTTP errors."""
    url = quote_url(url)
    host = urllib.parse.urlsplit(url).netloc
    err: Exception | None = None
    for attempt in range(retries + 1):
        _wait(host)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                chunks, n = [], 0
                while True:
                    c = r.read(1 << 20)
                    if not c:
                        break
                    n += len(c)
                    if n > max_bytes:
                        raise FetchError(f"{url}: larger than {max_bytes} bytes")
                    chunks.append(c)
                    # a long download keeps the host "busy"; restart the politeness clock after it
                _last[urllib.parse.urlsplit(r.geturl()).netloc] = time.monotonic()
                _last[host] = time.monotonic()
                return b"".join(chunks), r.geturl()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                err = e
                time.sleep(max(float(e.headers.get("Retry-After") or 0), 30 * (attempt + 1)))
                continue
            raise FetchError(f"{url}: HTTP {e.code}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
            if attempt < retries:
                time.sleep(5 * (attempt + 1))
                continue
    raise FetchError(f"{url}: {err}")


def fetch_text(url: str, *, cache_hours: float = 12) -> str:
    """Fetch a page (HTML/JSON), cached on disk for ``cache_hours``."""
    key = hashlib.sha256(url.encode()).hexdigest()[:24]
    path = CACHE / "pages" / key
    if path.is_file() and time.time() - path.stat().st_mtime < cache_hours * 3600:
        return path.read_text(encoding="utf-8")
    body, _ = fetch(url)
    text = body.decode("utf-8", errors="replace")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def is_step(data: bytes) -> bool:
    return data.lstrip()[:12].upper() == b"ISO-10303-21"


def slugify(s: str) -> str:
    s = s.lower().replace("+", "-plus-").replace(".", "-")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return re.sub(r"-{2,}", "-", s).strip("-")


def safe_filename(name: str) -> str:
    """Keep the vendor's file name, minus path separators and control characters."""
    name = Path(urllib.parse.unquote(name)).name
    name = re.sub(r"[\x00-\x1f/\\]", "_", name).strip()
    return name or "model.step"


def zip_members(data: bytes) -> list[tuple[str, bytes]]:
    """(name, bytes) of every STEP inside a zip, rejecting traversal; ignores __MACOSX."""
    import io

    out = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            raw = info.filename
            if not (info.flag_bits & 0x800):  # not flagged UTF-8: Chinese tools write GBK
                try:
                    raw = raw.encode("cp437").decode("gbk")
                except (UnicodeEncodeError, UnicodeDecodeError):
                    pass
            parts = Path(raw).parts
            if not parts or raw.startswith(("/", "\\")) or ".." in parts or parts[0] == "__MACOSX":
                continue
            if Path(raw).name.startswith("._"):
                continue
            if info.file_size > 2 * 1024**3:
                continue
            if Path(raw).suffix.lower() in (".step", ".stp"):
                out.append((raw, z.read(info)))
    return out


# ------------------------------------------------------------------ TOML

def _toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def _toml_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_toml_value(x) for x in v) + "]"
    if isinstance(v, dict):  # inline table
        return "{ " + ", ".join(f"{_toml_key(str(k))} = {_toml_value(x)}" for k, x in v.items() if x is not None) + " }"
    return _toml_str(str(v))


def _toml_key(k: str) -> str:
    return k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else _toml_str(k)


def dumps_toml(data: dict, header: str = "") -> str:
    """Top-level scalars, then one level of [tables] (the Harvest part.toml shape); deeper
    tables (generator params, purchase options) are written inline."""
    lines: list[str] = [header] if header else []
    for k, v in data.items():
        if not isinstance(v, dict) and v is not None:
            lines.append(f"{_toml_key(k)} = {_toml_value(v)}")
    for k, v in data.items():
        if isinstance(v, dict):
            vals = {kk: vv for kk, vv in v.items() if vv not in (None, "", [], {})}
            if not vals:
                continue
            if lines:
                lines.append("")
            lines.append(f"[{_toml_key(k)}]")
            for kk, vv in vals.items():
                lines.append(f"{_toml_key(kk)} = {_toml_value(vv)}")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ items

@dataclass
class Extra:
    """An additional model file kept in the same part folder (variant, accessory, sub-part)."""
    url: str
    member: str | None = None  # file inside a zip at ``url``
    note: str = ""


@dataclass
class Item:
    vendor: str  # catalog folder: stereolabs, damiao, myactuator, belmetric
    category: str
    slug: str
    name: str
    manufacturer: str
    mpn: str
    url: str  # direct download of the STEP (or of a zip that contains it)
    member: str | None = None  # STEP inside the zip at ``url``
    description: str = ""
    product_url: str = ""
    source_page: str = ""  # page where the download link was published
    distributor: str = ""  # aifitlab, when the file came from the reseller
    datasheet_url: str = ""
    docs: list[str] = field(default_factory=list)  # manuals, drawings
    specs: dict = field(default_factory=dict)
    specs_raw: dict = field(default_factory=dict)
    terms: str = ""  # key into TERMS
    notes: str = ""
    extras: list[Extra] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ terms

TERMS = {
    "stereolabs": {
        "terms_url": "https://store.stereolabs.com/policies/terms-of-service",
        "quote": ("You agree not to reproduce, duplicate, copy, sell, resell or exploit any portion "
                  "of the Service, use of the Service, or access to the Service or any contact on the "
                  "website through which the service is provided, without express written permission by us."),
        "redistribution": "not-allowed",
        "assessment": ("Stereolabs publishes the models as free design downloads with no CAD-specific licence; "
                       "the site terms forbid reproducing site content without written permission. This catalog "
                       "therefore does not contain the file: it links to Stereolabs' own download URL, and Harvest "
                       "fetches it from there on first use (verified against the pinned sha256)."),
        "license": "Stereolabs proprietary; downloaded from Stereolabs on use, not redistributed",
    },
    "aifitlab-damiao": {
        "terms_url": "https://aifitlab.com/policies/terms-of-service",
        "quote": ("You agree not to reproduce, duplicate, copy, sell, resell or exploit any portion of the "
                  "Service, use of the Service, or access to the Service or any contact on the website "
                  "through which the Service is provided, without express written permission by us."),
        "redistribution": "not-allowed",
        "assessment": ("The models are DAMIAO's, published as free downloads on the aifitlab store (files on "
                       "Shopify's CDN) with no CAD licence; the store terms forbid reproducing site content. This "
                       "catalog does not contain the file: it links to the published download URL, and Harvest "
                       "fetches it from there on first use (verified against the pinned sha256)."),
        "license": "DAMIAO proprietary; downloaded from the published link on use, not redistributed",
    },
    "gitee-damiao": {
        "terms_url": "https://gitee.com/kit-miao/damiao",
        "quote": ("No LICENSE file in DAMIAO's public Gitee repositories (repository licence: none). "
                  "README: 'This repository is DAMIAO's public material entry point' (本仓库是达妙对外资料总入口)."),
        "redistribution": "unclear",
        "assessment": ("The files are deliberately public ('public materials') but carry no licence, so "
                       "copyright is reserved. This catalog does not contain the file: it links to DAMIAO's own "
                       "Gitee repository, and Harvest fetches it from there on first use (verified against the "
                       "pinned sha256)."),
        "license": "DAMIAO proprietary (public materials); downloaded from DAMIAO's Gitee on use, not redistributed",
    },
    "aifitlab-myactuator": {
        "terms_url": "https://aifitlab.com/policies/terms-of-service",
        "quote": ("You agree not to reproduce, duplicate, copy, sell, resell or exploit any portion of the "
                  "Service, use of the Service, or access to the Service or any contact on the website "
                  "through which the Service is provided, without express written permission by us."),
        "redistribution": "not-allowed",
        "assessment": ("The models are MyActuator's, published as free downloads on the aifitlab store (files "
                       "on Shopify's CDN); no licence is known. This catalog does not contain the file: it links to "
                       "the published download URL, and Harvest fetches it from there on first use (verified "
                       "against the pinned sha256)."),
        "license": "MyActuator proprietary; downloaded from the published link on use, not redistributed",
    },
    "belmetric": {
        "terms_url": "https://belmetric.com/terms-conditions/",
        "quote": ("Belmetric publishes no CAD licence; the site footer reads '© 2026 BelMetric'. Product pages "
                  "are linked here as places to buy; Belmetric's CAD files are not used."),
        "redistribution": "not-used",
        "assessment": ("Not applicable: the fastener models in this catalog are generated from the ISO/DIN "
                       "standards' dimension tables (scripts/fasteners.py). Belmetric product pages and SKUs are "
                       "listed as purchase options only."),
        "license": "purchase links only",
    },
}


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default
