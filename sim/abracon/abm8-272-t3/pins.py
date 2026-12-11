"""Abracon ABM8-272-T3: 12 MHz crystal, 10 pF load, 3.2 x 2.5 mm: pin data and ratings.

Source: Abracon drawing # 456603, revision B, date of issue September 16, 2024 ("ABM8-272-T3 Ultra
Miniature Ceramic SMD Crystal"). Transcribed for harvest-models; the numbers are the data sheet's,
the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, GND, PinSpec

DOC = "Abracon ABM8-272-T3, drawing 456603 rev B, September 2024"

PINS = (
    PinSpec(
        r"1|3",
        ANALOG,
        note="crystal terminals, pads 1 and 3 (mechanical dimensions, page 4). No voltage rating; the limit is the drive "
        "level, 10 uW typ, 200 uW max",
    ),
    PinSpec("GND|2|4", GND, note="pads 2 and 4, case ground (mechanical dimensions, page 4)"),
)

RATINGS = {
    "frequency": 12.0e6,  # Hz, center frequency, fundamental AT
    "load_capacitance": 10e-12,  # F
    "esr_max": 50.0,  # ohm, R1 max
    "c0_max": 3.0e-12,  # F, shunt capacitance max
    "drive_level_max": 200e-6,  # W
    "drive_level_typ": 10e-6,  # W
    "tolerance_ppm": 30.0,  # +/- ppm at +25 degC
    "stability_ppm": 30.0,  # +/- ppm over -40 .. +85 degC, ref. to +25 degC
    "aging_ppm": 5.0,  # +/- ppm first year at 25 +/- 3 degC
    "temp_range": (-40.0, 85.0),  # degC, operating
    "source": "Abracon drawing 456603 rev B, Key Electrical Specifications (page 2)",
}

NOTES = """
All values from Abracon drawing 456603 rev B (page 2, Key Electrical Specifications):
12.000 MHz fundamental AT; operating -40 .. +85 degC; tolerance +/-30 ppm at 25 degC; stability
+/-30 ppm over temperature; ESR 50 ohm max; C0 3.0 pF max; CL 10 pF; drive 10 typ / 200 max uW;
aging +/-5 ppm first year; insulation 500 Mohm min at 100 Vdc. Motional C1 / L1 are not given.
The RP2350 data sheet (8.2.1.1, table 597) quotes the same figures and recommends this part.
"""
