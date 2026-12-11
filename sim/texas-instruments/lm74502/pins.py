"""Texas Instruments LM74502-Q1 / LM74502H-Q1 (SOT-23-8 DDF): pin data.

Source: Texas Instruments SNOSDE0A, "LM74502-Q1, LM74502H-Q1 Reverse Polarity Protection
Controller with Overvoltage Protection", February 2022, revised May 2022. Transcribed for
harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, GND, NC, POWER_IN, POWER_OUT, PinSpec

DOC = "Texas Instruments SNOSDE0A (LM74502-Q1), rev A, May 2022"

PINS = (
    PinSpec(
        "EN/UVLO",
        ANALOG,
        abs_max=65.0,
        note="enable / UVLO, pin 1 (table 6-1). Abs max -0.3 .. 65 V with VS > 0 (7.1); recommended -60 .. 60 V "
        "(7.3). Rising 1.16 / 1.24 / 1.32 V, falling 1.027 / 1.14 / 1.235 V; below V(ENF) 0.32 / 0.64 / 0.94 V "
        "the part shuts down (7.5). An internal 3 uA typ / 5 uA max sink pulls a floating pin low and disables "
        "the part (9.3.4). May be tied to VS",
    ),
    PinSpec("GND", GND, note="ground, pin 2 (table 6-1)"),
    PinSpec("N.?C", NC, note="no connection, pin 3 (table 6-1)"),
    PinSpec(
        "VCAP",
        POWER_OUT,
        supply="VS",
        abs_max="VS+15",
        note="charge pump output, pin 4 (table 6-1); the capacitor goes from VCAP to VS, not to ground. VCAP to VS "
        "-0.3 .. 15 V (7.1); 0.1 uF minimum (7.3), and at least 10 x the MOSFETs' effective Ciss (10.2.2.4). The "
        "pump holds VCAP - VS between 10.3 / 11.6 / 13 V (on) and 11 / 12.4 / 13.9 V (off) (7.5)",
    ),
    PinSpec(
        "VS",
        POWER_IN,
        op_min=4.0,
        op_max=60.0,
        abs_max=65.0,
        abs_min=-65.0,
        decap=22e-9,
        note="supply, pin 5 (table 6-1). Operating input 4 .. 60 V (7.5), -60 .. 60 V recommended (7.3), abs "
        "-65 .. 65 V (7.1). At least 22 nF from VS to ground (7.3); table 6-1 asks for 100 nF. POR rising 3.9 V "
        "max, falling 2.2 / 2.8 / 3.1 V (7.5)",
    ),
    PinSpec(
        "GATE",
        ANALOG,
        note="gate drive, pin 6 (table 6-1). Rated against SRC only: GATE to SRC 0 .. 15 V (7.1). Source "
        "40 / 60 / 77 uA (LM74502-Q1), 3 / 11 mA (LM74502H-Q1); sink 2370 mA typ; discharge switch 0.4 .. 2 ohm "
        "(7.5). The MOSFET VGS rating must be 15 V or more (7.3)",
    ),
    PinSpec(
        "OV",
        ANALOG,
        abs_max=65.0,
        note="over-voltage input, pin 7 (table 6-1). Abs max -0.3 .. 65 V with VS > 0 (7.1). Rising 1.165 / 1.25 / "
        "1.333 V, falling 1.063 / 1.143 / 1.222 V; leakage 12 / 50 / 110 nA (7.5). Divider from the input = "
        "cut-off, from the output = clamp (9.3.5). Tie to GND when unused",
    ),
    PinSpec(
        "SRC",
        ANALOG,
        supply="VS",
        abs_max="VS",
        note="common source of the back-to-back MOSFETs, pin 8 (table 6-1). SRC to GND -(70 - VS) .. VS with "
        "VS > 0 (7.1)",
    ),
)

NOTES = """
All values from SNOSDE0A. Electrical characteristics 7.5 over TJ = -40 .. 125 degC, VS = 12 V typ.

- Shutdown current 0.9 / 1.5 uA; operating IQ 45 / 65 uA; reverse leakage 100 / 150 uA (VS 0 .. -65 V).
- Charge pump source 162 / 300 / 600 uA (VCAP - VS = 7 V), sink 5 / 10 uA when off; VCAP - VS at
  VS = 3.2 V: 8 V min. VCAP UVLO rising 5.7 / 6.5 / 7.5 V, falling 5.05 / 5.4 / 6.2 V.
- Gate driver enable delay (equation 1): 75 us + C(VCAP) x 6.5 V / 300 uA (typical figures).
- 7.6: EN to gate-on 75 typ / 110 max us (stated for the H version), gate off on EN 2 us typ,
  gate off on OV 0.6 / 1 us, gate on after OV 5 / 10 us. No minimums are given.
- Inrush (equation 2): Cdvdt = IGATE x COUT / IINRUSH, with RG in series (figure 9-2); not for the
  H version.
- The maximum VGS the part drives is 13.9 V (10.2.2.2), hence the 15 V MOSFET rating.
- Unlike the LM7480x, the LM74502 has no reverse-current blocking: it is a reverse-polarity and
  load-disconnect controller (data sheet, description).
"""
