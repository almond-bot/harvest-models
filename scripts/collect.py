#!/usr/bin/env python3
"""Collect vendor STEP links into this catalog (idempotent). The catalog is link-only.

    python3 scripts/collect.py                       # all sources
    python3 scripts/collect.py --source stereolabs   # one source (stereolabs, aifitlab)
    python3 scripts/collect.py --recheck             # re-download and compare hashes
    python3 scripts/collect.py --dry-run             # discover only, print what would be fetched
    python3 scripts/thumbs.py                        # then render missing thumbnails (needs uv)
    uv run --project <harvest>/engine python scripts/fasteners.py   # the generated standard fasteners

For every part: ``<vendor>/<category>/<slug>/part.toml`` with the vendor's download URL, the
file's sha256 and size (``[model] url``, ``archive_member`` for zips, ``extra_urls`` for
variants), plus ``.harvest/preview.png``. The vendor's file itself is downloaded to
``downloads/<vendor>/<category>/<slug>/`` (git-ignored) to hash it, inspect it and render the
preview, and is never committed: Harvest downloads it from the vendor's URL on first use. A part
is skipped without downloading when its source URL is unchanged and the file in ``downloads/``
still matches the recorded sha256; ``--recheck`` downloads anyway. Afterwards ``index.json`` and
``unavailable.json`` are rebuilt from the part folders and the latest discovery results.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib
import json
import shutil
import sys
import tomllib
import urllib.parse
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "sources")]

import common  # noqa: E402
from common import (  # noqa: E402
    CACHE, CATEGORY_MAP, COLLECTOR_VERSION, DOWNLOADS, HEADER, ROOT, TERMS, FetchError, Item, dumps_toml, fetch,
    is_step, load_json, safe_filename, sha256_bytes, sha256_file, zip_members,
)
import harvest_engine  # noqa: E402

SOURCES = ["stereolabs", "aifitlab"]  # fasteners are generated (scripts/fasteners.py), not collected
MODEL_SUFFIXES = (".step", ".stp")
TODAY = dt.date.today().isoformat()


def log(*a):
    print(*a, flush=True)


def download(url: str, recheck: bool) -> tuple[bytes, str]:
    """Download through a URL-keyed cache (so re-runs don't refetch unless --recheck)."""
    key = sha256_bytes(url.encode())[:32]
    path = CACHE / "downloads" / key
    if path.is_file() and not recheck:
        return path.read_bytes(), url
    data, final = fetch(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(path)
    return data, final


def resolve_step(url: str, member: str | None, recheck: bool) -> list[tuple[str, bytes, dict]]:
    """[(file name, STEP bytes, provenance)] for a URL (a STEP, or a zip of STEPs)."""
    data, final = download(url, recheck)
    name = safe_filename(urllib.parse.urlsplit(final).path.rsplit("/", 1)[-1] or "model.step")
    if data[:4] == b"PK\x03\x04":
        members = zip_members(data)
        if member:
            members = [m for m in members if m[0] == member]
        if not members:
            raise FetchError(f"{url}: zip contains no STEP file")
        z = {"archive_url": url, "archive_sha256": sha256_bytes(data), "archive_file": name}
        return [(safe_filename(m), b, {**z, "archive_member": m}) for m, b in members]
    if not is_step(data):
        kind = "HTML page" if data.lstrip()[:15].lower().startswith((b"<!doctype", b"<html")) else "non-STEP file"
        raise FetchError(f"{url}: returned a {kind}, not ISO-10303-21")
    if not Path(name).suffix.lower() in MODEL_SUFFIXES:
        name = name + ".step"
    return [(name, data, {})]


def read_part(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def build_toml(item: Item, files: list[dict], old: dict) -> dict:
    t = TERMS[item.terms]
    primary = files[0]
    old_model = old.get("model", {})
    pprov = primary["prov"]
    url = pprov.get("archive_url") or item.url
    model = {
        "file": primary["file"],
        "url": url,
        "sha256": primary["sha256"],
        "size_bytes": primary["size"],
        "archive_member": pprov.get("archive_member"),
        "archive_sha256": pprov.get("archive_sha256"),
        "format": "step",
    }
    info = harvest_engine.inspect_step(primary["data"]) if primary["data"] is not None else {}
    if info:
        model.update(info)
    else:  # fast path: keep what was recorded
        for k in ("units", "units_declared", "bodies", "solids", "assembly", "body_names", "authoring_tool", "schema"):
            if k in old_model:
                model[k] = old_model[k]
    # keep render results (thumbs.py) while the file is unchanged
    if old_model.get("sha256") == primary["sha256"]:
        for k in harvest_engine.RENDER_KEYS:
            if k in old_model:
                model[k] = old_model[k]
    if len(files) > 1:
        model["extra_files"] = [f["file"] for f in files[1:]]
        model["extra_urls"] = [f["prov"].get("archive_url") or f["url"] for f in files[1:]]
        model["extra_sha256"] = [f["sha256"] for f in files[1:]]
        model["extra_size_bytes"] = [f["size"] for f in files[1:]]
        members = [f["prov"].get("archive_member", "") for f in files[1:]]
        if any(members):
            model["extra_archive_members"] = members
        model["extra_notes"] = [f.get("note", "") for f in files[1:]]
    old_cat = old.get("catalog", {})
    unchanged = old_model.get("sha256") == primary["sha256"]
    catalog = {
        "source_url": item.url,
        "source_page": item.source_page,
        "distributor": item.distributor,
        "downloaded": old_cat.get("downloaded") if unchanged and old_cat.get("downloaded") else TODAY,
        "checked": TODAY,
        "collector": f"harvest-models/scripts/collect.py v{COLLECTOR_VERSION}",
        "tags": [x for x in item.tags if x],
    }
    return {
        "part": {
            "name": item.name,
            "vendor": item.vendor,
            "number": item.mpn,
            "mpn": item.mpn,
            "manufacturer": item.manufacturer,
            "description": item.description,
            "category": CATEGORY_MAP.get(item.category, "other"),
            "subcategory": item.category,
            "product_url": item.product_url,
            "source": url,
            "notes": item.notes,
        },
        "model": model,
        "datasheet": {"file": "", "url": item.datasheet_url, "docs": item.docs},
        "license": {
            "license": t["license"],
            "attribution": f"{item.manufacturer} {item.mpn}".strip(),
            "model_url": url,
            "terms_url": t["terms_url"],
            "terms_quote": t["quote"],
            "redistribution": t["redistribution"],
            "distribution": "link-only",
            "assessment": t["assessment"],
        },
        "catalog": catalog,
        "specs": {k: v for k, v in item.specs.items() if v},
        "specs_raw": {k: v for k, v in item.specs_raw.items() if v},
    }


def collect_item(item: Item, recheck: bool, seen: dict[str, str]) -> tuple[str, str]:
    part_dir = ROOT / item.vendor / item.category / item.slug
    rel = part_dir.relative_to(ROOT).as_posix()
    file_dir = DOWNLOADS / rel  # the vendor's files: git-ignored, never committed
    toml_path = part_dir / "part.toml"
    old = read_part(toml_path)
    old_cat, old_model = old.get("catalog", {}), old.get("model", {})

    # fast path: same source, file intact -> no download
    fast = (not recheck and old_cat.get("source_url") == item.url
            and {u for u in old_model.get("extra_urls", []) if u != old_model.get("url")} <= {e.url for e in item.extras}
            and (file_dir / old_model.get("file", "\0")).is_file()
            and sha256_file(file_dir / old_model["file"]) == old_model.get("sha256"))
    files: list[dict] = []
    if fast:
        f = file_dir / old_model["file"]
        prov = {}
        if old_model.get("archive_member"):
            prov = {"archive_url": old_model["url"], "archive_member": old_model["archive_member"],
                    "archive_sha256": old_model.get("archive_sha256")}
        files.append({"file": f.name, "data": None, "sha256": old_model["sha256"], "size": f.stat().st_size,
                      "prov": prov, "url": item.url})
        members = old_model.get("extra_archive_members") or [""] * len(old_model.get("extra_files", []))
        for name, sha, url, note, member in zip(old_model.get("extra_files", []), old_model.get("extra_sha256", []),
                                                old_model.get("extra_urls", []), old_model.get("extra_notes", []), members):
            p = file_dir / name
            if not p.is_file() or sha256_file(p) != sha:
                fast = False
                break
            note = next((e.note for e in item.extras if e.url == url), note)
            files.append({"file": name, "data": None, "sha256": sha, "size": p.stat().st_size,
                          "prov": {"archive_url": url, "archive_member": member} if member else {},
                          "url": url, "note": note})
    if not fast:
        files = []
        got = resolve_step(item.url, item.member, recheck)
        for i, (name, data, prov) in enumerate(got):
            files.append({"file": name, "data": data, "sha256": sha256_bytes(data), "size": len(data),
                          "prov": prov, "url": item.url,
                          "note": "" if i == 0 else f"also in {prov.get('archive_file', 'the archive')}"})
        for e in item.extras:
            try:
                for name, data, prov in resolve_step(e.url, e.member, recheck):
                    files.append({"file": name, "data": data, "sha256": sha256_bytes(data), "size": len(data),
                                  "prov": prov, "url": e.url, "note": e.note})
            except FetchError as ex:
                log(f"   ! extra skipped: {ex}")
        # drop byte-identical extras and resolve file-name clashes
        uniq, names = [], set()
        for f in files:
            if any(f["sha256"] == u["sha256"] for u in uniq):
                continue
            n, stem_i = f["file"], 2
            while n.lower() in names:
                p = Path(f["file"])
                n = f"{p.stem}-{stem_i}{p.suffix}"
                stem_i += 1
            f["file"] = n
            names.add(n.lower())
            uniq.append(f)
        files = uniq

    owner = seen.get(files[0]["sha256"])
    if owner and owner != rel:
        return "duplicate", f"same file as {owner}"
    for f in files:
        seen.setdefault(f["sha256"], rel)

    part_dir.mkdir(parents=True, exist_ok=True)
    file_dir.mkdir(parents=True, exist_ok=True)
    changed = False
    for f in files:
        dest = file_dir / f["file"]
        if f["data"] is not None and (not dest.is_file() or sha256_file(dest) != f["sha256"]):
            dest.write_bytes(f["data"])
            changed = True
    keep = {f["file"] for f in files}
    for p in file_dir.iterdir():  # model files that are no longer published
        if p.is_file() and p.suffix.lower() in MODEL_SUFFIXES and p.name not in keep:
            p.unlink()
            changed = True
    doc = build_toml(item, files, old)
    text = dumps_toml(doc, HEADER)
    old_text = toml_path.read_text() if toml_path.is_file() else ""
    if text != old_text:
        toml_path.write_text(text)
    status = "new" if not old else ("updated" if changed else ("meta" if text != old_text else "unchanged"))
    return status, rel


def build_index() -> list[dict]:
    parts = []
    for toml_path in common.part_tomls():
        d = read_part(toml_path)
        if not d:
            continue
        pdir = toml_path.parent.relative_to(ROOT).as_posix()
        p, m, c, lic = d.get("part", {}), d.get("model", {}), d.get("catalog", {}), d.get("license", {})
        row = {
            "id": pdir,
            "path": pdir,
            "name": p.get("name"),
            "vendor": p.get("vendor") or pdir.split("/")[0],
            "manufacturer": p.get("manufacturer"),
            "mpn": p.get("mpn"),
            "category": p.get("category"),
            "subcategory": p.get("subcategory"),
            "description": p.get("description"),
            "file": m.get("file"),
            "thumbnail": f"{pdir}/{m['thumbnail']}" if m.get("thumbnail") else None,
            "sha256": m.get("sha256"),
            "size_bytes": m.get("size_bytes"),
            "size_mm": m.get("size_mm"),
            "bodies": m.get("bodies"),
            "units": m.get("units"),
            "product_url": p.get("product_url"),
            "datasheet_url": d.get("datasheet", {}).get("url") or None,
            "tags": p.get("tags") or c.get("tags", []),
            "specs": d.get("specs", {}),
        }
        if m.get("url"):
            row.update({"model": "link", "url": m["url"], "archive_member": m.get("archive_member") or None,
                        "extra_files": m.get("extra_files", []),
                        "download_bytes": (m.get("size_bytes") or 0) + sum(m.get("extra_size_bytes", []) or []),
                        "distributor": c.get("distributor") or None, "redistribution": lic.get("redistribution"),
                        "terms_url": lic.get("terms_url"), "downloaded": c.get("downloaded")})
        elif m.get("generator"):
            row.update({"model": "generated", "generator": m["generator"],
                        "generator_version": m.get("generator_version"), "params": m.get("params"),
                        "standard": d.get("specs", {}).get("standard"),
                        "purchase": [o.get("sku") for o in d.get("purchase", {}).get("options", [])],
                        "replaces": c.get("replaces", [])})
        parts.append(row)
    return parts


def build_sim_index() -> list[dict]:
    """Rows for the simulation models in sim/<manufacturer>/<family>/ (see README "Simulation models")."""
    rows = []
    for toml_path in common.sim_tomls():
        d = tomllib.loads(toml_path.read_text())
        pdir = toml_path.parent.relative_to(ROOT).as_posix()
        p, s, lic = d.get("part", {}), d.get("sim", {}), d.get("license", {})
        rows.append({
            "id": p.get("id") or pdir.removeprefix("sim/"),
            "path": pdir,
            "name": p.get("name"),
            "manufacturer": p.get("manufacturer"),
            "mpn": p.get("mpn", []),
            "mpns_for": p.get("mpns_for", []),
            "category": p.get("category"),
            "subcategory": p.get("subcategory"),
            "description": p.get("description"),
            "kind": s.get("kind"),
            "fidelity": s.get("fidelity"),
            "has": s.get("has", []),
            "model": f"{pdir}/{s.get('model', 'model.py')}",
            "pins": f"{pdir}/{s.get('pins', 'pins.py')}",
            "datasheet_url": s.get("datasheet_url"),
            "datasheet_doc": s.get("datasheet_doc"),
            "datasheet_revision": s.get("datasheet_revision"),
            "vendor_models": [{k: v.get(k) for k in ("title", "kind", "url", "sha256", "size_bytes", "terms_url",
                                                    "distribution")} for v in s.get("vendor_models", [])],
            "license": lic.get("license"),
        })
    return rows


def write_index(parts: list[dict], sim: list[dict] | None = None) -> None:
    sim = build_sim_index() if sim is None else sim
    by_vendor: dict[str, dict] = {}
    for p in parts:
        key = "fasteners (generated)" if p.get("model") == "generated" else p["vendor"]
        v = by_vendor.setdefault(key, {"parts": 0, "download_bytes": 0, "committed_bytes": 0, "categories": {}})
        v["parts"] += 1
        v["download_bytes"] += p.get("download_bytes") or 0
        if p.get("model") == "generated":
            v["committed_bytes"] += p.get("size_bytes") or 0
        sub = p.get("subcategory") or p["category"]
        v["categories"][sub] = v["categories"].get(sub, 0) + 1
    aliases = {old: p["path"] for p in parts for old in p.get("replaces", [])}
    index = {
        "schema": "harvest-models/index@2",
        "generated": TODAY,
        "count": len(parts),
        "vendors": by_vendor,
        "terms": {k: {kk: vv for kk, vv in t.items() if kk != "license"} for k, t in TERMS.items()},
        "aliases": dict(sorted(aliases.items())),
        "parts": parts,
        "sim_count": len(sim),
        "sim_models": sim,
    }
    (ROOT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n")
    write_readme_stats(parts, by_vendor, sim)


def write_readme_stats(parts: list[dict], by_vendor: dict, sim: list[dict] | None = None) -> None:
    """Regenerate the README section between the stats markers."""
    readme = ROOT / "README.md"
    if not readme.is_file():
        return
    text = readme.read_text()
    a, b = "<!-- stats:start -->", "<!-- stats:end -->"
    if a not in text or b not in text:
        return
    linked = [p for p in parts if p.get("model") == "link"]
    gen = [p for p in parts if p.get("model") == "generated"]
    total = sum(p.get("download_bytes") or 0 for p in linked)
    lines = [a, "", f"Generated {TODAY}: **{len(parts)} parts**: {len(linked)} vendor parts linked "
             f"({total / 1e6:.0f} MB of vendor STEP, downloaded on use, not stored here) and {len(gen)} generated "
             f"standard fasteners ({sum(p.get('size_bytes') or 0 for p in gen) / 1e6:.1f} MB of STEP, committed).",
             "", "| source | parts | vendor files (linked) | categories |", "|---|---:|---:|---|"]
    for v, d in sorted(by_vendor.items()):
        cats = ", ".join(f"{c} {n}" for c, n in sorted(d["categories"].items()))
        size = f"{d['download_bytes'] / 1e6:.0f} MB" if d["download_bytes"] else "none (generated)"
        lines.append(f"| {v} | {d['parts']} | {size} | {cats} |")
    if sim:
        by_mfr: dict[str, list[dict]] = {}
        for s in sim:
            by_mfr.setdefault(s.get("manufacturer") or s["path"].split("/")[1], []).append(s)
        linked = sum(len(s.get("vendor_models") or []) for s in sim)
        lines += ["", f"**{len(sim)} simulation models** (`sim/`, ours, for circuit-synth's `cs sim`; "
                  f"{linked} vendor SPICE / IBIS / SIMPLIS models linked, not stored here).", "",
                  "| manufacturer | models | fidelity |", "|---|---:|---|"]
        for mfr, rows in sorted(by_mfr.items()):
            fid = ", ".join(f"{r['name']} ({r['fidelity']})" for r in sorted(rows, key=lambda r: r["name"]))
            lines.append(f"| {mfr} | {len(rows)} | {fid} |")
    lines += ["", b]
    start, end = text.index(a), text.index(b) + len(b)
    readme.write_text(text[:start] + "\n".join(lines) + text[end:])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", action="append", choices=SOURCES, help="limit to these sources (repeatable)")
    ap.add_argument("--recheck", action="store_true", help="re-download everything and compare hashes")
    ap.add_argument("--dry-run", action="store_true", help="discover and list, do not download")
    ap.add_argument("--only", help="only items whose slug contains this text")
    args = ap.parse_args()

    unavailable: dict[str, list] = {}
    seen: dict[str, str] = {}
    for toml_path in common.part_tomls():  # known hashes -> owning part (for dedupe)
        d = read_part(toml_path)
        sha = d.get("model", {}).get("sha256")
        if sha:
            seen.setdefault(sha, toml_path.parent.relative_to(ROOT).as_posix())

    totals: dict[str, int] = {}
    totals_by: dict[str, str] = {}
    for src in args.source or SOURCES:
        mod = importlib.import_module(src)
        log(f"== {src}: discovering")
        items, skipped = mod.discover()
        if args.only:
            items = [i for i in items if args.only in i.slug]
        log(f"   {len(items)} parts, {len(skipped)} unavailable")
        problems = list(skipped)
        keep = {f"{i.vendor}/{i.category}/{i.slug}" for i in items}
        for n, item in enumerate(items, 1):
            if args.dry_run:
                log(f"   [{n}/{len(items)}] {item.vendor}/{item.category}/{item.slug}  <- {item.url}")
                continue
            try:
                status, msg = collect_item(item, args.recheck, seen)
            except FetchError as e:
                status, msg = "failed", str(e)
                problems.append({"vendor": item.vendor, "name": item.name, "reason": f"download failed: {e}",
                                 "page": item.source_page})
            totals[status] = totals.get(status, 0) + 1
            totals_by[f"{item.vendor}/{item.category}/{item.slug}"] = status
            if status == "duplicate":
                problems.append({"vendor": item.vendor, "name": item.name,
                                 "reason": f"byte-identical to {msg.removeprefix('same file as ')}; not stored twice", "page": item.source_page})
            log(f"   [{n}/{len(items)}] {status:9} {item.vendor}/{item.category}/{item.slug}"
                + (f"  ({msg})" if status in ("failed", "duplicate") else ""))
        if not args.dry_run and not args.only:
            unavailable[src] = problems
            if items:  # prune parts this source no longer publishes (or that became duplicates)
                for vendor in {i.vendor for i in items}:
                    for t in sorted((ROOT / vendor).glob("*/*/part.toml")):
                        rel = t.parent.relative_to(ROOT).as_posix()
                        if rel not in keep or totals_by.get(rel) == "duplicate":
                            shutil.rmtree(t.parent)
                            if not any(t.parent.parent.iterdir()):
                                t.parent.parent.rmdir()
                            log(f"   removed   {rel}")
    if args.dry_run:
        return 0
    merged = {**load_json(ROOT / "unavailable.json", {}), **unavailable}  # other sources may run concurrently
    (ROOT / "unavailable.json").write_text(json.dumps(dict(sorted(merged.items())), indent=1, ensure_ascii=False) + "\n")
    parts = build_index()
    write_index(parts)
    log(f"== done: {totals}; index.json lists {len(parts)} parts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
