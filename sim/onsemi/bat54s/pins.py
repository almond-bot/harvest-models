"""onsemi BAT54SL (BAT54SLT1G, SOT-23): 30 V dual series Schottky diode: pin data.

Source: onsemi BAT54SLT1/D, "Dual Series Schottky Barrier Diodes BAT54SL", Rev. 18, May 2021. Transcribed
for harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "onsemi BAT54SLT1/D (BAT54SL), Rev. 18, May 2021"

PINS = (
    PinSpec("1|A", ANALOG, note="pin 1: anode of the lower diode (pinout, page 1)"),
    PinSpec("2|C|K", ANALOG, note="pin 2: cathode of the upper diode (pinout, page 1)"),
    PinSpec("3|A/C|C/A|K/A|A/K", ANALOG, note="pin 3: cathode of the lower diode and anode of the upper one (pinout, page 1). "
            "Each diode: VR 30 V; IF 200 mA DC, IFRM 300 mA, IFSM 600 mA (< 10 ms); PF 225 mW for the package (maximum ratings)"),
)

NOTES = """
All values from BAT54SLT1/D Rev. 18, TA = 25 degC, each diode.

- Maximum: VR 30 V; PF 225 mW (derate 1.8 mW/degC above 25 degC); IF 200 mA; IFSM 600 mA (tp < 10 ms),
  1.0 A (1 s square); IFRM 300 mA (1 s, 66 % duty); TJ -55 .. 150 degC.
- Electrical: V(BR)R 30 V min at 10 uA; CT 7.6 typ / 10 max pF at 1 V; IR 0.15 typ / 2.0 max uA at
  25 V; VF typ / max 0.22 / 0.24 V at 0.1 mA, 0.29 / 0.32 V at 1 mA, 0.35 / 0.40 V at 10 mA, 0.41 /
  0.50 V at 30 mA, 0.52 / 0.80 V at 100 mA; trr 5.0 ns max.
- Not given: leakage when hot as a limit (typical curves only), the forward drop's spread below its maximum.
"""
