"""Littelfuse SMCJ30A: 30 V stand-off, 1500 W unidirectional TVS diode in SMC (DO-214AB).

A harvest-models part model for circuit-synth's board simulator: circuit-synth's ``Diode`` with the data
sheet's ratings (stand-off check of the protected rail) and a SPICE diode whose breakdown is the data
sheet's VBR at 1 mA, with the slope of its rated 10/1000 us pulse.
"""

from __future__ import annotations

import fnmatch

from circuit_synth.boardsim.netlist import Part
from circuit_synth.boardsim.parts.base import Fidelity, register
from circuit_synth.boardsim.parts.discrete import Diode, fit_diode

from . import pins as data


@register
class SMCJ30A(Diode):
    name = "SMCJ30A"
    mpn = ("SMCJ30A", "SMCJ30A-*", "SMCJ30AHE3*")
    doc = data.DOC
    summary = "30 V stand-off, 1500 W unidirectional TVS (SMC)"
    pins = data.PINS
    pairs = (("A", "K"),)
    ratings = {
        "vrwm": 30.0,
        "vz": (33.3, 35.05, 36.8),  # VBR at 1 mA; no typical stated, the middle is used
        "vclamp": 48.4,  # max at IPP, 10/1000 us
        "ipp": 31.0,
        "ppp": 1500.0,
        "pd_max": 6.5,  # infinite heat sink, TL = 50 degC
        "ir_max": 1e-6,  # at 30 V
        "vf": [(100.0, None, 3.5)],  # single die, unidirectional only
        "ifsm": 200.0,
    }
    # Forward: figure 8 (typical, single die, read by eye) 0.75 V at 1 A, 1.0 V at 10 A.
    # Breakdown: slope (48.4 V - 36.8 V) / 31 A = 0.374 Ohm from the maximum figures.
    # Capacitance: figure 5 (typical) about 3 nF at 0 V, 1.2 nF at the stand-off voltage.
    diode = fit_diode([(1.0, 0.75), (10.0, 1.0)], cj=3.0e-9, bv=35.05, ibv=1e-3, r_bv=0.374)
    fidelity = Fidelity(
        "data sheet fit",
        captures=(
            "breakdown at VBR 33.3 / 35.05 / 36.8 V (1 mA) as a corner parameter, slope through VC 48.4 V at 31 A",
            "forward drop through figure 8's typical points (single die)",
            "check: highest level of the protected rail against the 30 V stand-off voltage",
        ),
        omits=(
            "heating during a pulse (most of the 10/1000 us clamp voltage): the model reads high for pulses of microseconds",
            "temperature coefficient of VBR (about 0.1 %/degC), leakage below breakdown, reverse recovery",
            "pulse energy against PPPM: compare a simulated pulse with figure 2 by hand",
        ),
        figures=("maximum ratings", "electrical characteristics (SMCJ30A)", "figures 2, 5 and 8"),
    )

    def matches(self, part: Part) -> bool:
        """By the part number when there is one (other makers sell a "SMCJ30A" with another data sheet), else by the value."""
        if part.mpn:
            return any(fnmatch.fnmatchcase(part.mpn, pat) for pat in self.mpn)
        return fnmatch.fnmatchcase(part.value, "SMCJ30A")


__all__ = ["SMCJ30A"]
