"""Texas Instruments UCC33420-Q1: 1.5 W isolated DC/DC module, 4.5 V to 5.5 V in, 5.0 V or 5.5 V out.

A harvest-models part model for circuit-synth's board simulator: pin data, the isolated rail set by
the SEL strap, and checks of the strap, the EN/FLT pull-up and the required capacitors. No SPICE.
"""

from __future__ import annotations

from typing import Any

from circuit_synth.boardsim.netlist import Board, Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, RailOut, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.values import fmt

from . import pins as data

DOC = data.DOC


@register
class UCC33420(PartModel):
    name = "UCC33420-Q1"
    mpn = ("UCC33420*",)
    doc = DOC
    summary = "1.5 W isolated DC/DC module with integrated transformer, 4.5 V to 5.5 V in, 5.0 V or 5.5 V out (SEL)"
    pins = data.PINS
    conversion = "switching"
    params = {
        "vcc_5v0": Param.of(4.8, 5.0, 5.2, "VCC accuracy -4 .. +4 % over VINP 4.5 .. 5.5 V, SEL = VCC, 6.9"),
        "vcc_5v5": Param.of(5.28, 5.5, 5.72, "VCC accuracy -4 .. +4 % over VINP 4.5 .. 5.5 V, SEL = GNDS, 6.9"),
        "iout_5v0": Param.of(0.3, 0.3, 0.3, "VCC load range 0 .. 300 mA at 5.0 V, 6.9 test condition (1.5 W, 6.3)"),
        "iout_5v5": Param.of(0.2, 0.2, 0.2, "VCC load range 0 .. 200 mA at 5.5 V, 6.9 test condition"),
        "uvlo_r": Param.of(2.8, 2.8, 2.9, "VINP UVLO rising 2.8 typ / 2.9 max V, 6.9 (no minimum)"),
        "uvlo_f": Param.of(2.6, 2.7, 2.7, "VINP UVLO falling 2.6 min / 2.7 typ V, 6.9 (no maximum)"),
        "ovlo_r": Param.of(5.77, 5.77, 5.9, "VINP OVLO rising 5.77 typ / 5.9 max V, 6.9 (no minimum)"),
        "en_r": Param.of(2.1, 2.1, 2.1, "VEN_R 2.1 V max, 6.9 (only the maximum is given)"),
        "en_f": Param.of(0.8, 0.8, 0.8, "VEN_F 0.8 V min, 6.9 (only the minimum is given)"),
        "ien": Param.of(0.0, 0.0, 10e-6, "IEN 10 uA max at 5 V, 6.9"),
        "i_in_full": Param.of(0.489, 0.508, 0.529, "IVINP_FL at 300 mA out, VINP 5.0 V, 25 degC, 6.9"),
        "i_in_nl": Param.of(7e-3, 7e-3, 15e-3, "IVINP_NL 7 typ / 15 max mA, 6.9"),
    }
    fidelity = Fidelity(
        "pin data",
        captures=(
            "pins with their ranges, EN/FLT thresholds and fault output level",
            "the isolated VCC rail from the SEL strap (5.0 V or 5.5 V, -4 .. +4 %) and its rated load for the power budget",
            "checks: SEL strap, EN/FLT pull-up of 18 kohm or more, the 15 nF + 10 uF input and 15 nF + 22 uF output capacitors, "
            "input current at full load against the source",
        ),
        omits=(
            "no SPICE model: soft start, burst-mode ripple and the 16 ms soft-start timeout are not simulated",
            "output power derating with temperature beyond the 1.5 W (25 .. 85 degC) figure",
            "isolation ratings and CMTI",
        ),
        figures=("table 5-1", "6.1 / 6.3 / 6.9", "7.3.4.5", "table 7-1", "table 8-1"),
    )

    def setting(self, part: Part) -> str | None:
        """'5v0' with SEL on VCC, '5v5' with SEL on GNDS, None when it is neither."""
        sel, vcc, gnds = u.pin_net(part, "SEL"), u.pin_net(part, "VCC"), u.pin_net(part, "GNDS")
        if sel and sel == vcc:
            return "5v0"
        if sel and (sel == gnds or (gnds is None and Board.is_ground(sel))):
            return "5v5"
        return None

    def rails(self, part: Part, an: Any) -> list[RailOut]:
        s, vcc, vinp = self.setting(part), u.pin_net(part, "VCC"), u.pin_net(part, "VINP")
        if s is None or not vcc or not vinp or an.rail(vinp) is None:
            return []
        p = self.params[f"vcc_{s}"]
        return [RailOut(vcc, p.lo, p.typ, p.hi, vinp,
                        f"isolated {p.typ:g} V from {vinp} by {part.ref} (SEL {'on VCC' if s == '5v0' else 'on GNDS'}; {DOC}, 6.9)",
                        u.pin_net(part, "EN/FLT"))]

    def facts(self, part: Part, an: Any) -> dict[str, Any]:
        s = self.setting(part)
        return {"setting": s, "iout_max": self.params[f"iout_{s}"].typ} if s else {}

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        board: Board = an.board
        out: list[Result] = []
        s = self.setting(part)
        if s is None:
            out.append(Result("", f"{who}: SEL strap", FAIL, f"SEL on {u.pin_net(part, 'SEL') or 'nothing'}",
                              "tied to VCC (5.0 V) or to GNDS (5.5 V); open is unsupported", f"{DOC}, table 7-1", "", STOPS))
        else:
            out.append(Result("", f"{who}: output setting", INFO,
                              "5.0 V (SEL on VCC), 300 mA" if s == "5v0" else "5.5 V (SEL on GNDS), 200 mA", "",
                              f"{DOC}, table 7-1 and 6.9", "Rated load from the 6.9 test conditions; 1.5 W at 25 .. 85 degC (6.3)."))
        en, vinp = u.pin_net(part, "EN/FLT"), u.pin_net(part, "VINP")
        if en is None:
            out.append(Result("", f"{who}: EN/FLT", FAIL, "not connected", "pulled or driven high to run",
                              f"{DOC}, 7.3.1", "", STOPS))
        elif en != vinp:
            ups = [(r, v, o) for r, v, o in u.resistors(board, en) if not Board.is_ground(o)]
            if ups:
                r, v, o = min(ups, key=lambda x: x[1].lo)
                ok = v.lo >= 18e3 * 0.9
                out.append(Result("", f"{who}: EN/FLT pull-up", PASS if ok else FAIL, f"{r.ref} {fmt(v.nominal, 'ohm')} to {o}",
                                  ">= 18 kohm (10 % tolerance allowed), so that the fault pull-down reads below 0.5 V",
                                  f"{DOC}, table 5-1 and 6.9 (VFLT)", "",
                                  "" if ok else STOPS, "" if ok else "18 kohm or more"))
        for pin, gnd, small, big, src in (("VINP", "GNDP", 15e-9, 10e-6, "CIN1 / CIN2"),
                                          ("VCC", "GNDS", 15e-9, 22e-6, "COUT1 / COUT2")):
            net, ref = u.pin_net(part, pin), u.pin_net(part, gnd)
            if not net:
                continue
            items = u.caps(board, net, ref or "GND")
            have_small = any(v.nominal <= 100e-9 for _p, v, _o in items)
            total = sum(v.nominal for _p, v, _o in items)
            ok = have_small and total >= big * 0.9
            out.append(Result("", f"{who}: {pin} capacitors", PASS if ok else WARN,
                              ", ".join(f"{p.ref} {fmt(v.nominal, 'F')}" for p, v, _o in items) or "none",
                              f"{fmt(small, 'F')} and {fmt(big, 'F')} ceramic to {ref or gnd} at the pins ({src})",
                              f"{DOC}, table 5-1 and table 8-1", "Nominal values; placement is not checked.",
                              "" if ok else MARGIN))
        src = an.rail(vinp) if vinp else None
        if src is not None:
            ok = 4.5 <= src.vmin and src.vmax <= 5.5
            out.append(Result("", f"{who}: VINP range", PASS if ok else FAIL, f"{src.vmin:.2f} V to {src.vmax:.2f} V on {vinp}",
                              "4.5 V to 5.5 V", f"{DOC}, 6.3", "", "" if ok else STOPS))
        return out


__all__ = ["UCC33420"]
