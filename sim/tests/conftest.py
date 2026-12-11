"""Load the sim models of this repository into circuit-synth once per test session.

Run with circuit-synth's environment (the Almond fork, branch sim-model-path or later):

    uv run --project <circuit-synth> python -m pytest sim/tests
    uv run --project <circuit-synth> python scripts/check_sim_models.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parent.parent

needs_ngspice = pytest.mark.skipif(shutil.which("ngspice") is None, reason="ngspice is not installed")


@pytest.fixture(scope="session")
def loaded() -> list[str]:
    from circuit_synth.boardsim.parts import load_path

    names = load_path(SIM)
    return names


def pytest_configure(config):
    config.addinivalue_line("markers", "spice: runs ngspice")
