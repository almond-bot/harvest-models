"""Texas Instruments UCC33420-Q1 (VSON-FCRLF 12, RAQ): pin data.

Source: Texas Instruments SLUSF93E, "UCC33420-Q1 Automotive, 1.5-W, 5.0-V/5.5-V, Isolated DC/DC
Module", January 2024, revised December 2024. Transcribed for harvest-models; the numbers are the
data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import GND, IN, IO_OD, POWER_IN, POWER_OUT, PinSpec

DOC = "Texas Instruments SLUSF93E (UCC33420-Q1), rev E, December 2024"

PINS = (
    PinSpec(
        "EN/FLT",
        IO_OD,
        supply="VINP",
        abs_max=6.0,
        vih=2.1,
        vil=0.8,
        vol=0.5,
        tolerant_off=True,
        note="enable input and fault output, pin 1 (table 5-1), referred to GNDP. VEN_R 2.1 V max, VEN_F 0.8 V min, "
        "IEN 10 uA max at 5 V (6.9). Recommended 0 .. 5.5 V (6.3), abs -0.3 .. 6 V (6.1). On a fault the part "
        "sinks IFault for 200 us typ; with a pull-up of 18 kohm or more the pin reads VFLT 0.5 V max (6.9, "
        "7.3.4.5). Weak internal pull-down (value not given); do not leave open (7.3.1, table 7-1)",
    ),
    PinSpec(
        "VINP",
        POWER_IN,
        op_min=4.5,
        op_max=5.5,
        abs_max=6.0,
        decap=10e-6,
        note="primary supply, pin 2 (table 5-1). Recommended 4.5 .. 5.5 V (6.3), abs -0.3 .. 6 V (6.1). 15 nF "
        "(CIN1) and 10 uF (CIN2) ceramic to GNDP are required (table 5-1, table 8-1). UVLO rising 2.8 typ / "
        "2.9 max V, falling 2.6 min / 2.7 typ V; OVLO rising 5.77 typ / 5.9 max V, falling 5.55 min / 5.72 typ V "
        "(6.9)",
    ),
    PinSpec("GNDP", GND, note="primary ground, pins 3-6 (table 5-1)"),
    PinSpec(
        "SEL",
        IN,
        supply="VCC",
        abs_max=6.0,
        note="output select, pin 7 (table 5-1), referred to GNDS: tied to VCC = 5.0 V, tied to GNDS = 5.5 V. "
        "Recommended 0 .. 5.7 V (6.3); weak internal pull-down, open is unsupported (table 7-1)",
    ),
    PinSpec(
        "VCC",
        POWER_OUT,
        abs_max=6.0,
        note="isolated output, pin 8 (table 5-1), referred to GNDS. 15 nF (COUT1) and 22 uF (COUT2) ceramic to "
        "GNDS are required (table 5-1, table 8-1); the model checks them against the GNDS net (no decap here: the "
        "generic decoupling check counts only capacitors to GND, not to an isolated ground). Abs -0.3 .. 6 V, "
        "sinks 30 mA at most (6.1)",
    ),
    PinSpec("GNDS", GND, note="secondary (isolated) ground, pins 9-12 (table 5-1)"),
)

NOTES = """
All values from SLUSF93E, Electrical Characteristics 6.9 over TJ = -40 .. 150 degC, VINP = 5.0 V.

- VCC: 4.85 / 5.0 / 5.15 V (SEL = VCC, 0 .. 300 mA, VINP = 5.0 V); 5.34 / 5.5 / 5.67 V (SEL = GNDS,
  0 .. 200 mA). Accuracy -4 .. +4 % over VINP 4.5 .. 5.5 V. Line 4 / 12 mV/V, load 0.5 / 0.7 %.
  Ripple 50 / 75 mV (20 MHz bandwidth).
- Output power (6.3): 1.5 W at TA 25 .. 85 degC, 1 W at 105 degC, 0.5 W at 125 degC (VCC 5.0 V,
  VINP 5.0 V +/-10 %). Absolute maximum output power 1.65 W (VINP 4.5 V) / 2.4 W (5.5 V) at 25 degC.
- Input current: 180 uA max disabled; 7 / 15 mA at no load; 489 / 508 / 529 mA at 300 mA out
  (VINP 5.0 V, 25 degC); 45 mA typ into a continuous short.
- fSW 64.5 MHz typ. Soft start: open-loop duty ramp from 6.5 %, 16 ms soft-start timeout, then
  200 us fault report on EN/FLT and auto-restart after 160 ms (7.3.2, 7.3.4.5).
- No current limit is specified; output under-voltage (90 % typ) and over-temperature shut the
  part down into hiccup. No maximum output capacitance is stated, but a large capacitance can
  trip the 16 ms soft-start timeout (7.3.2, figure 7-3).
- The weak pull-downs on EN/FLT and SEL have no stated value.
"""
