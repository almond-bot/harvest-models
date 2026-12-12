"""Texas Instruments LMR50410-Q1: 4 V to 36 V, 1 A synchronous buck converter, 2.1 MHz, SOT-23-6.

A harvest-models part model for circuit-synth's board simulator. It rides on circuit-synth's
``BuckModel``: the power stage is read from the netlist, and the averaged SPICE model, rails, current limit,
ripple and soft start come from the data sheet parameters below. The fixed-output versions (Y3F 3.3 V,
Y5F 5.0 V) take their output from the data sheet; the adjustable ones from the divider on FB. This file adds
the LMR50410's own checks: input range, EN not above VIN, the bootstrap capacitor and the inductance and
output capacitance against table 9-1.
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
FIXED = {"Y3F": (3.25, 3.3, 3.35), "Y5F": (4.925, 5.0, 5.075)}  # 7.5, at VIN = 12 V
TABLE_9_1 = {3.3: (3.3e-6, 10e-6), 5.0: (4.7e-6, 10e-6), 12.0: (10e-6, 22e-6)}  # VOUT: (L, COUT) at 2.1 MHz


def _variant(part: Part) -> str:
    """"Y3F", "Y5F", "YF" or "Y" from the part number (or the value)."""
    tail = (part.mpn or part.value or "").upper().split("LMR50410")[-1]
    for v in ("Y3F", "Y5F", "YF"):
        if tail.startswith(v):
            return v
    return "Y"


@register
class LMR50410(BuckModel):
    name = "LMR50410-Q1"
    mpn = ("LMR50410*",)
    doc = DOC
    summary = "4 V to 36 V, 1 A synchronous step-down converter, 2.1 MHz, adjustable or fixed 3.3 V / 5 V (Y3F / Y5F)"
    pins = data.PINS
    boot = ("CB", 5.5)  # CB to SW absolute maximum 5.5 V (7.1)
    limit_kind = "valley"  # low-side valley limit sets the output current limit (8.3.6)
    fpwm = True  # forced_pwm() reads the variant
    efficiency = 0.85  # ESTIMATE: no curve at these operating points is transcribed; the TPS560430's figure is used
    iout_rated = 1.0  # 7.3
    rds = (0.45, 0.24)  # 7.5 RDS-ON typ at 25 degC (no limits given)
    t_start = 100e-6  # not given in the data sheet; the circuit-synth default delay is kept
    hiccup = (256 / 2.1e6, 135e-3)  # 8.3.6: 256 cycles in valley limit with FB < 40 %, off 135 ms typ
    hiccup_fb = 0.4
    negative_limit = 0.6  # 7.5 IL-NEG -0.6 A typ (FPWM versions)
    ripple_ratio = (0.2, 0.6)  # 9.2.2.4 KIND 0.2 .. 0.6
    params = {
        "vref": Param.of(0.99, 1.0, 1.01, "VFB, 7.5"),
        "en_r": Param.of(1.1, 1.23, 1.36, "VEN-VOUT-H rising, 7.5"),
        "en_f": Param.of(0.95, 1.1, 1.22, "VEN-VOUT-L falling, 7.5", tracks="en_r"),
        "uvlo_r": Param.of(3.55, 3.75, 4.0, "VIN UVLO rising, 7.5"),
        "uvlo_f": Param.of(3.25, 3.45, 3.65, "VIN UVLO falling, 7.5", tracks="uvlo_r"),
        "fsw": Param.of(1.8e6, 2.1e6, 2.4e6, "FOSC, 2.1-MHz variant, 7.7"),
        "tss": Param.of(1.8e-3, 1.8e-3, 1.8e-3, "internal soft start tSS 1.8 ms, typ only (7.6)"),
        "ilim": Param.of(0.9, 1.1, 1.3, "low-side valley current limit ILS-LIMIT, 7.5"),
        "ipeak": Param.of(1.25, 1.6, 1.9, "high-side peak current limit ISC, 7.5"),
        "ton_min": Param.of(60e-9, 60e-9, 60e-9, "minimum on-time tON-MIN, typ only (7.6)"),
        "toff_min": Param.of(110e-9, 110e-9, 110e-9, "minimum off-time tOFF-MIN, typ only (7.6)"),
        "iq": Param.of(80e-6, 80e-6, 120e-6, "non-switching IQ, PFM versions only, 7.5 (no minimum given; FPWM not stated)"),
        "isd": Param.of(3e-6, 3e-6, 10e-6, "shutdown supply current ISD, 7.5 (no minimum given)"),
    }
    fidelity = Fidelity(
        "averaged",
        captures=(
            "averaged power stage on the netlist's inductor and output capacitors; fixed 3.3 V / 5 V versions from 7.5, "
            "adjustable ones from the FB divider and VFB 0.99 / 1.0 / 1.01 V",
            "precision EN thresholds, input UVLO, 1.8 ms internal soft start",
            "valley current limit (0.9 / 1.1 / 1.3 A) and hiccup (256 cycles, 135 ms off)",
            "checks: input range, EN not above VIN, bootstrap capacitor, inductance and output capacitance against "
            "table 9-1, ripple against KIND",
        ),
        omits=(
            "internal compensation: circuit-synth's generic outer loop stands in for it",
            "PFM pulse skipping (PFM versions), frequency fold-back near dropout, switching ripple in the averaged variant",
            "the high-side peak limit (1.25 .. 1.9 A) is listed but the averaged model limits on the valley only",
            "the fixed versions' accuracy away from VIN = 12 V (the data sheet states it there only); efficiency is an ESTIMATE",
        ),
        figures=("7.1 / 7.3 / 7.5 / 7.6 / 7.7", "8.3.3 enable", "8.3.6 current limit and hiccup", "9.2.2 table 9-1"),
    )

    # ------------------------------------------------------------ variants

    def vout(self, part: Part, board: Board, st: Any) -> tuple[Span, str] | None:
        v = FIXED.get(_variant(part))
        if v is not None:
            return Span(*v), f"fixed-output version ({_variant(part)}, 7.5)"
        return super().vout(part, board, st)

    def spice_fb(self, part: Part, deck: Any, st: Any, vref: float) -> str:
        v = FIXED.get(_variant(part))
        if v is not None:
            return f"v({deck.node(st.out)})*{vref / v[1]:.6g}"
        return super().spice_fb(part, deck, st, vref)

    def forced_pwm(self, part: Part, board: Board) -> bool:
        return _variant(part) != "Y"

    def fsw_note(self, part: Part, board: Board) -> str:
        v = _variant(part)
        out = {"Y3F": "fixed 3.3 V", "Y5F": "fixed 5.0 V"}.get(v, "adjustable")
        return f'"{v}" version: 2.1 MHz, {"PFM at light load" if v == "Y" else "forced PWM"}, {out} (section 5, device comparison)'

    # ------------------------------------------------------------ checks

    def own_checks(self, part: Part, an: Any, f: dict[str, Any]) -> list[Result]:
        out: list[Result] = []
        who = f"{part.ref} {part.value} ({part.address})"
        vin = f.get("vin")
        if vin is not None:
            ok = 4.0 <= vin.lo and vin.hi <= 36.0
            out.append(Result("", f"{who}: input voltage range", PASS if ok else FAIL,
                              f"{vin.lo:.2f} V to {vin.hi:.2f} V", "4 V to 36 V (absolute maximum 38 V)",
                              f"{DOC}, 7.1 and 7.3", "", "" if ok else STOPS))
            v = f.get("vout")
            if v is not None and v.hi > 0.9 * vin.lo:
                out.append(Result("", f"{who}: output against 90 % of the input", WARN,
                                  f"{v.hi:.2f} V out at {vin.lo:.2f} V in", "VOUT <= 90 % of VIN", f"{DOC}, 7.3 note 4",
                                  "Below this the converter is in dropout and the output follows the input.", MARGIN))
        en, vin_net = u.pin_net(part, "EN"), u.pin_net(part, "VIN")
        if en is None:
            out.append(Result("", f"{who}: EN", FAIL, "not connected", "do not float", f"{DOC}, table 6-1", "", STOPS))
        elif en == vin_net:
            out.append(Result("", f"{who}: EN", PASS, f"tied to VIN ({vin_net})", "tied to VIN, driven, or a divider",
                              f"{DOC}, table 6-1"))
        else:
            lv, vin_lv = an.level(en), an.level(vin_net) if vin_net else None
            if lv is not None and vin_lv is not None:
                follows = lv.rails == vin_lv.rails and lv.vmax <= vin_lv.vmax + 1e-6
                out.append(Result("", f"{who}: EN not above VIN", PASS if follows else WARN,
                                  f"EN on {en} {'follows' if follows else 'can be above'} {vin_net}",
                                  "EN <= VIN + 0.3 V at all times", f"{DOC}, 7.1 and 7.3 note 2",
                                  "" if follows else "Check the sequencing by hand.", "" if follows else MARGIN))
            elif lv is None and not u.resistors(an.board, en):
                out.append(Result("", f"{who}: EN", WARN, f"nothing found driving {en}", "do not float",
                                  f"{DOC}, table 6-1", "", MARGIN))
        cb, sw = u.pin_net(part, "CB"), u.pin_net(part, "SW")
        if cb and sw:
            boot = u.caps(an.board, cb, sw)
            if not boot:
                out.append(Result("", f"{who}: bootstrap capacitor", FAIL, f"no capacitor from {cb} to {sw}",
                                  "100 nF, 16 V or more, X5R/X7R", f"{DOC}, 8.3.5", "", STOPS))
            else:
                c = sum(v.nominal for _p, v, _o in boot)
                ok = 47e-9 <= c <= 220e-9
                out.append(Result("", f"{who}: bootstrap capacitor", PASS if ok else WARN, f"{fmt(c, 'F')} from {cb} to {sw}",
                                  "100 nF recommended", f"{DOC}, 8.3.5",
                                  "The data sheet gives 0.1 uF; this check passes 47 .. 220 nF, a range it does not state.",
                                  "" if ok else MARGIN))
        v = f.get("vout")
        if v is not None and "l" in f:
            nearest = min(TABLE_9_1, key=lambda x: abs(x - v.nom))
            if abs(nearest - v.nom) <= 0.1 * nearest:
                l_tab, c_tab = TABLE_9_1[nearest]
                ind = f["l"]
                ok = 0.7 * l_tab <= ind.nom <= 1.5 * l_tab
                out.append(Result("", f"{who}: inductance against table 9-1", PASS if ok else WARN, fmt(ind.nom, "H"),
                                  f"{fmt(l_tab, 'H')} for {nearest:g} V at 2.1 MHz (0.7x to 1.5x accepted here)",
                                  f"{DOC}, 9.2.2 table 9-1", "", "" if ok else MARGIN))
                if "c_out_eff" in f:
                    eff = f["c_out_eff"]
                    ok = eff.nom >= 0.5 * c_tab
                    out.append(Result("", f"{who}: output capacitance against table 9-1", PASS if ok else WARN,
                                      fmt(eff.nom, "F") + " effective",
                                      f"{fmt(c_tab, 'F')} ceramic for {nearest:g} V (table 9-1): at least half of it left at DC bias",
                                      f"{DOC}, 9.2.2 table 9-1", f["bank"].describe() if "bank" in f else "",
                                      "" if ok else MARGIN))
        if vin_net:
            c = u.cap_total(an.board, vin_net)
            ok = c.nom >= 2.2e-6
            out.append(Result("", f"{who}: input capacitance", PASS if ok else WARN, f"{fmt(c.nom, 'F')} on {vin_net}",
                              ">= 2.2 uF ceramic plus a high-frequency capacitor at the pins", f"{DOC}, 9.2.2.6",
                              "Nominal capacitance of every capacitor on the input net; DC-bias loss not counted.",
                              "" if ok else MARGIN))
        return out


__all__ = ["LMR50410"]
