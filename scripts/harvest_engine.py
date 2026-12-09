"""Optional reuse of the Harvest engine's model helpers (no install needed).

Harvest's ``harvest/parts/stepfile.py`` (STEP header/units/bodies), ``mesh.py`` (STL I/O,
PNG thumbnail) and ``_ocp_worker.py`` (OpenCascade tessellation) are standalone modules, so
they are loaded straight from an engine checkout. Point ``HARVEST_ENGINE`` at the Harvest
repo (or its ``engine/src/harvest/parts`` folder) if it is not found automatically. Without
it, part.toml simply has fewer [model] fields and no thumbnail.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

# [model] keys produced by thumbs.py (kept while the model file is unchanged)
RENDER_KEYS = ("bodies", "triangles", "volume_mm3", "bbox_mm", "size_mm", "thumbnail", "thumbnail_sha256",
               "loads_in_ocp", "load_error")


def parts_dir() -> Path | None:
    cands = []
    env = os.environ.get("HARVEST_ENGINE")
    if env:
        p = Path(env).expanduser()
        cands += [p, p / "engine/src/harvest/parts", p / "src/harvest/parts", p / "harvest/parts"]
    spec = importlib.util.find_spec("harvest")
    if spec and spec.submodule_search_locations:
        cands += [Path(x) / "parts" for x in spec.submodule_search_locations]
    home = Path.home()
    cands += sorted(home.glob(".paradev/worktrees/harvest/*/engine/src/harvest/parts"))
    cands += [home / "harvest/engine/src/harvest/parts", home / "src/harvest/engine/src/harvest/parts"]
    for c in cands:
        if (c / "stepfile.py").is_file() and (c / "mesh.py").is_file():
            return c
    return None


def load(name: str):
    d = parts_dir()
    if not d or not (d / f"{name}.py").is_file():
        return None
    spec = importlib.util.spec_from_file_location(f"_harvest_{name}", d / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    import sys

    sys.modules[spec.name] = mod  # dataclasses need the module registered
    spec.loader.exec_module(mod)
    return mod


_stepfile = None


def inspect_step(data: bytes) -> dict:
    """The [model] fields `harvest parts import-model` records from the STEP text."""
    global _stepfile
    if _stepfile is None:
        _stepfile = load("stepfile") or False
    if not _stepfile:
        return {}
    info = _stepfile.inspect(data)
    out = {"units": info.units, "units_declared": info.units_declared, "bodies": info.bodies,
           "solids": info.solids, "assembly": info.is_assembly}
    if info.products:
        out["body_names"] = info.products[:50]
    if info.originating_system:
        out["authoring_tool"] = info.originating_system
    if info.schema:
        out["schema"] = info.schema
    return out
