"""WIZnet W5500: hardwired TCP/IP Ethernet controller with an integrated 10/100 PHY, SPI, LQFP-48.

A harvest-models part model for circuit-synth's board simulator: pin data (5 V tolerant inputs, 3.3 V
outputs, internal pulls), and checks of what the data sheet asks the board for: 12.4 kohm 1 % on EXRES1,
4.7 uF on TOCAP, 10 nF on 1V2O, VBG floating, RSVD pin 23 on ground, and the PMODE straps. No SPICE.
"""

from __future__ import annotations

from typing import Any

from circuit_synth.boardsim.netlist import Board, Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, PartModel, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.values import fmt

from . import pins as data

DOC = data.DOC
MODES = {
    0b000: "10BT half duplex, no auto-negotiation",
    0b001: "10BT full duplex, no auto-negotiation",
    0b010: "100BT half duplex, no auto-negotiation",
    0b011: "100BT full duplex, no auto-negotiation",
    0b100: "100BT half duplex, auto-negotiation",
    0b101: "not used",
    0b110: "not used",
    0b111: "all capable, auto-negotiation",
}


def _pin(part: Part, number: str) -> str | None:
    p = part.pins.get(number)
    return p.net if p is not None else None


@register
class W5500(PartModel):
    name = "W5500"
    mpn = ("W5500*",)
    doc = DOC
    summary = "hardwired TCP/IP Ethernet controller, 10/100 PHY, SPI up to 80 MHz, 3.3 V, LQFP-48"
    pins = data.PINS
    fidelity = Fidelity(
        "pin data",
        captures=(
            "supplies 2.97 .. 3.63 V (4.6 V abs); 5 V tolerant logic inputs (VIH 2.0 V, VIL 0.8 V, 6 V abs); outputs "
            "VOH 2.4 V / VOL 0.4 V at 8 mA; internal pull-ups on SCSn, RSTn, PMODE and pull-downs on RSVD",
            "checks: EXRES1 12.4 kohm 1 % to ground, TOCAP 4.7 uF, 1V2O 10 nF, VBG floating, RSVD pin 23 grounded, "
            "PMODE straps (mode reported)",
        ),
        omits=(
            "the PHY's line interface (magnetics, termination) beyond pin data",
            "supply current in the power budget (128 .. 132 mA typical, no maximum: in the notes)",
            "SPI timing, the reset RC against the 500 us minimum (reported only when a capacitor and pull-up are found)",
        ),
        figures=("table 2 pin descriptions", "5.1 / 5.3 / 5.4 / 5.5", "figures 2 and 3"),
    )

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        board: Board = an.board
        out: list[Result] = []

        def cap_to_ground(net: str | None, want: float, what: str, lo: float, hi: float, pin: str) -> None:
            if not net or Board.is_unconnected(net):
                out.append(Result("", f"{who}: {what}", FAIL, f"{pin} not connected", f"{fmt(want, 'F')} to ground",
                                  f"{DOC}, table 2", "", STOPS))
                return
            items = u.caps(board, net, "GND")
            c = sum(v.nominal for _p, v, _o in items)
            ok = lo <= c <= hi
            out.append(Result("", f"{who}: {what}", PASS if ok else WARN,
                              (", ".join(f"{p.ref} {fmt(v.nominal, 'F')}" for p, v, _o in items) or "none") + f" on {net}",
                              f"{fmt(want, 'F')} to ground", f"{DOC}, table 2",
                              f"This check passes {fmt(lo, 'F')} .. {fmt(hi, 'F')}; the data sheet names one value.",
                              "" if ok else MARGIN))

        ex = _pin(part, "10")
        if ex and not Board.is_unconnected(ex):
            res = [(r, v) for r, v, o in u.resistors(board, ex) if Board.is_ground(o)]
            if len(res) == 1:
                r, v = res[0]
                tol = v.tol if v.tol is not None else 0.05
                ok = abs(v.nominal - 12.4e3) <= 0.005 * 12.4e3 and tol <= 0.01
                out.append(Result("", f"{who}: EXRES1 reference resistor", PASS if ok else FAIL,
                                  f"{r.ref} {fmt(v.nominal, 'ohm')} +/-{tol * 100:g} %", "12.4 kohm 1 % to AGND",
                                  f"{DOC}, table 2 and figure 2", "It biases the PHY's analog circuits.", "" if ok else STOPS))
            else:
                out.append(Result("", f"{who}: EXRES1 reference resistor", FAIL, f"{len(res)} resistors from {ex} to ground",
                                  "12.4 kohm 1 % to AGND", f"{DOC}, table 2", "", STOPS))
        else:
            out.append(Result("", f"{who}: EXRES1 reference resistor", FAIL, "pin 10 not connected", "12.4 kohm 1 % to AGND",
                              f"{DOC}, table 2", "", STOPS))
        cap_to_ground(_pin(part, "20"), 4.7e-6, "TOCAP reference capacitor", 3.3e-6, 6.8e-6, "pin 20")
        cap_to_ground(_pin(part, "22"), 10e-9, "1V2O regulator capacitor", 4.7e-9, 22e-9, "pin 22")
        vbg = _pin(part, "18")
        ok = vbg is None or Board.is_unconnected(vbg) or all(p.ref == part.ref for p, _pin in board.on_net(vbg))
        out.append(Result("", f"{who}: VBG floating", PASS if ok else FAIL, vbg or "not in the netlist",
                          "left floating", f"{DOC}, table 2", "", "" if ok else STOPS))
        rsvd = _pin(part, "23")
        if rsvd is not None:
            ok = Board.is_ground(rsvd)
            out.append(Result("", f"{who}: RSVD pin 23", PASS if ok else FAIL, rsvd, "tied to GND", f"{DOC}, table 2",
                              "", "" if ok else STOPS))
        bits = []
        for number in ("43", "44", "45"):  # PMODE2, PMODE1, PMODE0
            net = _pin(part, number)
            if net is None or Board.is_unconnected(net):
                bits.append(1)  # internal pull-up
            elif Board.is_ground(net):
                bits.append(0)
            else:
                lv = an.level(net)
                bits.append(1 if lv is None or lv.vmin >= 2.0 else (0 if lv.vmax <= 0.8 else None))
        if None in bits:
            out.append(Result("", f"{who}: PHY mode (PMODE[2:0])", INFO, "set by a driven net", "", f"{DOC}, table 2"))
        else:
            mode = bits[0] << 2 | bits[1] << 1 | bits[2]
            ok = mode not in (0b101, 0b110)
            out.append(Result("", f"{who}: PHY mode (PMODE[2:0])", PASS if ok else FAIL,
                              f"{mode:03b}: {MODES[mode]}", "one of the defined modes", f"{DOC}, table 2", "",
                              "" if ok else STOPS))
        rst = _pin(part, "37")
        if rst and not Board.is_unconnected(rst):
            c = u.cap_total(board, rst)
            pulls = [(o, v) for _r, v, o in u.resistors(board, rst) if an.rail(o) is not None]
            if c.nom > 0 and len(pulls) == 1:
                rail = an.rail(pulls[0][0])
                t = pulls[0][1].nominal * c.nom * 0.6  # to about the 1.64 V rising threshold from 3.3 V (0.6 RC)
                out.append(Result("", f"{who}: RSTn power-on delay", INFO,
                                  f"about {fmt(t, 's')} ({fmt(pulls[0][1].nominal, 'ohm')} to {pulls[0][0]}, {fmt(c.nom, 'F')})",
                                  ">= 500 us low (TRC)", f"{DOC}, 5.5.1",
                                  f"The RC time to the Schmitt threshold from {rail.vnom:.2f} V; the internal pull-up and the "
                                  "supply's rise are not counted."))
        return out


__all__ = ["W5500"]
