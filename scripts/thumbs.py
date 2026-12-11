#!/usr/bin/env python3
"""Render missing thumbnails and verify every model loads in OpenCascade.

    python3 scripts/thumbs.py [--force] [--timeout 600] [--only SUBSTR]

For each ``*/*/*/part.toml`` whose model (in ``downloads/`` for vendor parts: run collect.py
first) has no thumbnail for its current sha256, runs
``thumbs_worker.py`` (one isolated process per model, so a crash or hang in OpenCascade
only affects that model) in a ``uv run --with cadquery-ocp-novtk`` environment, writes
``.harvest/preview.png`` (256 px isometric, transparent; the same renderer as
``harvest parts import-model``) and records in [model]: loads_in_ocp, bodies, triangles,
volume_mm3, bbox_mm, size_mm, thumbnail, thumbnail_sha256 (or load_error).
Needs ``uv`` and a Harvest engine checkout (see harvest_engine.py).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common  # noqa: E402
from common import CACHE, DOWNLOADS, HEADER, ROOT, dumps_toml  # noqa: E402
import harvest_engine  # noqa: E402

OCP_PACKAGE = os.environ.get("HARVEST_OCP_PACKAGE", "cadquery-ocp-novtk")


def ocp_python() -> str:
    """A persistent venv with OpenCascade (``uv run --with`` environments are temporary)."""
    uv = shutil.which("uv")
    if not uv:
        sys.exit("uv is required (https://docs.astral.sh/uv/)")
    venv = CACHE / "ocp-venv"
    py = venv / "bin" / "python"
    if not py.is_file():
        for cmd in ([uv, "venv", "--quiet", "--python", "3.12", str(venv)],
                    [uv, "pip", "install", "--quiet", "--python", str(py), OCP_PACKAGE]):
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
            if out.returncode:
                sys.exit("could not create the OCP environment: " + out.stderr[-500:])
    return str(py)


def model_path(toml_path: Path) -> Path | None:
    """The part's STEP: in the part folder (generated fasteners) or in downloads/ (vendor files)."""
    m = tomllib.loads(toml_path.read_text()).get("model", {})
    if not m.get("file") or m.get("generator"):  # generated fasteners: scripts/fasteners.py renders them
        return None
    rel = toml_path.parent.relative_to(ROOT)
    for p in (toml_path.parent / m["file"], DOWNLOADS / rel / m["file"]):
        if p.is_file():
            return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--only")
    args = ap.parse_args()
    parts = harvest_engine.parts_dir()
    if not parts:
        sys.exit("Harvest engine not found; set HARVEST_ENGINE to the Harvest repo")
    py = ocp_python()
    worker = Path(__file__).with_name("thumbs_worker.py")
    todo = [t for t in common.part_tomls() if model_path(t) is not None]
    todo.sort(key=lambda t: model_path(t).stat().st_size)
    done = failed = 0
    for toml_path in todo:
        if args.only and args.only not in str(toml_path):
            continue
        d = tomllib.loads(toml_path.read_text())
        m = d["model"]
        if not args.force and m.get("thumbnail_sha256") == m.get("sha256") and ("thumbnail" in m or "load_error" in m):
            continue
        pdir = toml_path.parent
        step = model_path(toml_path)
        png = pdir / ".harvest" / "preview.png"
        with tempfile.TemporaryDirectory(prefix="hm-thumbs-") as tmp:
            js = Path(tmp) / "out.json"
            try:
                proc = subprocess.run([py, "-I", str(worker), str(parts), str(step), str(png), str(js)],
                                      capture_output=True, text=True, timeout=args.timeout, cwd=tmp)
                ok = proc.returncode == 0 and js.is_file()
                err = "" if ok else ((proc.stderr or proc.stdout).strip().splitlines() or ["worker failed"])[-1]
            except subprocess.TimeoutExpired:
                ok, err = False, f"timed out after {args.timeout:.0f}s"
            info = json.loads(js.read_text()) if ok else {}
        for k in harvest_engine.RENDER_KEYS:
            if k != "bodies":
                m.pop(k, None)
        m["thumbnail_sha256"] = m.get("sha256")
        if ok:
            m["loads_in_ocp"] = True
            for k in ("bodies", "triangles", "volume_mm3", "bbox_mm", "size_mm"):
                if info.get(k) is not None:
                    m[k] = info[k]
            if info.get("png"):
                m["thumbnail"] = ".harvest/preview.png"
            done += 1
        else:
            m["loads_in_ocp"] = False
            m["load_error"] = err[:300]
            failed += 1
        toml_path.write_text(dumps_toml(d, HEADER))
        print(f"{'ok  ' if ok else 'FAIL'} {pdir.relative_to(ROOT)}" + ("" if ok else f"  {err[:150]}"), flush=True)
    print(f"rendered {done}, failed {failed}")
    import collect  # refresh index.json with sizes/thumbnails

    collect.write_index(collect.build_index())
    return 0


if __name__ == "__main__":
    sys.exit(main())
