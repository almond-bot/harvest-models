"""Texas Instruments LM74502-Q1: reverse-polarity protection controller for back-to-back N-FETs,
with enable / UVLO and over-voltage cut-off.

A harvest-models part model for circuit-synth's board simulator: pin data, the protected rail behind
the FETs, configuration checks (UVLO and OV dividers, charge pump capacitor, FET gate rating, inrush
slew) and a behavioural SPICE model of the controller.
"""

from __future__ import annotations

from typing import Any

from circuit_synth.boardsim.netlist import Board, Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, RailOut, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.spice import blocks
from circuit_synth.boardsim.values import fmt

from . import pins as data

DOC = data.DOC
T75 = f"{DOC}, 7.5"


def _fets(part: Part, board: Board) -> list[Part]:
    gate = u.pin_net(part, "GATE")
    return u.partner(board, gate, "G") if gate else []


def _drains(q: Part) -> set[str]:
    return {p.net for p in q.pins.values() if p.clean_name == "D" and p.net}


@register
class LM74502(PartModel):
    name = "LM74502-Q1"
    mpn = ("LM74502*",)
    doc = DOC
    summary = "reverse-polarity protection controller for back-to-back N-FETs: enable / UVLO, over-voltage cut-off, 60 uA gate drive (H version 11 mA)"
    pins = data.PINS
    conversion = "switch"
    params = {
        "por_r": Param.of(
            2.64, 3.35, 3.9,
            f"{T75}: VS POR rising 3.9 V max; no min or typ given: min = falling min + hysteresis min "
            "(2.2 + 0.44 V), typ = falling typ + mid hysteresis (2.8 + 0.555 V)",
        ),
        "por_f": Param.of(2.2, 2.8, 3.1, f"{T75}: VS POR falling", tracks="por_r"),
        "en_f": Param.of(0.32, 0.64, 0.94, f"{T75}: V(ENF), enable threshold for low-IQ shutdown"),
        "uvlo_r": Param.of(1.16, 1.24, 1.32, f"{T75}: V(EN_UVLOR)"),
        "uvlo_f": Param.of(1.027, 1.14, 1.235, f"{T75}: V(EN_UVLOF)", tracks="uvlo_r"),
        "ov_r": Param.of(1.165, 1.25, 1.333, f"{T75}: V(OVR)"),
        "ov_f": Param.of(1.063, 1.143, 1.222, f"{T75}: V(OVF)", tracks="ov_r"),
        "i_ov": Param.of(12e-9, 50e-9, 110e-9, f"{T75}: I(OV) leakage"),
        "i_gate": Param.of(40e-6, 60e-6, 77e-6, f"{T75}: I(GATE) peak source, LM74502-Q1"),
        "r_dis": Param.of(0.4, 1.2, 2.0, f"{T75}: discharge switch RDSON 0.4 .. 2 ohm (no typical given: midpoint used)"),
        "i_cap": Param.of(162e-6, 300e-6, 600e-6, f"{T75}: I(VCAP) source with the pump on"),
        "i_cap_off": Param.of(5e-6, 5e-6, 10e-6, f"{T75}: I(VCAP) sink with the pump off, 5 typ / 10 max uA (no minimum)"),
        "cap_on": Param.of(10.3, 11.6, 13.0, f"{T75}: V(VCAP)-V(VS) pump turn-on", tracks="cap_off"),
        "cap_off": Param.of(11.0, 12.4, 13.9, f"{T75}: V(VCAP)-V(VS) pump turn-off"),
        "cap_uvlo_r": Param.of(5.7, 6.5, 7.5, f"{T75}: V(VCAP UVLO) rising"),
        "cap_uvlo_f": Param.of(5.05, 5.4, 6.2, f"{T75}: V(VCAP UVLO) falling", tracks="cap_uvlo_r"),
        "t_en": Param.of(75e-6, 75e-6, 110e-6, f"{DOC}, 7.6: ENTDLY 75 typ / 110 max us (no minimum)"),
        "t_ov_off": Param.of(0.6e-6, 0.6e-6, 1e-6, f"{DOC}, 7.6: OV to gate off 0.6 typ / 1 max us"),
        "t_ov_on": Param.of(5e-6, 5e-6, 10e-6, f"{DOC}, 7.6: OV release to gate on 5 typ / 10 max us"),
        "iq": Param.of(45e-6, 45e-6, 65e-6, f"{T75}: I(Q) 45 typ / 65 max uA (no minimum)"),
        "ishdn": Param.of(0.9e-6, 0.9e-6, 1.5e-6, f"{T75}: I(SHDN) 0.9 typ / 1.5 max uA"),
    }
    fidelity = Fidelity(
        "behavioural",
        captures=(
            "VS power-on reset, EN shutdown threshold, EN/UVLO and OV comparators with their hysteresis",
            "charge pump into the VCAP capacitor of the netlist, regulated between its on and off thresholds, VCAP "
            "under-voltage lock-out and the enable delay (equation 1 falls out of these)",
            "GATE: 60 uA source up to VCAP, discharge switch to SRC on UVLO, OV or shutdown, with the OV delays",
            "the protected rail behind the back-to-back FETs; OV cut-off and UVLO start/stop voltages from the "
            "dividers; charge pump capacitor against 10 x Ciss; FET VGS rating; dV/dt inrush slew",
        ),
        omits=(
            "the LM74502H-Q1's 11 mA gate drive (the H version is matched but simulated with the 60 uA source)",
            "reverse-polarity behaviour below 0 V on VS and the 100 uA reverse leakage",
            "EN and OV leakage currents in the SPICE model (they are in the divider checks)",
            "temperature",
        ),
        figures=("7.1 / 7.3 / 7.5 / 7.6", "9.3.2 equation 1, figure 9-1", "9.3.3.1 equation 2", "10.2.2.3 / 10.2.2.4"),
    )

    # ------------------------------------------------------------ netlist

    def output_net(self, part: Part, board: Board) -> str | None:
        vs, src = u.pin_net(part, "VS"), u.pin_net(part, "SRC")
        outs = set()
        for q in _fets(part, board):
            outs |= {d for d in _drains(q) if d != vs and not Board.is_ground(d)}
        if len(outs) == 1:
            return outs.pop()
        return src if src and src != vs and not outs else None

    def rails(self, part: Part, an: Any) -> list[RailOut]:
        vs = u.pin_net(part, "VS")
        src = an.rail(vs) if vs else None
        out = self.output_net(part, an.board)
        if src is None or out is None:
            return []
        return [RailOut(out, src.vmin - 0.1, src.vnom - 0.02, src.vmax, vs,
                        f"{vs} behind the FETs of {part.ref} (on-resistance drop allowed for: 0.1 V)",
                        u.pin_net(part, "EN/UVLO"))]

    def across(self, part: Part, an: Any) -> dict[tuple[str, str], tuple[float, str]]:
        cap, vs = u.pin_net(part, "VCAP"), u.pin_net(part, "VS")
        if cap and vs:
            return {(cap, vs): (self.params["cap_off"].hi, f"charge pump: V(VCAP)-V(VS) up to {self.params['cap_off'].hi:g} V ({T75})")}
        return {}

    def _window(self, board: Board, net: str | None, rise: str, fall: str) -> dict[str, Any] | None:
        if not net:
            return None
        div = u.divider(board, net)
        if div is None:
            return None
        k, r, f = div.ratio(), self.params[rise], self.params[fall]
        return {"div": div, "up": u.Span(r.lo * k.lo, r.typ * k.nom, r.hi * k.hi),
                "down": u.Span(f.lo * k.lo, f.typ * k.nom, f.hi * k.hi)}

    def facts(self, part: Part, an: Any) -> dict[str, Any]:
        board: Board = an.board
        f: dict[str, Any] = {"fets": _fets(part, board), "out_net": self.output_net(part, board)}
        en, vs = u.pin_net(part, "EN/UVLO"), u.pin_net(part, "VS")
        f["always_on"] = bool(en and vs and an.root(en) == an.root(vs)) if hasattr(an, "root") else en == vs
        w = self._window(board, en, "uvlo_r", "uvlo_f")
        if w:
            f["uvlo"] = w
        w = self._window(board, u.pin_net(part, "OV"), "ov_r", "ov_f")
        if w:
            f["ov"] = w
        cap = u.pin_net(part, "VCAP")
        if cap and vs:
            c = u.cap_total(board, cap, vs)
            f["c_cap"] = c
            i, uv, t = self.params["i_cap"], self.params["cap_uvlo_r"], self.params["t_en"]
            f["t_drv_en"] = u.Span(t.lo + c.lo * uv.lo / i.hi, t.typ + c.nom * uv.typ / i.typ, t.hi + c.hi * uv.hi / i.lo)
        gate = u.pin_net(part, "GATE")
        if gate:
            for _res, val, far in u.resistors(board, gate):
                c = u.cap_total(board, far)
                if c.nom > 0:
                    ig = self.params["i_gate"]
                    f["c_dvdt"], f["r_gate"] = c, val.nominal
                    f["slew"] = u.Span(ig.lo / c.hi, ig.typ / c.nom, ig.hi / c.lo)
                    if f["out_net"]:
                        co = u.cap_total(board, f["out_net"])
                        f["c_out"] = co
                        f["inrush"] = u.Span(f["slew"].lo * co.lo, f["slew"].nom * co.nom, f["slew"].hi * co.hi)
        return f

    def checks(self, part: Part, an: Any) -> list[Result]:
        f = an.facts(part)
        who = f"{part.ref} {part.value} ({part.address})"
        out: list[Result] = []
        vs = u.pin_net(part, "VS")
        src = an.rail(vs) if vs else None
        if f["out_net"] is None:
            out.append(Result("", f"{who}: protected output", WARN, "no single output net found behind the FETs on GATE",
                              "back-to-back N-FETs with common source on SRC", f"{DOC}, figure 10-1",
                              "The rail behind the part is not propagated.", MARGIN))
        en = u.pin_net(part, "EN/UVLO")
        if en is None:
            out.append(Result("", f"{who}: EN/UVLO", FAIL, "not connected",
                              "tied to VS, driven, or a divider from the input: an internal 3 uA sink holds a floating pin low",
                              f"{DOC}, 9.3.4", "", STOPS))
        w = f.get("uvlo")
        if w is not None:
            desc = f"{w['div'].describe()} from {w['div'].top_net}"
            out.append(Result("", f"{who}: UVLO start / stop on {w['div'].top_net}", INFO,
                              f"on above {w['up'].text('V')}, off below {w['down'].text('V')}", "",
                              f"{T75} (V(EN_UVLOR) 1.16 / 1.24 / 1.32 V, V(EN_UVLOF) 1.027 / 1.14 / 1.235 V)",
                              f"{desc}; resistor tolerances stacked worst case; EN's own sink current is not included."))
            rail = an.rail(w["div"].top_net)
            if rail is not None:
                ok = w["up"].hi < rail.vmin
                out.append(Result("", f"{who}: UVLO start below the lowest input", PASS if ok else FAIL,
                                  f"on above {w['up'].text('V')}", f"< {rail.vmin:.4g} V (lowest {w['div'].top_net})",
                                  T75, desc, "" if ok else STOPS, "" if ok else "a lower divider ratio on EN/UVLO"))
        w = f.get("ov")
        if w is not None:
            desc = f"{w['div'].describe()} from {w['div'].top_net}"
            mode = "cut-off" if w["div"].top_net == vs else ("clamp" if w["div"].top_net == f["out_net"] else "threshold")
            rail = an.rail(w["div"].top_net)
            if rail is not None and mode == "cut-off":
                ok = w["up"].lo > rail.vmax
                out.append(Result("", f"{who}: over-voltage cut-off above the input range", PASS if ok else FAIL,
                                  f"cut-off {w['up'].text('V')}", f"> {rail.vmax:g} V (highest {w['div'].top_net})",
                                  f"{T75} (V(OVR) 1.165 / 1.25 / 1.333 V); input range from board.toml", desc,
                                  "" if ok else STOPS))
                ok = w["down"].lo > rail.vmax
                out.append(Result("", f"{who}: over-voltage release above the input range", PASS if ok else WARN,
                                  f"release {w['down'].text('V')}", f"> {rail.vmax:g} V",
                                  f"{T75} (V(OVF) 1.063 / 1.143 / 1.222 V)",
                                  desc + ". After a trip the FETs turn on again only below the release voltage.",
                                  "" if ok else MARGIN))
            else:
                out.append(Result("", f"{who}: over-voltage {mode}", INFO,
                                  f"{w['up'].text('V')} rising, {w['down'].text('V')} falling", "", T75, desc))
            i_div = self.params["ov_r"].typ / w["div"].bottom_val.nominal
            need = 100 * self.params["i_ov"].hi
            ok = i_div >= need
            out.append(Result("", f"{who}: OV divider current against the OV leakage", PASS if ok else WARN,
                              f"{fmt(i_div, 'A')} at the threshold", f">= {fmt(need, 'A')} (about 100 x the 110 nA maximum leakage)",
                              f"{DOC}, 10.2.2.3", "", "" if ok else MARGIN))
        if "c_cap" in f:
            ciss = []
            for q in f["fets"]:
                m = an.model(q)
                if m is not None:
                    ciss.append(m.ratings.get("ciss_max") or m.ratings.get("ciss") or 0.0)
            need = max(0.1e-6, 10 * sum(ciss))
            c = f["c_cap"]
            ok = c.lo >= need
            out.append(Result("", f"{who}: charge pump capacitor (VCAP to VS)", PASS if ok else FAIL, c.text("F"),
                              f">= {fmt(need, 'F')} (0.1 uF minimum, 10 x Ciss of the FETs)",
                              f"{DOC}, 7.3 and 10.2.2.4",
                              "Ciss of " + (", ".join(f"{q.ref} {fmt(x, 'F')}" for q, x in zip(f["fets"], ciss)) or "no FET with a model")
                              + "; nominal capacitance minus tolerance, no DC-bias loss.",
                              "" if ok else MARGIN))
            out.append(Result("", f"{who}: gate driver enable delay", INFO, f["t_drv_en"].text("s"), "",
                              f"{DOC}, equation 1", "ENTDLY + C(VCAP) x V(VCAP_UVLOR) / I(VCAP), each at its own limit"))
        elif vs:
            out.append(Result("", f"{who}: charge pump capacitor (VCAP to VS)", FAIL, "none found",
                              ">= 0.1 uF from VCAP to VS", f"{DOC}, 7.3", "", STOPS))
        if "slew" in f:
            text = f["slew"].text("V/s")
            if "inrush" in f:
                text += f"; inrush into {f['c_out'].text('F')} on {f['out_net']}: {f['inrush'].text('A')}"
            out.append(Result("", f"{who}: output slew and inrush during start-up", INFO, text, "",
                              f"{DOC}, equation 2",
                              f"I(GATE) 40 / 60 / 77 uA into Cdvdt {f['c_dvdt'].text('F')} behind {fmt(f['r_gate'], 'ohm')}; "
                              "the FETs' own gate charge and the load current are not counted."))
        for q in f["fets"]:
            m = an.model(q)
            vgs = m.ratings.get("vgs_max") if m else None
            if vgs is not None:
                ok = vgs >= 15
                out.append(Result("", f"{who}: gate rating of {q.ref} {q.value}", PASS if ok else FAIL, f"+/-{vgs:g} V",
                                  ">= 15 V (the part drives up to 13.9 V)", f"{DOC}, 7.3 and 10.2.2.2",
                                  "", "" if ok else STOPS, "" if ok else "a FET with a 15 V or higher VGS rating, or a zener from GATE to SRC"))
        if src is not None:
            ok = src.vmax <= 60 and src.vmin >= 4
            out.append(Result("", f"{who}: VS range", PASS if ok else (WARN if src.vmax <= 65 else FAIL),
                              f"{src.vmin:.2f} V to {src.vmax:.2f} V on {vs}", "4 V to 60 V (absolute maximum 65 V)",
                              f"{DOC}, 7.1, 7.3 and 7.5", "", "" if ok else (MARGIN if src.vmax <= 65 else STOPS)))
        return out

    # ------------------------------------------------------------ SPICE

    def spice(self, part: Part, deck: Any) -> None:
        x = part.ref.lower()
        p = lambda key: deck.p(part, key)  # noqa: E731
        en, vs, cap, gate, ov, src = (deck.n(part, k) for k in ("EN/UVLO", "VS", "VCAP", "GATE", "OV", "SRC"))
        cmp_ = blocks.comparator
        cmp_(deck, f"{x}_por", vs, "0", f"{x}_vsok", p("por_r"), p("por_f"), 2e-6)
        en_f = p("en_f")
        # no hysteresis is given for V(ENF): 50 mV is used so that the comparator has two thresholds
        cmp_(deck, f"{x}_en", en, "0", f"{x}_en", en_f + 0.05, en_f, 5e-6)
        cmp_(deck, f"{x}_uv", en, "0", f"{x}_uvok", p("uvlo_r"), p("uvlo_f"), 2e-6 / 0.69)
        cmp_(deck, f"{x}_ov", ov, "0", f"{x}_ovhi", p("ov_r"), p("ov_f"), p("t_ov_off") / 0.69)
        deck.add(f"B{x}_on {x}_on 0 V = v({x}_vsok)*v({x}_en) > 0.5 ? 1 : 0")
        deck.add(f"B{x}_iq {vs} 0 I = v({x}_on) > 0.5 ? {p('iq'):.6g} : {p('ishdn'):.6g}")
        # charge pump between VS and VCAP (9.3.2, figure 9-1)
        cmp_(deck, f"{x}_cpf", cap, vs, f"{x}_cpfull", p("cap_off"), p("cap_on"), 20e-6)
        deck.add(
            f"B{x}_cp {vs} {cap} I = v({x}_on) > 0.5 ? (1 - v({x}_cpfull))*{p('i_cap'):.6g} - v({x}_cpfull)*{p('i_cap_off'):.6g}"
            f" : -{p('i_cap_off'):.6g}*min(max(v({cap},{vs})/0.1, 0), 1)"
        )
        cmp_(deck, f"{x}_cuv", cap, vs, f"{x}_capok", p("cap_uvlo_r"), p("cap_uvlo_f"), 1e-6)
        deck.add(f"B{x}_rdy {x}_rdy 0 V = v({x}_on)*v({x}_capok) > 0.5 ? 1 : 0")
        blocks.delay(deck, f"{x}_drv", f"{x}_rdy", f"{x}_drv", p("t_en"), 2e-6)
        blocks.delay(deck, f"{x}_ovd", f"{x}_ovhi", f"{x}_ovd", 1e-8 + 0 * p("t_ov_off"), p("t_ov_on"))
        deck.add(f"B{x}_gon {x}_gon 0 V = v({x}_drv)*v({x}_uvok)*(1 - v({x}_ovd)) > 0.5 ? 1 : 0")
        lim = lambda expr: f"min(max({expr}, 0), 1)"  # noqa: E731
        deck.add(f"B{x}_gs {cap} {gate} I = v({x}_gon) * {p('i_gate'):.6g} * {lim(f'v({cap},{gate})/0.2')}")
        deck.model(f"{x}_dism", f"sw(vt=0.5 vh=0.1 ron={p('r_dis'):.6g} roff=1g)")
        deck.add(f"B{x}_goff {x}_goff 0 V = 1 - v({x}_gon)", f"S{x}_dis {gate} {src} {x}_goff 0 {x}_dism")
        for node in {en, ov, src, gate}:
            if node != "0":
                deck.add(f"R{x}_lk_{node} {node} 0 1g")


__all__ = ["LM74502"]
