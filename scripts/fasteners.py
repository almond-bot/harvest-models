#!/usr/bin/env python3
"""Generate the catalog's standard fasteners from their ISO/DIN dimension tables.

    uv run --project <harvest>/engine python scripts/fasteners.py [--force] [--only SUBSTR]

The fastener models are not vendor files: Harvest's ``fastener`` generator (build123d, see
``engine/src/harvest/library/generators/`` in Harvest) builds each one from the standard's
dimension table. This script makes one part per geometry (standard, size, length) for every SKU in
``scripts/sources/belmetric-skus.json`` and writes

    fasteners/<sub-category>/<slug>/
        <slug>.step              the generated model (cosmetic threads: shank / bore at the nominal diameter)
        part.toml                [model] generator + params (Harvest can regenerate it, or a variant),
                                 [purchase] options = Belmetric SKUs (product page, material, finish)
        .harvest/preview.png     thumbnail (Harvest's renderer)

Belmetric is only a place to buy them: their product pages are linked, their CAD files are not
used. ``belmetric-skus.json`` also records each Belmetric STEP's bounding box (from the old
catalog), which is compared with the generated model: ``scripts/sources/fastener-check.json``.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import HEADER, ROOT, dumps_toml, sha256_file  # noqa: E402

try:
    from harvest.library import generators, store
    from harvest.library.generators import fastener as F
except ImportError:
    sys.exit("run with Harvest's engine: uv run --project <harvest>/engine python scripts/fasteners.py")

FAMILY_STANDARD = {
    # Belmetric family -> the standard the geometry follows (Belmetric's own labels in brackets)
    "din-912-a2": "ISO 4762",  # "DIN 912 (ISO 4762)"
    "din-912-12-9": "ISO 4762",
    "iso-7380-1-a2": "ISO 7380-1",
    "iso-10642-a2": "DIN 7991",  # "ISO 10642 (DIN 7991)"; their heads are DIN 7991 (M3: dk 6, k 1.7)
    "iso-4026-a2": "ISO 4026",  # "ISO 4026 (DIN 913)"
    "din-916-45h": "ISO 4029",  # "DIN 916 (ISO 4029)"
    "din-934-a2": "DIN 934",  # "DIN 934 (ISO 4032)"; DIN heights (M5 4.0, M6 5.0, M8 6.5)
    "din-985-a2": "DIN 985",  # "DIN 985 (ISO 10511)"
    "din-6334-a2": "DIN 6334",
    "din-125a-a2": "ISO 7089",  # "DIN 125-A (ISO 7089)"
}
SKUS = ROOT / "scripts" / "sources" / "belmetric-skus.json"
CHECK = ROOT / "scripts" / "sources" / "fastener-check.json"


def params_for(s: dict) -> dict:
    p = {"standard": FAMILY_STANDARD[s["family"]], "size": s["size"]}
    if s.get("length"):
        p["length"] = float(s["length"].split()[0])
    return F.normalize(p)


def material_tags(material: str) -> set[str]:
    """'A2-70 Stainless Steel' -> {a2, stainless}; 'Class 12.9 Steel' -> {12.9, steel}; '45H Carbon Steel' -> {45h, steel}."""
    words = material.lower().split()
    out = {words[1] if words[0] == "class" and len(words) > 1 else words[0].split("-")[0]}
    out |= {w for w in ("stainless", "steel") if w in words and not (w == "steel" and "stainless" in words)}
    return out


def render_preview(step: Path, png: Path) -> list | None:
    from harvest.parts import mesh
    from harvest.parts.tessellate import tessellate_step

    tess = tessellate_step(step)
    png.parent.mkdir(parents=True, exist_ok=True)
    mesh.write_png(tess.tris, png)
    return mesh.bounds(tess.tris).as_list()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="rebuild models and previews that exist")
    ap.add_argument("--only")
    args = ap.parse_args()
    skus = json.loads(SKUS.read_text())
    groups: dict[str, dict] = {}
    for s in skus:
        p = params_for(s)
        g = groups.setdefault(F.slug(p), {"params": p, "skus": []})
        g["skus"].append(s)
    checks = []
    keep = set()
    for slug, g in sorted(groups.items()):
        p = g["params"]
        desc = F.describe(p)
        rel = f"fasteners/{desc['subcategory']}/{slug}"
        keep.add(rel)
        if args.only and args.only not in rel:
            continue
        d = ROOT / rel
        d.mkdir(parents=True, exist_ok=True)
        file = F.file_name(p)
        step = d / file
        if args.force or not step.is_file():
            src = generators.ensure("fastener", p)
            shutil.copyfile(src, step)
        info_p = generators.cache_dir("fastener", p) / "info.json"
        if not info_p.is_file():
            generators.ensure("fastener", p)
        info = json.loads(info_p.read_text()) if info_p.is_file() else {}
        png = d / ".harvest" / "preview.png"
        if args.force or not png.is_file():
            render_preview(step, png)
        data = store.fastener_toml(p, file, info)
        data["part"]["name"] = slug
        data["part"]["vendor"] = "belmetric"
        data["part"]["product_url"] = g["skus"][0]["product_url"]
        data["part"]["source"] = (f"generated from the {desc['standard']} dimension table by Harvest's fastener "
                                  f"generator v{F.VERSION} ({' + '.join(F.backend(p))}); not a vendor file")
        data["model"]["sha256"] = sha256_file(step)
        data["model"]["size_bytes"] = step.stat().st_size
        data["model"]["thumbnail"] = ".harvest/preview.png"
        materials = sorted({s["material"] for s in g["skus"] if s.get("material")})
        data["specs"]["materials"] = ", ".join(materials)
        data["purchase"] = {"options": [
            {k: v for k, v in (("vendor", "belmetric"), ("sku", s["sku"]), ("url", s["product_url"]),
                               ("material", s.get("material")), ("finish", s.get("finish")),
                               ("standard", s.get("standard")), ("datasheet", s.get("datasheet_url")),
                               ("drawing", s.get("drawing_url"))) if v}
            for s in sorted(g["skus"], key=lambda s: s["sku"])]}
        data["catalog"] = {"replaces": sorted(s["old_path"] for s in g["skus"]),
                           "collector": "harvest-models/scripts/fasteners.py"}
        data["part"]["tags"] = sorted(set(data["part"]["tags"]) | {desc["subcategory"], "belmetric"} |
                                      {t for m in materials for t in material_tags(m)})
        (d / "part.toml").write_text(dumps_toml(data, HEADER.replace("collect.py", "fasteners.py")))
        # compare with Belmetric's own STEP (its bbox, recorded before their files were dropped)
        gen = sorted(round(b - a, 3) for a, b in zip(*info["bbox"]))
        for s in g["skus"]:
            bel = sorted(round(v, 3) for v in (s.get("belmetric_size_mm") or []))
            if len(bel) == 3:
                diff = [round(a - b, 3) for a, b in zip(gen, bel)]
                checks.append({"part": rel, "sku": s["sku"], "standard": desc["standard"], "belmetric_label": s["standard"],
                               "generated_mm": gen, "belmetric_mm": bel, "diff_mm": diff,
                               "max_abs_diff_mm": max(abs(x) for x in diff),
                               "expected_mm": sorted(round(b - a, 3) for a, b in zip(*F.expected_bbox(p)))})
        print(f"{rel:58} {len(g['skus'])} SKU(s)", flush=True)
    if not args.only:
        for t in sorted((ROOT / "fasteners").glob("*/*/part.toml")):
            rel = t.parent.relative_to(ROOT).as_posix()
            if rel not in keep:
                shutil.rmtree(t.parent)
                print(f"removed {rel}")
        CHECK.write_text(json.dumps(sorted(checks, key=lambda c: -c["max_abs_diff_mm"]), indent=1) + "\n")
        worst = sorted(checks, key=lambda c: -c["max_abs_diff_mm"])[:5]
        print(f"{len(groups)} parts from {len(skus)} SKUs; largest differences to Belmetric's STEP bboxes:")
        for c in worst:
            print(f"  {c['max_abs_diff_mm']:.3f} mm  {c['sku']:14} {c['part']}  gen {c['generated_mm']} vs {c['belmetric_mm']}")
    import collect

    collect.write_index(collect.build_index())
    return 0


if __name__ == "__main__":
    sys.exit(main())
