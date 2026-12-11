"""Abracon ABM8-272-T3: 12 MHz, 10 pF crystal, the one Raspberry Pi recommends for the RP2040 / RP235x.

A harvest-models part model for circuit-synth's board simulator: crystal ratings for its crystal
checks (load capacitance, frequency error, drive level against the oscillator it hangs on).
"""

from __future__ import annotations

from circuit_synth.boardsim.parts.base import Fidelity, PartModel, register

from . import pins as data


def _crystal(r: dict) -> dict:
    total = r["tolerance_ppm"] + r["stability_ppm"] + r["aging_ppm"]
    return {
        "f": r["frequency"],
        "cl": r["load_capacitance"],
        "esr": r["esr_max"],
        "c0": r["c0_max"],
        "drive_max": r["drive_level_max"],
        "ppm_total": total,
        "ppm_note": f"The crystal's own error: +/-{r['tolerance_ppm']:g} ppm at 25 degC, +/-{r['stability_ppm']:g} ppm over "
        f"{r['temp_range'][0]:g} to {r['temp_range'][1]:g} degC, +/-{r['aging_ppm']:g} ppm first-year ageing.",
        "temp_range": r["temp_range"],
    }


@register
class ABM8_272_T3(PartModel):
    name = "ABM8-272-T3"
    mpn = ("ABM8-272-T3*", "ABM8-272*")
    doc = data.DOC
    summary = "12 MHz crystal, 10 pF load, +/-30 ppm, 3.2 x 2.5 mm"
    pins = data.PINS
    kind = "crystal"
    ratings = _crystal(data.RATINGS)
    fidelity = Fidelity(
        "pin data",
        captures=("frequency, load capacitance, ESR, C0, drive level and ppm budget for circuit-synth's crystal checks",),
        omits=("motional parameters (not in the data sheet); no SPICE model",),
        figures=("page 2 key electrical specifications", "page 4 mechanical dimensions"),
    )


__all__ = ["ABM8_272_T3"]
