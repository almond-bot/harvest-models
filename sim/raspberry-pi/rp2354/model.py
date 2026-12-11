"""Raspberry Pi RP2354A: RP2350 microcontroller with 2 MB of flash in the package, QFN-60.

A harvest-models part model for circuit-synth's board simulator: pin data (FT and standard IO
thresholds as functions of IOVDD), the DVDD rail its core regulator makes, the crystal data for the
crystal checks, and checks of the core regulator's components, the VREG_AVDD filter, the supply
sequencing note and the USB series resistors. No SPICE.
"""

from __future__ import annotations

from typing import Any

from circuit_synth.boardsim.netlist import Board, Part
from circuit_synth.boardsim.parts import _util as u
from circuit_synth.boardsim.parts.base import Fidelity, Param, PartModel, RailOut, register
from circuit_synth.boardsim.results import FAIL, INFO, MARGIN, PASS, STOPS, WARN, Result
from circuit_synth.boardsim.values import fmt, try_of

from . import pins as data

DOC = data.DOC


@register
class RP2354(PartModel):
    name = "RP2354"
    mpn = ("RP2354*",)
    doc = DOC
    summary = "RP2350 microcontroller with 2 MB stacked flash: dual Cortex-M33 / Hazard3, 150 MHz, on-chip core regulator"
    pins = data.PINS
    params = {
        "dvdd": Param.of(1.067, 1.1, 1.133, "core regulator VOUT 1.1 V default, -3 .. +3 % in normal mode, table 1442"),
        "vreg_ilim": Param.of(0.26, 0.5, 0.8, "core regulator current limit, normal mode, table 1442"),
        "vreg_imax": Param.of(0.2, 0.2, 0.2, "core regulator IMAX 200 mA, normal mode, table 1442"),
        "l_vreg": Param.of(2.64e-6, 3.3e-6, 3.96e-6, "VREG inductor 3.3 uH +/-20 %, 6.3.8.2"),
    }
    xtal = {
        "cin": 0.0,
        "ppm": 1000.0,
        "source": "Raspberry Pi RP2350 Datasheet 8.1.2.3: the clocks tolerate up to 1000 ppm of XOSC error (USB "
        "needs its own accuracy); XIN / XOUT pin capacitance is not stated (0 pF used: the stray estimate covers it)",
    }
    fidelity = Fidelity(
        "pin data",
        captures=(
            "every pin of the QFN-60: FT GPIO0..25 (abs max 5.5 / 4.2 / 3.63 V by IOVDD, 3.63 V unpowered), standard IO "
            "GPIO26..29 / ADC and QSPI, IO levels as functions of IOVDD, RUN / SWD pull-ups, USB levels",
            "all seven supplies with their ranges and the decoupling the data sheet states",
            "the DVDD rail from the core regulator (1.1 V +/-3 %, 200 mA, 260 .. 800 mA limit)",
            "crystal data for the crystal checks (1000 ppm tolerance)",
            "checks: regulator inductor and capacitors, VREG_AVDD RC filter, VREG_VIN with VREG_AVDD, 27 ohm USB series "
            "resistors, QSPI_IOVDD at 3.3 V",
        ),
        omits=(
            "firmware-set state: GPIO direction, pulls, drive strength (outputs taken at the 4 mA setting)",
            "the regulator's dynamics and the XOSC amplifier (no transconductance in the data sheet)",
            "supply currents and the ADC's accuracy; no SPICE model",
        ),
        figures=("tables 1426 .. 1442", "6.1 power supplies", "6.3.7 / 6.3.8 core regulator", "8.2 XOSC"),
    )

    # ------------------------------------------------------------ regulator

    def _inductor(self, part: Part, board: Board) -> tuple[Part, Any, str] | None:
        lx = u.pin_net(part, "VREG_LX")
        if not lx:
            return None
        found = []
        for cand, other in board.two_terminal(lx, ("L",)):
            val = try_of(cand)
            found.append((cand, val, other))
        return found[0] if len(found) == 1 else None

    def rails(self, part: Part, an: Any) -> list[RailOut]:
        got = self._inductor(part, an.board)
        dvdd, vin = u.pin_net(part, "DVDD"), u.pin_net(part, "VREG_VIN")
        if got is None or not dvdd or got[2] != dvdd or not vin or an.rail(vin) is None:
            return []
        p, lim = self.params["dvdd"], self.params["vreg_ilim"]
        return [RailOut(dvdd, p.lo, p.typ, p.hi, vin, f"{part.ref} core regulator, 1.1 V +/-3 % ({DOC}, table 1442)",
                        None, (lim.lo, lim.typ, lim.hi))]

    def facts(self, part: Part, an: Any) -> dict[str, Any]:
        got = self._inductor(part, an.board)
        return {"iout_max": self.params["vreg_imax"].typ, "inductor": got} if got else {}

    # ------------------------------------------------------------ checks

    def checks(self, part: Part, an: Any) -> list[Result]:
        who = f"{part.ref} {part.value} ({part.address})"
        board: Board = an.board
        out: list[Result] = []
        dvdd = u.pin_net(part, "DVDD")
        got = self._inductor(part, board)
        if got is not None:
            ind, val, other = got
            if other != dvdd:
                out.append(Result("", f"{who}: core regulator inductor", FAIL, f"{ind.ref} goes to {other}, not DVDD ({dvdd})",
                                  "VREG_LX - L - DVDD / VREG_FB", f"{DOC}, 6.3.7 figure 19", "", STOPS))
            elif val is None or val.unit != "H":
                out.append(Result("", f"{who}: core regulator inductor", WARN, f"{ind.ref} value '{ind.value}' not read",
                                  "3.3 uH +/-20 %", f"{DOC}, 6.3.8.2", "", MARGIN))
            else:
                p = self.params["l_vreg"]
                ok = p.lo <= val.nominal <= p.hi
                rec = "AOTA-B201610S3R3" in (ind.mpn or "").upper()
                out.append(Result("", f"{who}: core regulator inductor", PASS if ok else FAIL,
                                  f"{ind.ref} {fmt(val.nominal, 'H')} {ind.mpn}".strip(), "3.3 uH +/-20 %, shielded, polarity-marked, "
                                  "<= 250 mohm, Isat >= 1.5 A", f"{DOC}, 6.3.8.2",
                                  ("The recommended AOTA-B201610S3R3-101-T. " if rec else
                                   "Not the recommended AOTA-B201610S3R3-101-T: check shielding, polarity mark, DCR and Isat by hand. ")
                                  + "Its orientation on the layout matters (6.3.8.3).",
                                  "" if ok else STOPS))
            if dvdd:
                c = u.cap_total(board, dvdd)
                ok = c.nom >= 4.7e-6 * 0.8
                out.append(Result("", f"{who}: regulator output capacitance on DVDD", PASS if ok else FAIL,
                                  f"{fmt(c.nom, 'F')} on {dvdd}", "COUT 4.7 uF +/-20 % (plus 100 nF on the DVDD pins, a second 4.7 uF recommended)",
                                  f"{DOC}, 6.1.3 and 6.3.8.2", "Nominal values; ESR, ESL and placement not checked.",
                                  "" if ok else STOPS))
        vin, avdd = u.pin_net(part, "VREG_VIN"), u.pin_net(part, "VREG_AVDD")
        if avdd:
            series = [(r, v, o) for r, v, o in u.resistors(board, avdd) if not Board.is_ground(o)]
            c = u.cap_total(board, avdd)
            ok = bool(series) and c.nom >= 1e-6
            out.append(Result("", f"{who}: VREG_AVDD RC filter", PASS if ok else WARN,
                              (", ".join(f"{r.ref} {fmt(v.nominal, 'ohm')} from {o}" for r, v, o in series) or "no series resistor")
                              + f", {fmt(c.nom, 'F')} on {avdd}", "33 ohm in series and 4.7 uF to ground",
                              f"{DOC}, 6.3.7 figure 19 and 6.3.8.1", "VREG_AVDD is noise sensitive and also powers POR and brown-out.",
                              "" if ok else MARGIN))
            if vin and series:
                same = an.root(series[0][2]) == an.root(vin)
                out.append(Result("", f"{who}: VREG_VIN and VREG_AVDD from one supply", PASS if same else WARN,
                                  f"VREG_VIN on {vin}, VREG_AVDD from {series[0][2]}", "powered up together",
                                  f"{DOC}, 6.1.8", "", "" if same else MARGIN))
        qspi = u.pin_net(part, "QSPI_IOVDD")
        rail = an.rail(qspi) if qspi else None
        if rail is not None:
            ok = rail.vmin >= 2.97 and rail.vmax <= 3.63
            out.append(Result("", f"{who}: QSPI_IOVDD at 3.3 V for the internal flash", PASS if ok else FAIL,
                              f"{rail.vmin:.2f} V to {rail.vmax:.2f} V on {qspi}", "2.97 V to 3.63 V (RP2354)",
                              f"{DOC}, table 1441 and note", "", "" if ok else STOPS))
        for pin in ("USB_DP", "USB_DM"):
            net = u.pin_net(part, pin)
            if not net:
                continue
            res = [(r, v, o) for r, v, o in u.resistors(board, net) if not Board.is_ground(o)]
            if not res:
                out.append(Result("", f"{who}: {pin} series resistor", WARN, f"none on {net}", "27 ohm in series",
                                  f"{DOC}, table 1431", "", MARGIN))
                continue
            r, v, o = res[0]
            ok = 22 <= v.nominal <= 33
            out.append(Result("", f"{who}: {pin} series resistor", PASS if ok else WARN, f"{r.ref} {fmt(v.nominal, 'ohm')} to {o}",
                              "27 ohm", f"{DOC}, table 1431",
                              "This check passes 22 .. 33 ohm; the data sheet names 27 ohm only.", "" if ok else MARGIN))
        out.append(Result("", f"{who}: firmware-set pins", INFO, "GPIO direction, pulls and drive are set by firmware",
                          "", DOC, "GPIOs are checked as push-pull IO at the 4 mA drive with no pull."))
        return out


__all__ = ["RP2354"]
