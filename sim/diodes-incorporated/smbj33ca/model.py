"""Diodes Incorporated SMBJ33CA-13-F: 33 V stand-off, 600 W bidirectional TVS diode in SMB (DO-214AA).

A harvest-models part model for circuit-synth's board simulator: circuit-synth's ``Diode`` (bidirectional)
with this data sheet's ratings and a SPICE pair of junctions back to back. It is matched by Diodes
Incorporated's ordering codes (-13-F reel), so a symbol whose value says "SMBJ33CA" gets the data sheet of
the part that is bought.
"""

from __future__ import annotations

from circuit_synth.boardsim.parts.base import Fidelity, register
from circuit_synth.boardsim.parts.discrete import Diode, fit_diode

from . import pins as data


@register
class SMBJ33CA_Diodes(Diode):
    name = "SMBJ33CA-13-F"
    mpn = ("SMBJ33CA-13*", "SMBJ33CA-7*")
    doc = data.DOC
    summary = "33 V stand-off, 600 W bidirectional TVS (SMB), Diodes Incorporated"
    pins = data.PINS
    bidirectional = True
    pairs = (("1", "2"),)
    ratings = {
        "vrwm": 33.0,
        "vz": (36.7, 39.45, 42.2),  # VBR at 1 mA; no typical stated, the middle is used
        "vclamp": 53.3,
        "ipp": 11.3,
        "ppp": 600.0,
        "pd_max": 5.0,  # TL = 75 degC
        "ir_max": 5e-6,
    }
    # Slope (53.3 V - 42.2 V) / 11.3 A = 0.98 Ohm from the maximum figures, split over the two junctions.
    # Capacitance: ESTIMATE, the Littelfuse SMBJ figure's 0.5 nF at 0 V: two junctions of 1 nF in series.
    diode = fit_diode([(1e-3, 0.60), (1.0, 0.85)], cj=1.0e-9, bv=39.45 - 0.6, ibv=1e-3, r_bv=0.491)
    fidelity = Fidelity(
        "data sheet fit",
        captures=(
            "breakdown either way at VBR 36.7 / 39.45 / 42.2 V (1 mA) as a corner parameter, slope through VC 53.3 V at 11.3 A",
            "check: highest level across the part against the 33 V stand-off voltage",
        ),
        omits=(
            "heating during a pulse: the model reads high for pulses of microseconds",
            "temperature coefficient of VBR (not stated), leakage below breakdown, the capacitance (an estimate)",
        ),
        figures=("maximum ratings", "electrical characteristics (SMBJ33(C)A)"),
    )


__all__ = ["SMBJ33CA_Diodes"]
