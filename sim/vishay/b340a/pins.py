"""Vishay B340A (SMA, DO-214AC): 40 V, 3 A Schottky rectifier: pin data.

Source: Vishay General Semiconductor document 88896, "B330LA, B340A High Current Density Surface-Mount
Schottky Rectifier", revision 08-Mar-2021. Transcribed for harvest-models; the numbers are the data
sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "Vishay document 88896 (B330LA, B340A), revision 08-Mar-2021"

PINS = (
    PinSpec("A", ANALOG, note="anode. IF(AV) 3.0 A (figure 1 derating from TL about 115 degC), IFSM 65 A (8.3 ms half sine); "
            "VF 0.55 V max at 3.0 A, TJ 25 degC (maximum ratings, electrical characteristics)"),
    PinSpec("K", ANALOG, note="cathode (band). VRRM / VDC 40 V; IR 0.5 mA max at 40 V, TJ 25 degC (pulse < 40 ms); "
            "dV/dt 10 000 V/us (maximum ratings, electrical characteristics)"),
)

NOTES = """
All values from Vishay 88896, revision 08-Mar-2021, TA = 25 degC unless stated.

- Maximum: VRRM 40 V, VRMS 28 V, VDC 40 V; IF(AV) 3.0 A at TL (figure 1); IFSM 65 A; dV/dt 10 000 V/us;
  TJ, TSTG -65 .. +150 degC. RthJA 110 degC/W, RthJL 28 degC/W typical (aluminium substrate).
- Electrical: VF 0.55 V max at 3.0 A (TJ 25 degC, 300 us pulse); IR 0.5 mA max at rated VR, 25 degC.
- Typical curves, read by eye (not limits): figure 3 (25 degC) about 0.30 V at 0.1 A, 0.40 V at 1 A,
  0.46 V at 3 A; figure 4 about 10 uA at 75 % of VR (30 V) at 25 degC and about 5 mA at 125 degC;
  figure 5 about 550 pF at 1 V, 180 pF at 10 V, 90 pF at 40 V.
- Not given: a maximum VF at other currents or temperatures, a maximum IR when hot (figure 4 only).
"""
