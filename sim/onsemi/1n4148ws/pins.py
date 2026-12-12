"""onsemi 1N4148WS (SOD-323F): 75 V, 150 mA small-signal switching diode: pin data.

Source: onsemi 1N4148WS/D, "Small Signal Diodes 1N4148WS, 1N4448WS, 1N914BWS", Rev. 4, November 2024.
Transcribed for harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "onsemi 1N4148WS/D (1N4148WS, 1N4448WS, 1N914BWS), Rev. 4, November 2024"

PINS = (
    PinSpec("1|C|K", ANALOG, note="cathode, pin 1 (band; electrical symbol, page 1). VRRM 75 V, VRSM 100 V; BVR 75 V min at "
            "5 mA; IR 25 nA max at 20 V (absolute maximum ratings, electrical characteristics)"),
    PinSpec("2|A", ANALOG, note="anode, pin 2. IO 150 mA, IFRM 300 mA, IFSM 4 A (1 ms) / 1 A (1 s); VF 1 V max at 10 mA "
            "(1N4148WS); PD 200 mW, RthJA 500 degC/W (absolute maximum ratings, thermal characteristics)"),
)

NOTES = """
All values from 1N4148WS/D Rev. 4, TA = 25 degC.

- Absolute maximum: VRSM 100 V, VRRM 75 V, IFRM 300 mA, IO 150 mA, IFSM 1.0 A (1 s) / 4.0 A (1 ms),
  TJ +150 degC. PD 200 mW (TC = 25 degC), RthJA 500 degC/W on minimum pads.
- Electrical: BVR 100 V min at IR 100 mA and 75 V min at 5 mA (as printed); IR 25 nA
  max at 20 V; the row at 75 V prints "5 mA", which reads as 5 uA (the 1N4148 family's figure) and is
  not used; VF 1 V max at 10 mA for the 1N4148WS (the 0.62 .. 0.72 V at 5 mA row is for the 1N4448WS /
  1N914BWS); CO 4 pF max at 0 V; trr 4 ns max.
- Typical curves, read by eye (not limits): figure 2 at 25 degC about 0.50 V at 0.1 mA, 0.60 V at
  1 mA, 0.72 V at 10 mA, 0.93 V at 100 mA; figure 1 0.57 pF at 0 V, 0.46 pF at 14 V; figure 4 about
  8 nA at 20 V and 12 nA at 75 V (25 degC), about 20 uA at 150 degC.
"""
