"""Texas Instruments ISO1044: isolated CAN FD transceiver, 1.71 V to 5.5 V logic side, 5 V bus side.

A harvest-models part model for circuit-synth's board simulator: pin data with VCC1-dependent logic
levels, and checks of the bus-side bypass capacitors (against GND2, which may be an isolated ground)
and of the termination between CANH and CANL. No SPICE.
"""

from __future__ import annotations

from typing import Any

from circuit_synth.boardsim.netlist import Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, PartModel, register
from circuit_synth.boardsim.results import INFO, MARGIN, PASS, WARN, Result
from circuit_synth.boardsim.values import fmt

from . import pins as data

DOC = data.DOC


@register
class ISO1044(PartModel):
    name = "ISO1044"
    mpn = ("ISO1044*",)
    doc = DOC
    summary = "isolated CAN FD transceiver, 5 Mbps, 1.71 V to 5.5 V logic supply, 4.5 V to 5.5 V bus supply"
    pins = data.PINS
    fidelity = Fidelity(
        "pin data",
        captures=(
            "TXD / RXD levels as functions of VCC1 (6.5), RXD as a push-pull output on VCC1",
            "VCC1 and VCC2 ranges and absolute maxima, bus pins +/-58 V",
            "checks: 0.1 uF + 4.7 uF on VCC2 to GND2, 0.1 uF on VCC1, bus termination between CANH and CANL",
        ),
        omits=(
            "the TXD internal pull-up (value not stated; the data sheet says not to rely on it)",
            "bus driver and receiver levels, loop delay, the dominant time-out (in the notes only)",
            "supply currents in the power budget (ICC2 up to 70 mA dominant: in the notes)",
            "isolation ratings; no SPICE model",
        ),
        figures=("pin functions", "6.1 / 6.3 / 6.5", "8.3.3.4", "section 10 power supply recommendations"),
    )

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        out: list[Result] = []
        for pin, gnd, need in (("VCC1", "GND1", (100e-9,)), ("VCC2", "GND2", (100e-9, 4.7e-6))):
            net, ref = u.pin_net(part, pin), u.pin_net(part, gnd)
            if not net:
                continue
            items = u.caps(an.board, net, ref or "GND")
            total = sum(v.nominal for _p, v, _o in items)
            ok = total >= 0.9 * sum(need) and any(v.nominal <= 220e-9 for _p, v, _o in items)
            out.append(Result("", f"{who}: {pin} bypass to {ref or gnd}", PASS if ok else WARN,
                              ", ".join(f"{p.ref} {fmt(v.nominal, 'F')}" for p, v, _o in items) or "none",
                              " + ".join(fmt(x, "F") for x in need), f"{DOC}, section 10",
                              "Every capacitor between the supply and its own side's ground; placement not checked.",
                              "" if ok else MARGIN))
        high, low = u.pin_net(part, "CANH"), u.pin_net(part, "CANL")
        if high and low:
            term = [(r, v) for r, v, o in u.resistors(an.board, high) if o == low]
            if term:
                r = 1 / sum(1 / v.nominal for _r, v in term)
                ok = 100 <= r <= 130
                out.append(Result("", f"{who}: bus termination on the board", PASS if ok else WARN,
                                  f"{', '.join(x.ref for x, _v in term)}: {fmt(r, 'ohm')} between CANH and CANL",
                                  "120 ohm at each end of the bus", "ISO 11898-2 (100 to 130 ohm per termination)",
                                  "Right only when this board sits at an end of the bus.", "" if ok else MARGIN))
            else:
                split = [r for r, _v, o in u.resistors(an.board, high) if o != low]
                out.append(Result("", f"{who}: bus termination on the board", INFO,
                                  "split termination" if split else "none", "", "ISO 11898-2"))
        return out


__all__ = ["ISO1044"]
