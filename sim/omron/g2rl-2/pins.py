"""Omron G2RL-2 DC24 (DPDT PCB power relay, 24 VDC standard coil): pin data.

Source: Omron "G2RL PCB Power Relay" data sheet, Cat. No. J117-E1-17 (0621). Transcribed for
harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import PASSIVE, PinSpec

DOC = "Omron G2RL data sheet, Cat. No. J117-E1-17 (0621)"

COIL = ("1", "8")

PINS = (
    PinSpec(
        "1|8",
        PASSIVE,
        note="coil, terminals 1 and 8, no polarity (terminal arrangement, bottom view). 24 VDC standard: 16.7 mA, "
        "1440 ohm +/-10 % at 23 degC; must operate 70 % max (16.8 V), must release 10 % min (2.4 V), max voltage "
        "130 % at 85 degC (31.2 V); about 400 mW (ratings, coil)",
    ),
    PinSpec("3|6", PASSIVE, note="common of pole A (3) and pole B (6) (terminal arrangement)"),
    PinSpec("4|5", PASSIVE, note="normally open of pole A (4) and pole B (5) (terminal arrangement)"),
    PinSpec(
        "2|7",
        PASSIVE,
        note="normally closed of pole A (2) and pole B (7). 2-pole contacts: 8 A at 250 VAC / 30 VDC resistive, max "
        "switching 440 VAC / 300 VDC, 8 A; contact resistance 100 mohm max; operate 15 ms max, release 5 ms max "
        "(ratings, contacts; characteristics)",
    ),
)

NOTES = """
All values from Omron J117-E1-17, the G2RL-2 (2-pole, standard) column, 23 degC.

- Coil, 24 VDC standard: rated current 16.7 mA; coil resistance 1,440 ohm (+/-10 %, at a coil
  temperature of 23 degC); must operate voltage 70 % max of rated (16.8 V); must release voltage 10 %
  min (2.4 V); max voltage 130 % at 85 degC (31.2 V; higher at lower ambient, figure "Ambient
  Temperature vs. Maximum Coil Voltage"); power consumption about 400 mW.
- Contacts, 2-pole: rated load 8 A at 250 VAC and 8 A at 30 VDC (resistive); rated carry current 8 A
  (70 degC) / 5 A (85 degC); max switching 440 VAC, 300 VDC, 8 A; failure rate (P level) 40 mA at 24 VDC
  (reference).
- Characteristics: contact resistance 100 mohm max (5 VDC, 1 A); operate time 15 ms max; release time
  5 ms max; insulation 1,000 Mohm; ambient -40 .. 85 degC.
- Holding voltage (PWM / -PW1 note): at least 55 % of rated after 100 ms at rated voltage; stated for
  -PW1 types, listed here only for reference.
- Not given: coil inductance, a typical or minimum must-operate voltage, a maximum must-release voltage,
  typical operate / release times, contact bounce. The model uses the worst case of each limit given.
"""
