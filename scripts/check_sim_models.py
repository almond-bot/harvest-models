#!/usr/bin/env python3
"""Check the simulation models in sim/ against circuit-synth's board simulator.

    uv run --project <circuit-synth> python scripts/check_sim_models.py            # tests in sim/tests
    uv run --project <circuit-synth> python scripts/check_sim_models.py --designs ~/circuits-py/designs

1. ``pytest sim/tests``: every ``sim/<manufacturer>/<family>/model.py`` loads with circuit-synth's
   ``load_path``, its ``part.toml`` agrees with the model, its MPN patterns find it for the MPNs it
   lists, no vendor file is in ``sim/``, and each model runs on a block of a real design (netlist
   fixtures in sim/tests/blocks.py), the SPICE ones under ngspice when it is installed.
2. With ``--designs DIR``: every design folder under DIR that has ``sim/board.toml`` is copied to
   ``~/.cache/harvest-models-sim/<name>`` (the original is never written) and ``cs sim check`` runs
   on the copy with ``CS_SIM_MODEL_PATH`` set to this repository's sim/. Designs without a
   ``sim/board.toml`` are listed as skipped: their input voltages are not known.

Needs the Almond circuit-synth fork with ``CS_SIM_MODEL_PATH`` (branch sim-model-path or later).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIM = ROOT / "sim"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "harvest-models-sim"


def run_tests(extra: list[str]) -> int:
    import pytest

    return pytest.main(["-q", "-p", "no:cacheprovider", "--rootdir", str(ROOT), str(SIM / "tests"), *extra])


def run_designs(designs: Path) -> int:
    worst = 0
    for d in sorted(p for p in designs.iterdir() if p.is_dir()):
        if not (d / "sim" / "board.toml").is_file():
            print(f"skip {d.name}: no sim/board.toml")
            continue
        copy = CACHE / d.name
        if copy.exists():
            shutil.rmtree(copy)
        shutil.copytree(d, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.kicad_pcb", "*.step"))
        env = dict(os.environ, CS_SIM_MODEL_PATH=str(SIM))
        print(f"== cs sim check {d.name} (copy in {copy})", flush=True)
        r = subprocess.run(["cs", "sim", "check", str(copy)], env=env)
        worst = max(worst, r.returncode)
    return worst


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--designs", type=Path, help="a folder of circuit-synth designs to run `cs sim check` on (copies)")
    ap.add_argument("pytest_args", nargs="*", help="passed to pytest")
    args = ap.parse_args()
    try:
        import circuit_synth.boardsim.parts as parts
    except ImportError:
        sys.exit("circuit-synth is not importable: uv run --project <circuit-synth> python scripts/check_sim_models.py")
    if not hasattr(parts, "load_path"):
        sys.exit("this circuit-synth has no load_path (CS_SIM_MODEL_PATH): use the Almond fork, branch sim-model-path")
    code = run_tests(args.pytest_args)
    if args.designs:
        code = max(code, run_designs(args.designs.expanduser()))
    return int(code)


if __name__ == "__main__":
    sys.exit(main())
