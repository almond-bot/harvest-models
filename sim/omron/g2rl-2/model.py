"""Omron G2RL-2 (DPDT PCB power relay), 24 VDC standard coil.

A harvest-models part model for circuit-synth's board simulator: the coil as a 1440 ohm resistance
between its terminals (so a transistor that drives it sees a load and a pull to the coil's supply), checks
of the coil voltage against must-operate and the maximum, and of the contacts' voltage against their
30 VDC rating, and a behavioural SPICE model: coil resistance, an armature that pulls in at the
must-operate voltage and drops out at the must-release voltage after the operate / release times, and
both poles as switches (COM-NO when energised, COM-NC when not).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from circuit_synth.boardsim.netlist import Board, Part, Pin
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, PinSpec, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.spice import blocks

from . import pins as data

DOC = data.DOC
V_RATED = 24.0
R_COIL = 1440.0
POLES = (("3", "4", "2"), ("6", "5", "7"))  # (COM, NO, NC) of pole A and pole B


@register
class G2RL2(PartModel):
    name = "G2RL-2 DC24"
    mpn = ("G2RL-2 DC24", "G2RL-2-DC24", "G2RL-2DC24", "G2RL-2 24VDC")
    doc = DOC
    summary = "DPDT PCB power relay, 8 A at 30 VDC, 24 VDC coil (1440 ohm)"
    pins = data.PINS
    kind = "relay"
    params = {
        "r_coil": Param.of(R_COIL * 0.9, R_COIL, R_COIL * 1.1, "coil resistance 1,440 ohm +/-10 % at 23 degC"),
        "v_op": Param.of(16.8, 16.8, 16.8, "must operate 70 % of 24 V, maximum only (no typical given: the limit is used)"),
        "v_rel": Param.of(2.4, 2.4, 2.4, "must release 10 % of 24 V, minimum only (no typical given: the limit is used)"),
        "t_op": Param.of(15e-3, 15e-3, 15e-3, "operate time 15 ms max (no typical given: the limit is used)"),
        "t_rel": Param.of(5e-3, 5e-3, 5e-3, "release time 5 ms max (no typical given: the limit is used)"),
        "r_contact": Param.of(0.0, 0.05, 0.1, "contact resistance 100 mohm max (no typical given: half of it)"),
    }
    fidelity = Fidelity(
        "behavioural",
        captures=(
            "coil: 1440 ohm +/-10 % between terminals 1 and 8 (also as a pull to the coil's supply for the checks)",
            "armature: energised above the 16.8 V must-operate voltage after the 15 ms operate time, released below the "
            "2.4 V must-release voltage after the 5 ms release time (the data sheet's limits; no typical values are given)",
            "both poles as switches: COM-NO closed while energised, COM-NC while released, 100 mohm max",
            "checks: coil voltage against must-operate and the 130 % maximum; contact voltage against the 30 VDC rating",
        ),
        omits=(
            "coil inductance (not given), so no flyback transient; contact bounce; the coil's temperature rise",
            "contact current against the 8 A rating (the current is not known from the netlist)",
        ),
        figures=("ratings: coil, contacts", "characteristics", "terminal arrangement"),
    )

    # ------------------------------------------------------------ netlist

    def _coil(self, part: Part) -> tuple[str | None, str | None]:
        return u.pin_net(part, "1"), u.pin_net(part, "8")

    def pin_spec(self, pin: Pin, part: Part | None = None) -> PinSpec | None:
        spec = super().pin_spec(pin, part)
        if spec is None or part is None or pin.clean_name != "8":
            return spec
        # The coil as a resistance from terminal 8 to terminal 1 (or to ground when terminal 1 is grounded).
        a, b = self._coil(part)
        if a and Board.is_ground(a):
            return replace(spec, pull=f"down:{R_COIL:g}")
        if b and Board.is_ground(b):
            return spec
        return replace(spec, pull=f"up:{R_COIL:g}", supply="1")

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        out: list[Result] = []
        a, b = self._coil(part)
        if a and b:

            def level(net: str) -> tuple[float, float] | None:
                if Board.is_ground(net):
                    return (0.0, 0.0)
                r = an.rail(net)
                return (r.vmin, r.vmax) if r is not None else None

            la, lb = level(a), level(b)
            how = f"{a} to {b}"
            if la is None and lb is None:
                out.append(Result("", f"{who}: coil voltage", INFO, "not computed", "16.8 V to 31.2 V", DOC,
                                  f"Neither coil terminal ({a}, {b}) is on a rail with a known level."))
            else:
                if la is None or lb is None:
                    # one end on a switch (a transistor's drain): taken as closed to 0 V, its drop not counted
                    how = f"{a if la is not None else b} with the switch on {b if la is not None else a} closed (its drop not counted)"
                    la, lb = la or (0.0, 0.0), lb or (0.0, 0.0)
                if la[1] < lb[1]:
                    la, lb = lb, la
                lo, hi = la[0] - lb[1], la[1] - lb[0]
                v_op = self.params["v_op"].hi
                ok = lo >= v_op and hi <= 1.3 * V_RATED
                out.append(Result("", f"{who}: coil voltage", PASS if ok else FAIL, f"{lo:.2f} V to {hi:.2f} V ({how})",
                                  f">= {v_op:g} V (must operate, 70 %), <= {1.3 * V_RATED:g} V (130 % at 85 degC)",
                                  f"{DOC}, ratings: coil",
                                  "The relay pulls in only above must-operate; the board's lowest supply must reach it.",
                                  "" if ok else STOPS))
        for com, no, nc in POLES:
            nets = [n for n in (u.pin_net(part, com), u.pin_net(part, no), u.pin_net(part, nc)) if n]
            highs = []
            for net in nets:
                if Board.is_unconnected(net):
                    continue
                lv = an.level(net) if not Board.is_ground(net) else None
                highs.append(0.0 if Board.is_ground(net) else (lv.vmax if lv is not None else None))
            if not highs:
                continue
            pole = "A" if com == "3" else "B"
            known = [h for h in highs if h is not None]
            if len(known) < len(highs) or not known:
                out.append(Result("", f"{who}: pole {pole} contact voltage", INFO, "a contact net has no known level",
                                  "<= 30 VDC (8 A resistive rating)", DOC, ", ".join(nets)))
                continue
            v = max(known)
            ok = v <= 30.0
            out.append(Result("", f"{who}: pole {pole} contact voltage", PASS if ok else (WARN if v <= 300 else FAIL),
                              f"up to {v:.1f} V on {', '.join(n for n in nets if not Board.is_unconnected(n))}",
                              "<= 30 VDC for the 8 A resistive rating (300 VDC max switching voltage)", f"{DOC}, ratings: contacts",
                              "The highest level of the pole's nets, an upper bound for the voltage the open contact breaks. "
                              "The current through it is not known here: 8 A resistive at 30 VDC.",
                              "" if ok else (MARGIN if v <= 300 else STOPS)))
        return out

    # ------------------------------------------------------------ SPICE

    def spice(self, part: Part, deck: Any) -> None:
        x = part.ref.lower()
        p = lambda key: deck.p(part, key)  # noqa: E731
        c1, c2 = deck.n(part, "1"), deck.n(part, "8")
        deck.add(f"R{x}_coil {c1} {c2} {p('r_coil'):.6g}")
        deck.add(f"B{x}_vc {x}_vc 0 V = abs(v({c1},{c2}))")
        blocks.comparator(deck, f"{x}_arm", f"{x}_vc", "0", f"{x}_pull", p("v_op"), p("v_rel"), 1e-5)
        blocks.delay(deck, f"{x}_dly", f"{x}_pull", f"{x}_on", p("t_op"), p("t_rel"))
        deck.add(f"B{x}_off {x}_off 0 V = 1 - v({x}_on)")
        ron = max(p("r_contact"), 1e-3)
        deck.model(f"{x}_ct", f"sw(vt=0.5 vh=0.1 ron={ron:.6g} roff=1g)")
        for i, (com, no, nc) in enumerate(POLES):
            com_n = deck.n(part, com)
            # insulation resistance, 1000 Mohm min (characteristics): keeps a contact whose other side the deck
            # leaves open from floating
            for pin in (com, no, nc):
                net = u.pin_net(part, pin)
                if net and not Board.is_unconnected(net) and not Board.is_ground(net):
                    deck.add(f"R{x}_ins{pin} {deck.n(part, pin)} 0 1g")
            for pin, ctl in ((no, f"{x}_on"), (nc, f"{x}_off")):
                net = u.pin_net(part, pin)
                if not net or Board.is_unconnected(net):
                    continue
                deck.add(f"S{x}_{i}{pin} {com_n} {deck.n(part, pin)} {ctl} 0 {x}_ct")


__all__ = ["G2RL2"]
