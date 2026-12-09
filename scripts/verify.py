#!/usr/bin/env python3
"""Check the catalog: metadata, links, pins, generated fasteners, what git tracks.

    python3 scripts/verify.py                     # metadata + downloads/ hashes + tracked files
    uv run --project <harvest>/engine python scripts/verify.py --generated
                                                  # also: generator params valid, model bbox = standard
    python3 scripts/verify.py --build123d 2       # load N downloaded files per vendor with build123d

Vendor parts are link-only: part.toml pins ``[model] url``, ``sha256`` and ``size_bytes`` (and the
same for ``extra_files``); the files themselves are only in the git-ignored ``downloads/`` (when
collect.py has run), where their hashes are checked. Generated fasteners commit their STEP. Exit
status is non-zero when a check fails.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tomllib
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import DOWNLOADS, ROOT, sha256_file  # noqa: E402

REQUIRED_LINK = {
    "part": ["name", "manufacturer", "mpn", "category", "subcategory", "product_url", "source"],
    "model": ["file", "url", "sha256", "size_bytes"],
    "license": ["license", "terms_url", "terms_quote", "assessment", "distribution"],
    "catalog": ["source_url", "source_page", "downloaded"],
}
REQUIRED_GEN = {
    "part": ["name", "description", "category", "subcategory", "product_url"],
    "model": ["file", "generator", "params", "sha256", "size_bytes", "thumbnail"],
    "specs": ["standard", "size"],
    "purchase": ["options"],
}
SHA = re.compile(r"^[0-9a-f]{64}$")


def tracked() -> list[tuple[str, int]]:
    git = shutil.which("git")
    if not git or not (ROOT / ".git").exists():
        return []
    out = subprocess.run([git, "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True).stdout
    rows = []
    for f in filter(None, out.split("\0")):
        p = ROOT / f
        rows.append((f, p.stat().st_size if p.is_file() else 0))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--generated", action="store_true", help="check generator params and bboxes (needs Harvest)")
    ap.add_argument("--build123d", type=int, default=0)
    args = ap.parse_args()
    errors: list[str] = []
    hashes: dict[str, list[str]] = defaultdict(list)
    per_vendor: dict[str, list[tuple[int, Path]]] = defaultdict(list)
    linked_bytes = checked = 0
    tomls = sorted(ROOT.glob("*/*/*/part.toml"))
    gen_rows = []
    for t in tomls:
        rel = t.parent.relative_to(ROOT).as_posix()
        d = tomllib.loads(t.read_text())
        m = d.get("model", {})
        generated = bool(m.get("generator"))
        for table, keys in (REQUIRED_GEN if generated else REQUIRED_LINK).items():
            for k in keys:
                if not d.get(table, {}).get(k):
                    errors.append(f"{rel}: missing [{table}].{k}")
        if m.get("thumbnail") and not (t.parent / m["thumbnail"]).is_file():
            errors.append(f"{rel}: thumbnail missing")
        steps_here = [p.name for p in t.parent.iterdir() if p.suffix.lower() in (".step", ".stp")]
        if generated:
            step = t.parent / m.get("file", "")
            if not step.is_file():
                errors.append(f"{rel}: generated model {m.get('file')} missing")
            elif sha256_file(step) != m.get("sha256"):
                errors.append(f"{rel}: generated model sha256 mismatch")
            if set(steps_here) - {m.get("file")}:
                errors.append(f"{rel}: unexpected model files {sorted(set(steps_here) - {m.get('file')})}")
            gen_rows.append((rel, m))
            continue
        if steps_here:
            errors.append(f"{rel}: vendor file(s) in the part folder (must stay in downloads/): {steps_here}")
        if not re.match(r"https?://", m.get("url", "")):
            errors.append(f"{rel}: [model].url is not a URL")
        files = [(m.get("file"), m.get("sha256"), m.get("size_bytes"), m.get("url"))]
        extras = m.get("extra_files", []) or []
        for key in ("extra_urls", "extra_sha256", "extra_size_bytes"):
            if len(m.get(key, []) or []) != len(extras):
                errors.append(f"{rel}: {key} has {len(m.get(key, []) or [])} entries for {len(extras)} extra_files")
        files += list(zip(extras, m.get("extra_sha256", []), m.get("extra_size_bytes", []), m.get("extra_urls", [])))
        for name, sha, size, url in files:
            if not SHA.match(str(sha or "")):
                errors.append(f"{rel}/{name}: bad sha256 pin")
            linked_bytes += size or 0
            hashes[sha].append(f"{rel}/{name}")
            p = DOWNLOADS / rel / (name or "")
            if p.is_file():
                checked += 1
                if sha256_file(p) != sha:
                    errors.append(f"{rel}/{name}: downloads/ copy does not match the pinned sha256")
                elif p.stat().st_size != size:
                    errors.append(f"{rel}/{name}: size_bytes {size} != {p.stat().st_size}")
                per_vendor[rel.split("/")[0]].append((p.stat().st_size, p))
        if m.get("loads_in_ocp") is False:
            errors.append(f"{rel}: OpenCascade could not load it ({m.get('load_error', '')})")
    for sha, files in hashes.items():
        if len(files) > 1:
            errors.append("duplicate pins: " + ", ".join(files))
    index = json.loads((ROOT / "index.json").read_text())
    if index["count"] != len(tomls):
        errors.append(f"index.json lists {index['count']} parts, found {len(tomls)} part.toml")
    known = {t.parent.relative_to(ROOT).as_posix() for t in tomls}
    for old, new in (index.get("aliases") or {}).items():
        if new not in known:
            errors.append(f"index.json alias {old} -> {new}: no such part")
    if args.generated:
        try:
            from harvest.library.generators import fastener as F
        except ImportError:
            sys.exit("--generated needs Harvest: uv run --project <harvest>/engine python scripts/verify.py --generated")
        for rel, m in gen_rows:
            try:
                exp = F.expected_bbox(m["params"])
            except ValueError as e:
                errors.append(f"{rel}: bad generator params: {e}")
                continue
            got = m.get("bbox_mm")
            if not got or max(abs(a - b) for ra, rb in zip(got, exp) for a, b in zip(ra, rb)) > 0.01:
                errors.append(f"{rel}: bbox {got} differs from the standard's {exp}")
            if m.get("generator_version") != F.VERSION:
                errors.append(f"{rel}: generated with fastener v{m.get('generator_version')}, Harvest has v{F.VERSION}: "
                              "re-run scripts/fasteners.py --force")
    rows = tracked()
    tracked_bytes = sum(s for _, s in rows)
    for f, _ in rows:
        if f.lower().endswith((".step", ".stp")) and not f.startswith("fasteners/"):
            errors.append(f"vendor model file tracked by git: {f}")
        if f.startswith("downloads/"):
            errors.append(f"downloads/ file tracked by git: {f}")

    gen_bytes = sum((ROOT / rel / m["file"]).stat().st_size for rel, m in gen_rows if (ROOT / rel / m.get("file", "")).is_file())
    print(f"{len(tomls)} parts: {len(tomls) - len(gen_rows)} link-only ({linked_bytes / 1e6:.0f} MB of vendor files "
          f"linked, {checked} present in downloads/ and checked), {len(gen_rows)} generated ({gen_bytes / 1e6:.1f} MB STEP)")
    if rows:
        print(f"git tracks {len(rows)} files, {tracked_bytes / 1e6:.1f} MB")
    if args.build123d:
        sample = [str(p) for items in per_vendor.values() for _, p in sorted(items, key=lambda x: x[0])[:args.build123d]]
        code = ("import sys\nfrom build123d import import_step\nbad = 0\n"
                "for f in sys.argv[1:]:\n"
                "    try:\n        s = import_step(f); bb = s.bounding_box()\n"
                "        print('build123d ok', len(s.solids()), 'solids', [round(x, 1) for x in (bb.size.X, bb.size.Y, bb.size.Z)], f)\n"
                "    except Exception as e:\n        bad += 1; print('build123d FAIL', f, e)\n"
                "sys.exit(1 if bad else 0)\n")
        uv = shutil.which("uv")
        proc = subprocess.run([uv, "run", "--no-project", "--quiet", "--with", "build123d", "python", "-I", "-c", code,
                               *sample], capture_output=True, text=True, timeout=3600)
        print(proc.stdout.strip().replace(str(ROOT) + "/", ""))
        if proc.returncode:
            errors.append("build123d sample failed: " + (proc.stderr.strip().splitlines() or ["?"])[-1])
    for e in errors:
        print("ERROR", e)
    print("OK" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
