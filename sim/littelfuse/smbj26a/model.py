"""Littelfuse SMBJ26A: 26 V stand-off, 600 W unidirectional TVS diode in SMB (DO-214AA).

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
class SMBJ26A(Diode):
    name = "SMBJ26A"
    mpn = ("SMBJ26A", "SMBJ26A-*", "SMBJ26AHE3*")
    doc = data.DOC
    summary = "26 V stand-off, 600 W unidirectional TVS (SMB)"
    pins = data.PINS
    pairs = (("A", "K"),)
    ratings = {
        "vrwm": 26.0,
        "vz": (28.9, 30.4, 31.9),  # VBR at 1 mA; no typical stated, the middle is used
        "vclamp": 42.1,  # max at IPP, 10/1000 us
        "ipp": 14.3,
        "ppp": 600.0,
        "pd_max": 5.0,
        "ir_max": 1e-6,
        "vbr_tempco_max": 0.093e-2,  # per degC
        "vf": [(50.0, None, 3.5)],
        "ifsm": 100.0,
    }
    # Forward: figure 7 (typical, single die, read by eye) 0.75 V at 1 A, 0.95 V at 10 A.
    # Breakdown: slope (42.1 V - 31.9 V) / 14.3 A = 0.713 Ohm from the maximum figures.
    # Capacitance: figure 5 (typical) about 1.5 nF at 0 V, 0.5 nF at the stand-off voltage.
    diode = fit_diode([(1.0, 0.75), (10.0, 0.95)], cj=1.5e-9, bv=30.4, ibv=1e-3, r_bv=0.713)
    fidelity = Fidelity(
        "data sheet fit",
        captures=(
            "breakdown at VBR 28.9 / 30.4 / 31.9 V (1 mA) as a corner parameter, slope through VC 42.1 V at 14.3 A",
            "VBR temperature coefficient (0.093 %/degC max) with the deck's temperature",
            "forward drop through figure 7's typical points (single die)",
            "check: highest level of the protected rail against the 26 V stand-off voltage",
        ),
        omits=(
            "heating during a pulse: the model reads high for pulses of microseconds",
            "leakage below breakdown, reverse recovery, pulse energy against PPPM (figure 2, by hand)",
        ),
        figures=("maximum ratings", "electrical characteristics (SMBJ26A)", "figures 2, 5 and 7"),
    )

    def matches(self, part: Part) -> bool:
        """By the part number when there is one (other makers sell a "SMBJ26A" with another data sheet), else by the value."""
        if part.mpn:
            return any(fnmatch.fnmatchcase(part.mpn, pat) for pat in self.mpn)
        return fnmatch.fnmatchcase(part.value, "SMBJ26A")


__all__ = ["SMBJ26A"]
