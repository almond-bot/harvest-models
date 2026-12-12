"""Toshiba TLP172AM: 60 V, 0.5 A normally-open photorelay (photo-MOSFET), 4-pin SO6.

A harvest-models part model for circuit-synth's board simulator: pin data, checks of the LED drive (a
resistor from a known rail, with the cathode on ground or on a grounded-source FET switch) and of the
voltage across the output, and a behavioural SPICE model (LED diode through the data sheet's VF at 10 mA,
output switch with the trigger / return currents and the turn-on / turn-off times as delays).
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Any

from circuit_synth.boardsim.netlist import Board, Part, Pin
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, PinSpec, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.spice import blocks

from . import pins as data

DOC = data.DOC

# LED: VF 1.27 V typ at 10 mA; ideality 2 (an infrared GaAs LED) -> I = IS exp(V / (2 VT))
_N = 2.0
_IS = 10e-3 / math.exp(1.27 / (_N * 0.025852))


def _low_side_switch(board: Board, net: str) -> Part | None:
    """A transistor whose drain (or collector) is on ``net`` and whose source (or emitter) is on ground."""
    for part in board.populated():
        if part.prefix != "Q":
            continue
        names = {p.clean_name: p.net for p in part.pins.values()}
        d, s = names.get("D") or names.get("C"), names.get("S") or names.get("E")
        if d == net and s is not None and Board.is_ground(s):
            return part
    return None


@register
class TLP172AM(PartModel):
    name = "TLP172AM"
    mpn = ("TLP172AM*",)
    doc = DOC
    summary = "photorelay, 1 Form A, 60 V, 0.5 A, 2 ohm max, 4-pin SO6"
    pins = data.PINS
    kind = "relay"
    params = {
        "if_on": Param.of(1e-3, 1e-3, 3e-3, "IFT 1 typ / 3 max mA (no minimum given)", tracks="if_off"),
        "if_off": Param.of(0.1e-3, 0.5e-3, 0.5e-3, "IFC 0.1 min / 0.5 typ mA (no maximum given)"),
        "vf": Param.of(1.1, 1.27, 1.4, "VF 1.1 / 1.27 / 1.4 V at IF 10 mA"),
        "ron": Param.of(1.0, 1.0, 2.0, "RON 1 typ / 2 max ohm (no minimum given)"),
        "t_on": Param.of(0.6e-3, 0.6e-3, 2e-3, "tON 0.6 typ / 2 max ms at IF 5 mA (no minimum given)"),
        "t_off": Param.of(0.1e-3, 0.1e-3, 0.5e-3, "tOFF 0.1 typ / 0.5 max ms at IF 5 mA (no minimum given)"),
        "i_leak": Param.of(1e-10, 1e-10, 1e-6, "IOFF 0.1 nA typ / 1 uA max at 60 V"),
    }
    fidelity = Fidelity(
        "behavioural",
        captures=(
            "LED: a diode through VF 1.1 / 1.27 / 1.4 V at 10 mA (corner parameter), ideality 2",
            "output: on above IFT (1 / 3 mA), off below IFC (0.1 / 0.5 mA), RON 1 / 2 ohm, leakage up to 1 uA, "
            "with tON (0.6 / 2 ms) and tOFF (0.1 / 0.5 ms) as delays",
            "checks: LED current through a resistor from a known rail (cathode on ground or on a grounded-source "
            "transistor taken as closed) against 5 .. 25 mA recommended and 30 mA absolute; voltage across the output "
            "against 48 V recommended / 60 V absolute",
        ),
        omits=(
            "the LED's VF over current and temperature (only the 10 mA point is tabulated); the shape of the turn-on",
            "derating of IF and ION with temperature, output capacitance (20 pF), isolation",
        ),
        figures=("6. absolute maximum ratings", "7. recommended operating conditions", "10. / 11. / 13. characteristics"),
    )

    def pin_spec(self, pin: Pin, part: Part | None = None) -> PinSpec | None:
        """The LED, for the netlist checks, as its chord resistance at 10 mA (1.27 V / 10 mA = 127 ohm) from cathode to anode.

        A low-side switch on the cathode then has the LED and its resistor as its pull-up (the open-drain and
        sink-current checks), as on the board, instead of an analogue pin that nothing pulls.
        """
        spec = super().pin_spec(pin, part)
        if spec is None or part is None or pin.clean_name != "3" or Board.is_ground(pin.net):
            return spec
        return replace(spec, pull="up:127", supply="1")

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        board: Board = an.board
        out: list[Result] = []
        a, k = u.pin_net(part, "1"), u.pin_net(part, "3")
        if a and k:
            drive, switch = None, None
            if not Board.is_ground(k):
                switch = _low_side_switch(board, k)
            if Board.is_ground(k) or switch is not None:
                res = [(r, v, o) for r, v, o in u.resistors(board, a) if not Board.is_ground(o)]
                if len(res) == 1 and an.rail(res[0][2]) is not None:
                    drive = res[0]
            if drive is None:
                out.append(Result("", f"{who}: LED current", INFO, "not computed",
                                  "5 .. 25 mA recommended, 30 mA absolute", DOC,
                                  "The LED is not driven by one resistor from a known rail to a grounded cathode or a "
                                  "low-side transistor: check IF by simulation or by hand."))
            else:
                r, v, src = drive
                rail = an.rail(src)
                vf = self.params["vf"]
                i_lo = max(0.0, (rail.vmin - vf.hi) / v.hi)
                i_hi = max(0.0, (rail.vmax - vf.lo) / v.lo)
                ok = i_lo >= 5e-3 and i_hi <= 25e-3
                hard = i_lo >= self.params["if_on"].hi and i_hi <= 30e-3
                via = f" and {switch.ref} (taken as closed, its drop not counted)" if switch is not None else ""
                out.append(Result("", f"{who}: LED current", PASS if ok else (WARN if hard else FAIL),
                                  f"{i_lo * 1e3:.2f} .. {i_hi * 1e3:.2f} mA through {r.ref}{via} from {src}",
                                  "5 .. 25 mA recommended (3 mA max IFT, 30 mA absolute)", DOC,
                                  "VF 1.1 .. 1.4 V (the table's range at 10 mA) and the resistor's tolerance.",
                                  "" if ok else (MARGIN if hard else STOPS)))
        o1, o2 = u.pin_net(part, "4"), u.pin_net(part, "6")
        if o1 and o2:
            highs = []
            for net in (o1, o2):
                lv = an.level(net) if not Board.is_ground(net) else None
                highs.append(0.0 if Board.is_ground(net) else (lv.vmax if lv is not None else None))
            if None in highs:
                out.append(Result("", f"{who}: voltage across the output", INFO, "an output net has no known level",
                                  "<= 60 V (48 V recommended)", DOC, f"{o1} / {o2}"))
            else:
                v = max(highs)
                ok = v <= 48
                out.append(Result("", f"{who}: voltage across the output", PASS if ok else (WARN if v <= 60 else FAIL),
                                  f"up to {v:.1f} V on {o1} / {o2}", "<= 48 V recommended, 60 V absolute", DOC,
                                  "The higher of the two nets' levels, an upper bound for the voltage across the open switch.",
                                  "" if ok else (MARGIN if v <= 60 else STOPS)))
        return out

    def spice(self, part: Part, deck: Any) -> None:
        x = part.ref.lower()
        p = lambda key: deck.p(part, key)  # noqa: E731
        a, k, o1, o2 = (deck.n(part, n) for n in ("1", "3", "4", "6"))
        is_ = _IS * math.exp((1.27 - p("vf")) / (_N * 0.025852))
        deck.model(f"{x}_led", f"d(is={is_:.6g} n={_N:g} rs=1 bv=6 ibv=10u)")
        deck.add(f"V{x}_if {a} {x}_ledA 0", f"D{x}_led {x}_ledA {k} {x}_led")
        deck.add(f"B{x}_ifv {x}_ifv 0 V = i(v{x}_if)*1000")
        blocks.comparator(deck, f"{x}_op", f"{x}_ifv", "0", f"{x}_lit", p("if_on") * 1e3, p("if_off") * 1e3, 1e-6)
        blocks.delay(deck, f"{x}_dly", f"{x}_lit", f"{x}_on", p("t_on"), p("t_off"))
        roff = 60.0 / max(p("i_leak"), 1e-10)
        deck.model(f"{x}_sw", f"sw(vt=0.5 vh=0.1 ron={p('ron'):.6g} roff={roff:.6g})")
        deck.add(f"S{x}_out {o1} {o2} {x}_on 0 {x}_sw")


__all__ = ["TLP172AM"]
