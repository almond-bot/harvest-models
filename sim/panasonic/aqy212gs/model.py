"""Panasonic PhotoMOS AQY212GS: 60 V, 1.0 A normally-open solid-state relay (LED in, MOSFET switch out).

A harvest-models part model for circuit-synth's board simulator: pin data, checks of the LED drive and
the voltage across the output, and a behavioural SPICE model (LED diode fitted to the two typical VF
points, output switch with the operate / release currents and turn-on / turn-off delays).
"""

from __future__ import annotations

import math
from typing import Any

from circuit_synth.boardsim.netlist import Board, Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.spice import blocks

from . import pins as data

DOC = data.DOC

# LED: VF 1.14 V at 5 mA and 1.32 V at 50 mA (typ) -> I = IS exp(V / NVT)
_NVT = (1.32 - 1.14) / math.log(10.0)
_IS = 5e-3 / math.exp(1.14 / _NVT)


@register
class AQY212GS(PartModel):
    name = "AQY212GS"
    mpn = ("AQY212GS*",)
    doc = DOC
    summary = "PhotoMOS solid-state relay, 1 Form A, 60 V, 1.0 A, SOP4"
    pins = data.PINS
    kind = "relay"
    params = {
        "if_on": Param.of(1.1e-3, 1.1e-3, 3e-3, "IFon 1.1 typ / 3 max mA (no minimum given)", tracks="if_off"),
        "if_off": Param.of(0.3e-3, 1.0e-3, 1.0e-3, "IFoff 0.3 min / 1.0 typ mA (no maximum given)"),
        "ron": Param.of(0.34, 0.34, 0.7, "Ron 0.34 typ / 0.7 max ohm (no minimum given)"),
        "t_on": Param.of(1.3e-3, 1.3e-3, 5e-3, "Ton 1.3 typ / 5.0 max ms at IF 5 mA (no minimum given)"),
        "t_off": Param.of(0.1e-3, 0.1e-3, 0.5e-3, "Toff 0.1 typ / 0.5 max ms at IF 5 mA (no minimum given)"),
        "i_leak": Param.of(0.0, 0.0, 1e-6, "off-state leakage 1 uA max at 60 V"),
    }
    fidelity = Fidelity(
        "behavioural",
        captures=(
            "LED: a diode through the two typical VF points (1.14 V at 5 mA, 1.32 V at 50 mA)",
            "output: on above IFon (1.1 / 3 mA), off below IFoff (0.3 / 1.0 mA), Ron 0.34 / 0.7 ohm, 1 uA leakage, "
            "with Ton (1.3 / 5 ms) and Toff (0.1 / 0.5 ms) as delays",
            "checks: LED current from a resistor and a known rail against 5 .. 30 mA (50 mA abs), voltage across the "
            "output against 60 V abs / 48 V recommended",
        ),
        omits=(
            "the shape of the turn-on (the catalog gives 10 % / 90 % times only) and its dependence on IF and temperature",
            "the LED's VF spread (no minimum given), I/O capacitance, output capacitance, thermal limits",
        ),
        figures=("absolute maximum ratings", "electrical characteristics", "recommended operating conditions"),
    )

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        board: Board = an.board
        out: list[Result] = []
        a, k = u.pin_net(part, "1"), u.pin_net(part, "2")
        if a and k:
            drive = None
            if Board.is_ground(k):
                res = [(r, v, o) for r, v, o in u.resistors(board, a) if not Board.is_ground(o)]
                if len(res) == 1 and an.rail(res[0][2]) is not None:
                    drive = res[0]
            if drive is None:
                out.append(Result("", f"{who}: LED current", INFO, "not computed",
                                  "5 .. 30 mA recommended, 50 mA absolute", DOC,
                                  "The LED is not driven by one resistor from a known rail to a grounded cathode "
                                  "(a transistor, a charge pump or a logic output): check IF by simulation or by hand."))
            else:
                r, v, src = drive
                rail = an.rail(src)
                i_lo = max(0.0, (rail.vmin - 1.5) / v.hi)
                i_hi = max(0.0, (rail.vmax - 1.0) / v.lo)
                ok = i_lo >= 5e-3 and i_hi <= 30e-3
                hard = i_hi <= 50e-3 and i_lo >= 3e-3
                out.append(Result("", f"{who}: LED current", PASS if ok else (WARN if hard else FAIL),
                                  f"{i_lo * 1e3:.1f} .. {i_hi * 1e3:.1f} mA through {r.ref} from {src}",
                                  "5 .. 30 mA recommended (3 mA max IFon, 50 mA absolute)", DOC,
                                  "VF taken as 1.0 .. 1.5 V (1.5 V is the 50 mA maximum; no minimum is given).",
                                  "" if ok else (MARGIN if hard else STOPS)))
        o1, o2 = u.pin_net(part, "3"), u.pin_net(part, "4")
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
        a, k, o1, o2 = (deck.n(part, n) for n in ("1", "2", "3", "4"))
        deck.model(f"{x}_led", f"d(is={_IS:.6g} n={_NVT / 0.025852:.6g} rs=0.5 bv=5 ibv=10u)")
        deck.add(f"V{x}_if {a} {x}_ledA 0", f"D{x}_led {x}_ledA {k} {x}_led")
        # LED current in mA as a voltage, compared against the operate and release currents
        deck.add(f"B{x}_ifv {x}_ifv 0 V = i(v{x}_if)*1000")
        blocks.comparator(deck, f"{x}_op", f"{x}_ifv", "0", f"{x}_lit", p("if_on") * 1e3, p("if_off") * 1e3, 1e-6)
        blocks.delay(deck, f"{x}_dly", f"{x}_lit", f"{x}_on", p("t_on"), p("t_off"))
        roff = 60.0 / max(p("i_leak"), 1e-9)
        deck.model(f"{x}_sw", f"sw(vt=0.5 vh=0.1 ron={p('ron'):.6g} roff={roff:.6g})")
        deck.add(f"S{x}_out {o1} {o2} {x}_on 0 {x}_sw")


__all__ = ["AQY212GS"]
