"""Texas Instruments TLV755P: 500 mA low-dropout regulator, fixed output, 1.45 V to 5.5 V input.

A harvest-models part model for circuit-synth's board simulator (``cs sim``): pin data, the rail it
makes, and checks of the input headroom, output capacitance and enable. No SPICE model.
"""

from __future__ import annotations

import re
from typing import Any

from circuit_synth.boardsim.netlist import Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, RailOut, register
from circuit_synth.boardsim.results import FAIL, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.values import fmt

from . import pins as data


def _who(part: Part) -> str:
    return f"{part.ref} {part.value} ({part.address})"


@register
class TLV755P(PartModel):
    """Fixed-output LDO: the output voltage is in the part number (TLV75533P = 3.3 V)."""

    name = "TLV755P"
    mpn = ("TLV755*P*",)
    doc = data.DOC
    summary = "500 mA low-dropout regulator, fixed output, 1.45 V to 5.5 V input, active output discharge"
    pins = data.PINS
    conversion = "linear"
    accuracy = 0.015  # 5.5: -1.5 .. +1.5 % over -40 .. 125 degC (VOUT >= 1 V)
    headroom = 0.5  # 5.5 test condition: VIN = VOUT(NOM) + 0.5 V (or 2.0 V, whichever is greater)
    # 5.5: dropout at 500 mA, -40 .. 125 degC, DBV package: (lowest VOUT of the row, V max)
    dropout = ((3.3, 0.238), (2.5, 0.325), (1.8, 0.400), (1.5, 0.425), (1.2, 0.665), (1.0, 0.780))
    cout = (0.47e-6, 200e-6)  # effective capacitance (Table 4-1 note 1) up to the 200 uF of 5.3
    params = {
        "vout": Param.of(0.985, 1.0, 1.015, "output accuracy -1.5 .. +1.5 % over -40 .. 125 degC, 5.5"),
        "ilim": Param.of(0.56, 0.72, 0.865, "output current limit ICL, 5.5"),
        "dropout": Param.of(0.0, 0.150, 0.238, "dropout at 500 mA, 3.3 V <= VOUT < 5 V, DBV, 5.5 (no minimum given)"),
        "uvlo_r": Param.of(1.21, 1.3, 1.44, "UVLO rising, 5.5"),
        "iq": Param.of(14e-6, 25e-6, 40e-6, "ground current at no load, 5.5"),
    }
    fidelity = Fidelity(
        "pin data",
        captures=(
            "supply, output and enable pins with their ranges and absolute maxima",
            "the output rail from the part number with its accuracy, falling into dropout at a low input",
            "the current limit (560 / 720 / 865 mA) as the rail's limit for the power budget",
            "checks: input headroom against dropout, effective output capacitance, enable not left open",
        ),
        omits=(
            "no SPICE model: start-up (550 us typ), foldback, PSRR and transients are not simulated",
            "thermal limits (the power budget sees the current, not the junction temperature)",
        ),
        figures=("table 4-1", "5.1 / 5.3 / 5.5"),
    )

    def vout(self, part: Part) -> float | None:
        """Nominal output from the part number: TLV75533P is 3.3 V, TLV755185P 1.85 V."""
        got = re.match(r"TLV755(\d{2,3})P", (part.mpn or part.value).upper())
        if not got:
            return None
        digits = got.group(1)
        return int(digits) / (10 if len(digits) == 2 else 100)

    def facts(self, part: Part, an: Any) -> dict[str, Any]:
        v = self.vout(part)
        return {"vout": v, "iout_max": 0.5} if v is not None else {}  # 5.3: IOUT 0 .. 500 mA

    def _dropout(self, v: float) -> float | None:
        for lowest, drop in self.dropout:
            if v >= lowest:
                return drop
        return None

    def rails(self, part: Part, an: Any) -> list[RailOut]:
        vin, out = u.pin_net(part, "IN"), u.pin_net(part, "OUT")
        v = self.vout(part)
        src = an.rail(vin) if vin else None
        if not out or src is None or v is None:
            return []
        drop = self._dropout(v) or 0.0
        low = min(v * (1 - self.accuracy), src.vmin - drop)  # in dropout the output follows the input
        p = self.params["ilim"]
        return [
            RailOut(out, low, v, v * (1 + self.accuracy), vin,
                    f"{v:g} V +/-{self.accuracy * 100:g} % from {vin} by {part.ref} ({self.doc}, 5.5)",
                    u.pin_net(part, "EN"), (p.lo, p.typ, p.hi))
        ]

    def checks(self, part: Part, an: Any) -> list[Result]:
        from circuit_synth.boardsim import capdata

        who = _who(part)
        out: list[Result] = []
        v = self.vout(part)
        if v is None:
            return [Result("", f"{who}: output voltage", WARN, f"not read from {part.mpn or part.value}",
                           "TLV755 + voltage digits + P", self.doc, "", MARGIN)]
        vin = u.pin_net(part, "IN")
        src = an.rail(vin) if vin else None
        if src is not None:
            drop = self._dropout(v)
            need = max(v + self.headroom, 2.0)
            if src.vmin >= need:
                status, note = PASS, f"The +/-{self.accuracy * 100:g} % accuracy is specified from this input up."
            elif drop is not None and src.vmin >= v * (1 + self.accuracy) + drop:
                status, note = WARN, (f"Above the dropout ({drop * 1e3:.0f} mV max at 500 mA) but below the input the "
                                      "accuracy is specified at.")
            else:
                status, note = FAIL, "In dropout at the lowest input: the output follows the input."
            out.append(Result("", f"{who}: input above the output", status,
                              f"{src.vmin:.2f} V at the least on {vin}, output {v:g} V",
                              f">= {need:.2f} V (VOUT + 0.5 V or 2.0 V)", f"{self.doc}, 5.5", note,
                              "" if status == PASS else MARGIN))
            ok = src.vmax <= 5.5
            out.append(Result("", f"{who}: input range", PASS if ok else FAIL, f"up to {src.vmax:.2f} V on {vin}",
                              "1.45 V to 5.5 V", f"{self.doc}, 5.3", "", "" if ok else STOPS))
        onet = u.pin_net(part, "OUT")
        if onet:
            items = u.caps(an.board, onet, "GND")
            lo = sum(c.lo * capdata.bias_factor(p, c, v)[0] for p, c, _o in items)
            hi = sum(c.hi * capdata.bias_factor(p, c, v)[0] for p, c, _o in items)
            nom = sum(c.nominal * capdata.bias_factor(p, c, v)[0] for p, c, _o in items)
            ok = self.cout[0] <= lo and hi <= self.cout[1]
            out.append(Result("", f"{who}: effective output capacitance", PASS if ok else FAIL,
                              f"{fmt(nom, 'F')} ({fmt(lo, 'F')} to {fmt(hi, 'F')}) at {v:g} V on {onet}, {len(items)} capacitors",
                              f"{fmt(self.cout[0], 'F')} effective to {fmt(self.cout[1], 'F')}",
                              f"{self.doc}, table 4-1 note 1 and 5.3",
                              "Every capacitor from the output net to ground, with tolerance and DC-bias loss.",
                              "" if ok else STOPS))
        if u.pin_net(part, "EN") is None:
            out.append(Result("", f"{who}: enable", FAIL, "EN not connected",
                              "driven or tied: the data sheet states no internal pull", f"{self.doc}, table 4-1",
                              "", STOPS))
        return out


__all__ = ["TLV755P"]
