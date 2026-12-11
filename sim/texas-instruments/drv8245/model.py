"""Texas Instruments DRV8245-Q1: automotive H-bridge driver, 4.5 V to 35 V, with integrated current
sense (IPROPI) and SPI or hardware configuration.

A harvest-models part model for circuit-synth's board simulator: pin data, and checks of the VM
capacitors, the VM range against the over-voltage shutdown, the IPROPI resistor and what its clamp
can put on the pin that reads it, and the nFAULT pull-up. No SPICE.
"""

from __future__ import annotations

from typing import Any

from circuit_synth.boardsim.netlist import Board, Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.values import fmt

from . import pins as data

DOC = data.DOC


@register
class DRV8245(PartModel):
    name = "DRV8245-Q1"
    mpn = ("DRV8245*",)
    doc = DOC
    summary = "automotive H-bridge driver, 4.5 V to 35 V, 15 mohm FETs, current sense output, SPI or hardware configured"
    pins = data.PINS
    params = {
        "aipropi_vqfn": Param.of(6080, 6400, 6720, "AIPROPI 6400 A/A (VQFN-HR) with the -5 .. +5 % error of 2 .. 10.9 A, 6.5.8"),
        "aipropi_htssop": Param.of(5842, 6150, 6458, "AIPROPI 6150 A/A (HTSSOP) with the -5 .. +5 % error of 2 .. 10.9 A, 6.5.8"),
        "v_clamp": Param.of(4.5, 5.0, 5.5, "VIPROPI_LIM 4.5 .. 5.5 V, 6.5.8 (no typical given: midpoint)"),
        "vmov": Param.of(33.6, 35.3, 37.0, "VM over-voltage rising, default setting, 6.5.11 (no typical given: midpoint)"),
        "vmuv": Param.of(4.2, 4.35, 4.5, "VM under-voltage falling, 6.5.11 (no typical given: midpoint)"),
        "iocp": Param.of(32.0, 48.0, 64.0, "IOCP default, 6.5.9 (no typical given: midpoint)"),
    }
    fidelity = Fidelity(
        "pin data",
        captures=(
            "logic, SPI and fault pins with thresholds, internal pulls, open-drain nFAULT and SDO on the nSLEEP level",
            "VM range and absolute maximum, outputs to VM + 0.9 V",
            "checks: 0.1 uF + 10 uF on VM, VM against the over-voltage shutdown, RIPROPI and the current it reads full "
            "scale, the IPROPI clamp against the pins on that net, nFAULT pull-up 1 .. 10 kohm",
        ),
        omits=(
            "no SPICE model: the bridge, current regulation (ITRIP), slew rates and protection timing are not simulated",
            "the SPI register settings (ITRIP, OCP, VMOV levels other than the defaults)",
            "power dissipation and supply currents",
        ),
        figures=("6.1 / 6.3 / 6.5 logic and SPI I/Os", "6.5.8 IPROPI", "6.5.9 / 6.5.11", "table 7-2 external components", "7.3.3.2"),
    )

    def aipropi(self, part: Part) -> Param:
        package = "htssop" if "PWP" in (part.mpn or part.value).upper() else "vqfn"
        return self.params[f"aipropi_{package}"]

    def facts(self, part: Part, an: Any) -> dict[str, Any]:
        f: dict[str, Any] = {}
        ip = u.pin_net(part, "IPROPI")
        if ip:
            down = [(r, v) for r, v, o in u.resistors(an.board, ip) if Board.is_ground(o)]
            if len(down) == 1:
                r, v = down[0]
                a = self.aipropi(part)
                f["r_ipropi"] = (r, v)
                f["volts_per_amp"] = u.Span(v.lo / a.hi, v.nominal / a.typ, v.hi / a.lo)
        return f

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        board: Board = an.board
        out: list[Result] = []
        f = an.facts(part)
        vm = u.pin_net(part, "VM")
        if vm:
            c = u.cap_total(board, vm)
            ok = c.nom >= 10e-6 and any(v.nominal <= 1e-6 for _p, v, _o in u.caps(board, vm, "GND"))
            out.append(Result("", f"{who}: VM capacitors", PASS if ok else WARN, f"{fmt(c.nom, 'F')} on {vm}",
                              "0.1 uF ceramic plus 10 uF or more bulk", f"{DOC}, table 7-2",
                              "All capacitors on the VM net count toward the bulk; their distance from the part is not checked.",
                              "" if ok else MARGIN))
            rail = an.rail(vm)
            if rail is not None:
                ov = self.params["vmov"]
                ok = rail.vmax < ov.lo
                out.append(Result("", f"{who}: VM below the over-voltage shutdown", PASS if ok else WARN,
                                  f"up to {rail.vmax:.2f} V on {vm}", f"< {ov.lo:g} V (VVMOV rising, default 33.6 .. 37 V)",
                                  f"{DOC}, 6.5.11", "Above the threshold the outputs turn off (a fault, not damage: abs max 40 V).",
                                  "" if ok else MARGIN))
        if "r_ipropi" in f:
            r, v = f["r_ipropi"]
            k = f["volts_per_amp"]
            ok = 500 <= v.nominal <= 5000
            out.append(Result("", f"{who}: IPROPI resistor", PASS if ok else WARN, f"{r.ref} {fmt(v.nominal, 'ohm')}",
                              "500 .. 5000 ohm typical", f"{DOC}, table 7-2", "", "" if ok else MARGIN))
            clamp = self.params["v_clamp"]
            out.append(Result("", f"{who}: IPROPI scale", INFO,
                              f"{k.text('V/A')}; {clamp.lo / k.hi:.1f} A of high-side current reaches the {clamp.lo:g} V clamp",
                              "", f"{DOC}, 6.5.8 (AIPROPI, -5 .. +5 % for 2 .. 10.9 A; offset 15 uA)",
                              "Only current from VM through a high-side FET shows on IPROPI (7.3.3.2)."))
            # what the clamp puts on the pins that read IPROPI (directly or through one resistor)
            ip = u.pin_net(part, "IPROPI")
            nets = {ip: 0.0}
            for _rr, rv, o in u.resistors(board, ip):
                if not Board.is_ground(o):
                    nets[o] = rv.nominal
            for net, series in nets.items():
                for other, pin in board.on_net(net):
                    if other is part or other.prefix in ("R", "C", "TP"):
                        continue
                    spec = an.spec(other, pin)
                    if spec is None or spec.abs_max is None:
                        continue
                    lim = an.evaluate(spec.abs_max, other, "min")
                    if lim is None:
                        continue
                    ok = clamp.hi <= lim
                    inj = (clamp.hi - lim) / series if (not ok and series) else None
                    out.append(Result("", f"{who}: IPROPI clamp against {other.ref}.{pin.clean_name}",
                                      PASS if ok else WARN,
                                      f"IPROPI up to {clamp.hi:g} V" + (f" through {fmt(series, 'ohm')}" if series else "")
                                      + (f": about {inj * 1e3:.1f} mA into the pin's protection" if inj else ""),
                                      f"<= {lim:.2f} V ({other.ref} {other.value} absolute maximum)",
                                      f"{DOC}, 6.5.8 (VIPROPI_LIM); {an.model(other).doc}",
                                      f"IPROPI rises to its clamp when the high-side current exceeds {clamp.lo / k.hi:.1f} A "
                                      "(overload, a stalled motor, a short below the OCP threshold of 32 A).",
                                      "" if ok else MARGIN,
                                      "" if ok else "a smaller RIPROPI or a clamp on the reading pin"))
        elif u.pin_net(part, "IPROPI"):
            out.append(Result("", f"{who}: IPROPI resistor", WARN, "no single resistor to ground on IPROPI",
                              "500 .. 5000 ohm to ground, or IPROPI shorted to ground", f"{DOC}, table 7-2", "", MARGIN))
        nf = u.pin_net(part, "nFAULT")
        if nf and not Board.is_ground(nf):
            ups = [(r, v, o) for r, v, o in u.resistors(board, nf) if not Board.is_ground(o)]
            if ups:
                r, v, o = ups[0]
                ok = 1e3 * 0.95 <= v.nominal <= 10e3 * 1.05
                out.append(Result("", f"{who}: nFAULT pull-up", PASS if ok else WARN, f"{r.ref} {fmt(v.nominal, 'ohm')} to {o}",
                                  "1 kohm .. 10 kohm typical", f"{DOC}, table 7-2", "", "" if ok else MARGIN))
        return out


__all__ = ["DRV8245"]
