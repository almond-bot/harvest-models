"""Texas Instruments LMR51430: 4.5 V to 36 V, 3 A synchronous buck converter in SOT-23-6.

A harvest-models part model for circuit-synth's board simulator. It rides on circuit-synth's
``BuckModel``: the power stage (inductor, output capacitors, feedback divider) is read from the
netlist, and the averaged SPICE model, rails, current limit, ripple and soft-start come from the
data sheet parameters below. This file adds the LMR51430's own checks: input range, the start
voltage set by resistors on EN, the feedback divider size and the bootstrap capacitor.
"""

from __future__ import annotations

from typing import Any

from circuit_synth.boardsim.netlist import Board, Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts._util import Span
from circuit_synth.boardsim.parts.base import Fidelity, Param, register
from circuit_synth.boardsim.parts.buck import BuckModel
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.values import fmt

from . import pins as data

DOC = data.DOC


def _suffix(part: Part) -> str:
    """The letters after LMR51430: "X", "XF", "Y" or "YF"."""
    tail = (part.mpn or part.value or "").upper().split("LMR51430")[-1]
    return tail[:2] if tail[1:2] == "F" else tail[:1]


@register
class LMR51430(BuckModel):
    name = "LMR51430"
    mpn = ("LMR51430*",)
    doc = DOC
    summary = "4.5 V to 36 V, 3 A synchronous step-down converter, 500 kHz (X) or 1.1 MHz (Y), adjustable"
    pins = data.PINS
    divider_ok = ("EN",)
    boot = ("CB", 5.5)  # CB to SW absolute maximum 5.5 V (7.1)
    limit_kind = "valley"  # low-side valley limit sets the output current limit (8.3.6, equation 8)
    fpwm = False  # X and Y are PFM at light load; forced_pwm() reads the F suffix
    efficiency = 0.88  # 5 V out, 24 V in, 1 .. 3 A, read from figure 7-1 (typical curve, not a limit)
    iout_rated = 3.0  # 7.3 recommended IOUT 0 .. 3 A
    rds = (0.12, 0.07)  # 7.5 RDS(on) high / low side, typ at 25 degC (no limits given)
    t_start = 100e-6  # not given in the data sheet; the circuit-synth default delay is kept
    hiccup = (256 / 500e3, 135e-3)  # 8.3.6: 256 cycles in valley limit with FB < 40 %, off 135 ms typ
    hiccup_fb = 0.4
    negative_limit = 1.6  # 7.5 ILS_NEG -1.6 A typ (FPWM versions only)
    ripple_ratio = (0.2, 0.6)  # 9.2.2.4 KIND 0.2 .. 0.6
    params = {
        "vref": Param.of(0.591, 0.6, 0.609, "VFB, 7.5"),
        "en_r": Param.of(1.1, 1.227, 1.36, "VEN(R) rising, 7.5"),
        "en_f": Param.of(0.95, 1.08, 1.22, "VEN(F) falling, 7.5", tracks="en_r"),
        "uvlo_r": Param.of(
            3.28, 3.89, 4.5,
            "VIN UVLO rising 3.89 typ, 4.5 V max, 7.5 (no minimum given: as far below typ as the maximum is above)",
        ),
        "uvlo_f": Param.of(
            3.35, 3.58, 3.81,
            "VIN UVLO falling 3.35 min, 3.58 V typ, 7.5 (no maximum given: as far above typ as the minimum is below)",
            tracks="uvlo_r",
        ),
        "fsw": Param.of(450e3, 500e3, 560e3, "fSW, X versions, 7.5"),
        "fsw_y": Param.of(0.95e6, 1.1e6, 1.25e6, "fSW, Y versions, 7.5"),
        "tss": Param.of(3.2e-3, 4.0e-3, 5.4e-3, "internal soft start tSS, 7.5"),
        "ilim": Param.of(2.75, 3.5, 4.2, "low-side valley current limit ILS_LIMIT, 7.5"),
        "ipeak": Param.of(3.67, 4.76, 6.68, "high-side peak current limit IHS_LIMIT, 7.5"),
        "ton_min": Param.of(70e-9, 70e-9, 70e-9, "minimum on-time tON_MIN, typ only (7.5)"),
        "toff_min": Param.of(150e-9, 150e-9, 150e-9, "minimum off-time tOFF_MIN, typ only (7.5)"),
        "iq": Param.of(40e-6, 40e-6, 65e-6, "non-switching supply current IQ, PFM versions, 7.5 (no minimum given)"),
        "isd": Param.of(3e-6, 3e-6, 15e-6, "shutdown supply current ISD, 7.5 (no minimum given)"),
    }
    fidelity = Fidelity(
        "averaged",
        captures=(
            "averaged power stage on the netlist's inductor, output capacitors and feedback divider",
            "precision EN thresholds with the resistors on EN, input UVLO, 4 ms internal soft start",
            "valley current limit (2.75 / 3.5 / 4.2 A) and hiccup (256 cycles, 135 ms off)",
            "checks: input range, EN start voltage, feedback divider size, bootstrap capacitor, ripple against KIND",
        ),
        omits=(
            "internal compensation: circuit-synth's generic outer loop stands in for it",
            "PFM pulse skipping at light load, frequency fold-back near dropout, switching ripple in the averaged variant",
            "the high-side peak limit (3.67 .. 6.68 A) is listed but the averaged model limits on the valley only",
            "the 33 ms hiccup blanking after power-up",
        ),
        figures=("7.1 / 7.3 / 7.5 / 7.6", "8.3.3 enable", "8.3.6 current limit and hiccup", "9.2.2 component selection, table 9-1"),
    )

    # ------------------------------------------------------------ variants

    def fsw(self, part: Part, board: Board) -> Span:
        p = self.params["fsw_y" if _suffix(part).startswith("Y") else "fsw"]
        return Span(p.lo, p.typ, p.hi)

    def forced_pwm(self, part: Part, board: Board) -> bool:
        return _suffix(part).endswith("F")

    def fsw_note(self, part: Part, board: Board) -> str:
        s = _suffix(part) or "?"
        mode = "forced PWM" if s.endswith("F") else "PFM at light load"
        return f'"{s}" version: {"1.1 MHz" if s.startswith("Y") else "500 kHz"}, {mode} (section 5, device comparison)'

    # ------------------------------------------------------------ enable

    def en_start(self, part: Part, an: Any) -> tuple[Span, str, str] | None:
        """Input voltage at which EN crosses its rising threshold, for one resistor up and one to ground."""
        en = u.pin_net(part, "EN")
        if en is None:
            return None
        div = u.divider(an.board, en)
        if div is None:
            return None
        r, p = div.ratio(), self.params["en_r"]
        return Span(p.lo * r.lo, p.typ * r.nom, p.hi * r.hi), div.top_net, div.describe()

    def facts(self, part: Part, an: Any) -> dict[str, Any]:
        f = super().facts(part, an)
        if f:
            got = self.en_start(part, an)
            if got:
                f["en_start"] = got[0]
                r = u.divider(an.board, u.pin_net(part, "EN")).ratio()
                p = self.params["en_f"]
                f["en_stop"] = Span(p.lo * r.lo, p.typ * r.nom, p.hi * r.hi)
        return f

    # ------------------------------------------------------------ checks

    def own_checks(self, part: Part, an: Any, f: dict[str, Any]) -> list[Result]:
        out: list[Result] = []
        who = f"{part.ref} {part.value} ({part.address})"
        vin = f.get("vin")
        if vin is not None:
            ok = 4.5 <= vin.lo and vin.hi <= 36.0
            out.append(Result("", f"{who}: input voltage range", PASS if ok else FAIL,
                              f"{vin.lo:.2f} V to {vin.hi:.2f} V", "4.5 V to 36 V (absolute maximum 38 V)",
                              f"{DOC}, 7.1 and 7.3", "", "" if ok else STOPS))
        en = u.pin_net(part, "EN")
        got = self.en_start(part, an)
        if got is not None:
            start, top, describe = got
            stop = f.get("en_stop")
            out.append(Result("", f"{who}: start / stop voltage on {top} set by the EN divider", INFO,
                              f"starts above {start.text('V')}, stops below {stop.text('V') if stop else '?'}", "",
                              f"{DOC}, 7.5 (VEN(R) 1.1 / 1.227 / 1.36 V, VEN(F) 0.95 / 1.08 / 1.22 V), 8.3.3",
                              f"{describe}; thresholds and resistor tolerances stacked worst case, EN's 200 nA "
                              "maximum source current left out."))
            rail = an.rail(top)
            if rail is not None:
                ok = start.hi < rail.vmin
                out.append(Result("", f"{who}: start voltage below the lowest input", PASS if ok else FAIL,
                                  f"starts above {start.text('V')}", f"< {rail.vmin:.4g} V (lowest {top})",
                                  f"{DOC}, 7.5", describe, "" if ok else STOPS, "" if ok else "a lower divider ratio"))
        elif en is not None:
            vin_net = u.pin_net(part, "VIN")
            if en != vin_net and not u.resistors(an.board, en):
                lv = an.level(en)
                if lv is None:
                    out.append(Result("", f"{who}: EN", WARN, f"nothing found driving {en}",
                                      "driven, tied to VIN or set by a divider: a floating EN disables the part",
                                      f"{DOC}, table 6-1", "", MARGIN))
        else:
            out.append(Result("", f"{who}: EN", FAIL, "not connected",
                              "do not float (no internal pull)", f"{DOC}, table 6-1", "", STOPS))
        fb = u.pin_net(part, "FB")
        st = f.get("stage")
        div = self.feedback(part, an.board, st) if (fb and st is not None) else None
        if div is not None:
            rt = div.top_val.nominal
            ok = 10e3 <= rt <= 100e3
            hard = rt <= 1e6
            out.append(Result("", f"{who}: upper feedback resistor", PASS if ok else (WARN if hard else FAIL),
                              f"{div.top.ref} {fmt(rt, 'ohm')}", "10 kohm to 100 kohm recommended, at most 1 Mohm",
                              f"{DOC}, 8.3.2", "Larger values make FB more sensitive to noise and to its leakage current.",
                              "" if ok else (MARGIN if hard else STOPS)))
        cb, sw = u.pin_net(part, "CB"), u.pin_net(part, "SW")
        if cb and sw:
            boot = u.caps(an.board, cb, sw)
            if not boot:
                out.append(Result("", f"{who}: bootstrap capacitor", FAIL, f"no capacitor from {cb} to {sw}",
                                  "100 nF, 16 V or more, X5R/X7R from CB to SW", f"{DOC}, 8.3.5 and 9.2.2.7", "", STOPS))
            else:
                c = sum(v.nominal for _p, v, _o in boot)
                ok = 47e-9 <= c <= 220e-9
                out.append(Result("", f"{who}: bootstrap capacitor", PASS if ok else WARN,
                                  f"{fmt(c, 'F')} from {cb} to {sw}", "100 nF recommended",
                                  f"{DOC}, 9.2.2.7",
                                  "The data sheet gives 0.1 uF; this check passes 47 .. 220 nF, a range it does not state.",
                                  "" if ok else MARGIN))
        vin_net = u.pin_net(part, "VIN")
        if vin_net:
            c = u.cap_total(an.board, vin_net)
            ok = c.nom >= 4.7e-6
            out.append(Result("", f"{who}: input capacitance", PASS if ok else WARN, f"{fmt(c.nom, 'F')} on {vin_net}",
                              ">= 4.7 uF ceramic plus 0.1 uF at the pins", f"{DOC}, 9.2.2.6",
                              "Nominal capacitance of every capacitor on the input net; DC-bias loss not counted.",
                              "" if ok else MARGIN))
        return out


__all__ = ["LMR51430"]
