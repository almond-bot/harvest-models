"""onsemi BAT54SL (BAT54SLT1G): 30 V, 200 mA dual Schottky diode in series, SOT-23.

A harvest-models part model for circuit-synth's board simulator: circuit-synth's ``Diode`` with two
junctions (pin 1 -> 3 and pin 3 -> 2), the data sheet's ratings and a SPICE diode through its typical
forward voltages. Used as a charge-pump clamp / peak detector.
"""

from __future__ import annotations

from circuit_synth.boardsim.parts.base import Fidelity, register
from circuit_synth.boardsim.parts.discrete import Diode, fit_diode

from . import pins as data


@register
class BAT54S(Diode):
    name = "BAT54S"
    mpn = ("BAT54SLT*", "SBAT54SLT*", "BAT54SL")
    doc = data.DOC
    summary = "30 V, 200 mA dual Schottky diode, series (SOT-23)"
    pins = data.PINS
    pairs = (("1", "3"), ("3", "2"))
    ratings = {
        "vr_max": 30,
        "if_max": 0.2,
        "ifrm": 0.3,
        "ifsm": 0.6,
        "vf": [(0.1e-3, 0.22, 0.24), (1e-3, 0.29, 0.32), (10e-3, 0.35, 0.40), (30e-3, 0.41, 0.50), (100e-3, 0.52, 0.80)],
        "cj": 10e-12,  # max at VR = 1 V (7.6 pF typical)
        "ptot_max": 0.225,
        # Table: 0.15 uA typical, 2.0 uA max at 25 V.
        "leak": (0.15e-6, 0.15e-6, 2e-6),
        "leak_v": 25.0,
    }
    diode = fit_diode([(0.1e-3, 0.22), (10e-3, 0.35), (100e-3, 0.52)], cj=11e-12, bv=35.0, ibv=1e-4)
    fidelity = Fidelity(
        "data sheet fit",
        captures=(
            "both junctions, each through the table's typical forward voltages (0.22 / 0.35 / 0.52 V at 0.1 / 10 / 100 mA)",
            "capacitance 7.6 pF at 1 V (11 pF at 0 V with m = 0.4), leakage 0.15 / 2 uA at 25 V as a corner parameter",
            "checks: reverse voltage of each junction against 30 V; leakage into resistive nodes",
        ),
        omits=(
            "temperature dependence of the forward drop and of the leakage (typical curves only)",
            "reverse recovery (5 ns max); breakdown is put at 35 V to keep the model finite",
        ),
        figures=("maximum ratings", "electrical characteristics"),
    )


__all__ = ["BAT54S"]
