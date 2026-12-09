"""Render one STEP to a PNG thumbnail with the Harvest engine's OCP worker + mesh renderer.

Runs inside an environment that has OCP (``uv run --no-project --with cadquery-ocp-novtk``):

    python -I thumbs_worker.py <engine parts dir> <model.step> <out.png> <out.json>

Writes the PNG and a JSON summary: bbox/size (mm), solids, volume, triangles.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path


def load(parts_dir: Path, name: str):
    spec = importlib.util.spec_from_file_location(f"_harvest_{name}", parts_dir / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    parts_dir, step, png, out_json = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    worker, mesh = load(parts_dir, "_ocp_worker"), load(parts_dir, "mesh")
    with tempfile.TemporaryDirectory(prefix="hm-thumb-") as tmp:
        stl, js = Path(tmp) / "m.stl", Path(tmp) / "m.json"
        info = worker.run(step, str(stl), str(js), None)
        tris = mesh.read_stl(stl.read_bytes())
    b = mesh.bounds(tris)
    png.parent.mkdir(parents=True, exist_ok=True)
    if len(tris):
        mesh.write_png(tris, png)
    solids = info.get("solids") or []
    out = {
        "triangles": info.get("triangles", 0),
        "bodies": len(solids) or None,
        "shells": info.get("shells", 0),
        "volume_mm3": round(sum(s["volume_mm3"] for s in solids), 3) if solids else None,
        "bbox_mm": b.as_list(),
        "size_mm": [round(v, 3) for v in b.size],
        "png": bool(len(tris)),
    }
    out_json.write_text(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
