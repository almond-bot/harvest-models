"""onsemi 1N4148WS: 75 V, 150 mA small-signal switching diode in SOD-323F.

A harvest-models part model for circuit-synth's board simulator: circuit-synth's ``Diode`` with the data
sheet's ratings (reverse voltage, the rail it passes, leakage into resistive nodes) and a SPICE diode
through the typical forward curve, with its 4 ns recovery as transit time.
"""

from __future__ import annotations

from circuit_synth.boardsim.parts.base import Fidelity, register
from circuit_synth.boardsim.parts.discrete import Diode, fit_diode

from . import pins as data


@register
class D1N4148WS(Diode):
    name = "1N4148WS"
    mpn = ("1N4148WS*",)
    doc = data.DOC
    summary = "75 V, 150 mA small-signal switching diode (SOD-323F)"
    pins = data.PINS
    pairs = (("2", "1"),)  # anode pin 2, cathode pin 1 (band)
    ratings = {
        "vr_max": 75,
        "if_max": 0.15,
        "ifrm": 0.3,
        "ifsm": 4.0,  # 1 ms
        # (A, typ from figure 2 at 25 degC read by eye, max from the table)
        "vf": [(1e-3, 0.60, None), (10e-3, 0.72, 1.0), (100e-3, 0.93, None)],
        "cj": 4e-12,  # max at 0 V (0.57 pF typical, figure 1)
        "ptot_max": 0.2,
        "rth_ja": 500.0,
        # Figure 4 (typical) about 8 nA at 20 V, 25 degC; table: 25 nA max at 20 V.
        "leak": (8e-9, 8e-9, 25e-9),
        "leak_v": 20.0,
        "leak_hot": (150.0, 20e-6),
    }
    diode = fit_diode([(0.1e-3, 0.50), (1e-3, 0.60), (100e-3, 0.93)], cj=0.6e-12, bv=100.0, ibv=5e-3, tt=3e-9)
    fidelity = Fidelity(
        "data sheet fit",
        captures=(
            "forward drop through figure 2's typical points at 25 degC (0.50 / 0.60 / 0.93 V at 0.1 / 1 / 100 mA)",
            "capacitance 0.6 pF (figure 1), reverse recovery as a 3 ns transit time (trr 4 ns max)",
            "checks: reverse voltage against 75 V; the rail it passes (1 V max drop at 10 mA); leakage into resistive nodes",
        ),
        omits=(
            "temperature dependence of the forward drop; breakdown is put at the 100 V VRSM",
        ),
        figures=("absolute maximum ratings", "electrical characteristics", "figures 1, 2 and 4"),
    )


__all__ = ["D1N4148WS"]
