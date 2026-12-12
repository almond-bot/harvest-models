"""Littelfuse SMBJ33CA (SMB, DO-214AA): 33 V stand-off, 600 W bidirectional TVS: pin data.

Source: Littelfuse "TVS Diodes, Surface Mount - 600 W > SMBJ series" data sheet, revised JC.07/04/25 v4.
Transcribed for harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "Littelfuse SMBJ series data sheet (SMBJ33CA), revised JC.07/04/25 v4"

PINS = (
    PinSpec(
        "[12]|A|K",
        ANALOG,
        note="either terminal (bidirectional, no polarity). VRWM 33 V, VBR 36.70 min / 40.60 max V at IT 1 mA, VC 53.3 V "
        "max at IPP 11.3 A (10/1000 us), IR 1 uA max at VRWM, VBR tempco 0.097 %/degC max (electrical "
        "characteristics, SMBJ33A / SMBJ33CA row)",
    ),
)

NOTES = """
All values from the Littelfuse SMBJ series data sheet, revised JC.07/04/25 v4, TA = 25 degC.

- Maximum ratings: PPPM 600 W (10/1000 us, single die); PD 5.0 W on an infinite heat sink at TL =
  50 degC; TJ -65 .. 150 degC; RthJL 20 degC/W, RthJA 100 degC/W. IFSM and VF apply to unidirectional
  parts only.
- SMBJ33CA: VRWM 33.0 V; VBR 36.70 / 40.60 V at IT 1 mA; VC 53.3 V at IPP 11.3 A; IR 1 uA at VR (the
  limit doubles only for bidirectional parts of 10 V and less); VBR tempco 0.097 %/degC; marking CM.
- Typical curve, read by eye: junction capacitance (figure 5) about 0.5 nF at 0 V for a bidirectional
  part of 38 V breakdown.
- The Diodes Incorporated SMBJ33CA-13-F is a different data sheet with a wider VBR (up to 42.20 V) and
  5 uA leakage: sim/diodes-incorporated/smbj33ca.
"""
