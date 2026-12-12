"""Littelfuse SMBJ33CA: 33 V stand-off, 600 W bidirectional TVS diode in SMB (DO-214AA).

A harvest-models part model for circuit-synth's board simulator: circuit-synth's ``Diode`` (bidirectional)
with the data sheet's ratings and a SPICE pair of junctions back to back.

The value text "SMBJ33CA" is shared with other makers' parts (Diodes Incorporated's SMBJ33CA-13-F has a
different breakdown range), so this model claims a part by its part number when it has one and by its
value only when it has none.
"""

from __future__ import annotations

import fnmatch

from circuit_synth.boardsim.netlist import Part
from circuit_synth.boardsim.parts.base import Fidelity, register
from circuit_synth.boardsim.parts.discrete import Diode, fit_diode

from . import pins as data


@register
class SMBJ33CA_Littelfuse(Diode):
    name = "SMBJ33CA"
    mpn = ("SMBJ33CA", "SMBJ33CAHE3*", "SMBJ33CA-E3*")
    doc = data.DOC
    summary = "33 V stand-off, 600 W bidirectional TVS (SMB), Littelfuse"
    pins = data.PINS
    bidirectional = True
    pairs = (("1", "2"),)
    ratings = {
        "vrwm": 33.0,
        "vz": (36.7, 38.65, 40.6),  # VBR at 1 mA; no typical stated, the middle is used
        "vclamp": 53.3,
        "ipp": 11.3,
        "ppp": 600.0,
        "pd_max": 5.0,
        "ir_max": 1e-6,
        "vbr_tempco_max": 0.097e-2,
    }
    # Two junctions back to back: one breaks down, the other adds a forward drop of about 0.6 V.
    # Slope (53.3 V - 40.6 V) / 11.3 A = 1.12 Ohm from the maximum figures, split over the two junctions.
    # Capacitance: figure 5 about 0.5 nF at 0 V (bidirectional): two junctions of 1 nF in series.
    diode = fit_diode([(1e-3, 0.60), (1.0, 0.85)], cj=1.0e-9, bv=38.65 - 0.6, ibv=1e-3, r_bv=0.562)
    fidelity = Fidelity(
        "data sheet fit",
        captures=(
            "breakdown either way at VBR 36.7 / 38.65 / 40.6 V (1 mA) as a corner parameter, slope through VC 53.3 V at 11.3 A",
            "VBR temperature coefficient (0.097 %/degC max) with the deck's temperature",
            "check: highest level across the part against the 33 V stand-off voltage",
        ),
        omits=(
            "heating during a pulse: the model reads high for pulses of microseconds",
            "leakage below breakdown; pulse energy against PPPM (figure 2, by hand)",
        ),
        figures=("maximum ratings", "electrical characteristics (SMBJ33CA)", "figures 2 and 5"),
    )

    def matches(self, part: Part) -> bool:
        if part.mpn:
            return any(fnmatch.fnmatchcase(part.mpn, pat) for pat in self.mpn)
        return fnmatch.fnmatchcase(part.value, "SMBJ33CA")


__all__ = ["SMBJ33CA_Littelfuse"]
