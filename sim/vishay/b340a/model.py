"""Vishay B340A: 40 V, 3 A Schottky rectifier in SMA (DO-214AC).

A harvest-models part model for circuit-synth's board simulator: circuit-synth's ``Diode`` with the data
sheet's ratings (reverse-voltage check, the rail it passes with its drop, leakage into high-impedance
nodes) and a SPICE diode through the typical forward curve.
"""

from __future__ import annotations

import fnmatch

from circuit_synth.boardsim.netlist import Part
from circuit_synth.boardsim.parts.base import Fidelity, register
from circuit_synth.boardsim.parts.discrete import Diode, fit_diode

from . import pins as data


@register
class B340A(Diode):
    name = "B340A"
    mpn = ("B340A", "B340A-E3*", "B340A-M3*", "B340AHE3*")
    doc = data.DOC
    summary = "40 V, 3 A Schottky rectifier (SMA)"
    pins = data.PINS
    pairs = (("A", "K"),)
    ratings = {
        "vr_max": 40,
        "if_max": 3.0,
        "ifsm": 65.0,
        # (A, typ from figure 3 at 25 degC read by eye, max from the table)
        "vf": [(0.1, 0.30, None), (1.0, 0.40, None), (3.0, 0.46, 0.55)],
        "cj": 180e-12,  # typ at 10 V, figure 5
        "rth_ja": 110.0,
        # Figure 4 (typical): about 10 uA at 30 V, 25 degC; table: 0.5 mA max at 40 V, 25 degC; about 5 mA at
        # 30 V and 125 degC (typical).
        "leak": (10e-6, 10e-6, 0.5e-3),
        "leak_v": 30.0,
        "leak_hot": (125.0, 5e-3),
    }
    # 850 pF at 0 V gives figure 5's 550 pF at 1 V with m = 0.4, vj = 0.5.
    diode = fit_diode([(0.1, 0.30), (1.0, 0.40), (3.0, 0.46)], cj=850e-12, bv=45.0, ibv=1e-3)
    fidelity = Fidelity(
        "data sheet fit",
        captures=(
            "forward drop through figure 3's typical points at 25 degC (0.30 / 0.40 / 0.46 V at 0.1 / 1 / 3 A)",
            "junction capacitance fitted to figure 5; leakage 10 uA typical / 0.5 mA maximum as a corner parameter",
            "checks: reverse voltage against 40 V; the rail it passes (0.55 V max drop at 3 A); leakage into resistive nodes",
        ),
        omits=(
            "temperature dependence of the forward drop (figure 3's 125 degC curve)",
            "reverse breakdown (none is specified: 45 V is used to keep the model finite), surge heating",
        ),
        figures=("maximum ratings", "electrical characteristics", "figures 3, 4 and 5"),
    )

    def matches(self, part: Part) -> bool:
        """By the part number when there is one (other makers sell a "B340A" with another data sheet), else by the value."""
        if part.mpn:
            return any(fnmatch.fnmatchcase(part.mpn, pat) for pat in self.mpn)
        return fnmatch.fnmatchcase(part.value, "B340A")


__all__ = ["B340A"]
