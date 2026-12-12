"""Littelfuse SMBJ26A (SMB, DO-214AA): 26 V stand-off, 600 W unidirectional TVS: pin data.

Source: Littelfuse "TVS Diodes, Surface Mount - 600 W > SMBJ series" data sheet, revised JC.07/04/25 v4.
Transcribed for harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "Littelfuse SMBJ series data sheet (SMBJ26A), revised JC.07/04/25 v4"

PINS = (
    PinSpec(
        "K",
        ANALOG,
        note="cathode (band), the protected rail: VRWM 26 V, VBR 28.90 min / 31.90 max V at IT 1 mA, VC 42.1 V max at "
        "IPP 14.3 A (10/1000 us), IR 1 uA max at VRWM, VBR tempco 0.093 %/degC max (electrical characteristics, SMBJ26A)",
    ),
    PinSpec(
        "A",
        ANALOG,
        note="anode, to ground. Forward: VF 3.5 V max at 50 A, single die (maximum ratings, note 4); IFSM 100 A "
        "(8.3 ms half sine)",
    ),
)

NOTES = """
All values from the Littelfuse SMBJ series data sheet, revised JC.07/04/25 v4, TA = 25 degC.

- Maximum ratings: PPPM 600 W (10/1000 us, single die; 800 W stacked die); PD 5.0 W on an infinite heat
  sink at TL = 50 degC; IFSM 100 A (8.3 ms, unidirectional only); VF 3.5 V max at 50 A (single die);
  TJ -65 .. 150 degC; RthJL 20 degC/W, RthJA 100 degC/W.
- SMBJ26A: VRWM 26.0 V; VBR 28.90 / 31.90 V at IT 1 mA; VC 42.1 V at IPP 14.3 A; IR 1 uA at VR;
  VBR temperature coefficient 0.093 %/degC max; marking ME.
- Typical curves, read by eye (not limits): junction capacitance (figure 5) about 1.5 nF at 0 V and
  0.5 nF at VR for a unidirectional part of 30 V breakdown; forward drop (figure 7, single die) about
  0.75 V at 1 A and 0.95 V at 10 A.
- Not given: a typical VBR, a minimum VC, an 8/20 us clamp voltage.
"""
