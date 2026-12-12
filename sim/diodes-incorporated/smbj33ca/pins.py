"""Diodes Incorporated SMBJ33CA-13-F (SMB, DO-214AA): 33 V stand-off, 600 W bidirectional TVS: pin data.

Source: Diodes Incorporated DS19002 Rev. 20 - 2, "SMBJ5.0(C)A - SMBJ200A, 600W surface mount transient
voltage suppressor", May 2017. Transcribed for harvest-models; the numbers are the data sheet's, the text
is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "Diodes Incorporated DS19002 Rev. 20 - 2 (SMBJ5.0(C)A - SMBJ200A), May 2017"

PINS = (
    PinSpec(
        "[12]|A|K",
        ANALOG,
        note="either terminal (bidirectional, no polarity). VRWM 33.0 V, VBR 36.70 min / 42.20 max V at IT 1.0 mA, "
        "IR 5.0 uA max at VRWM, VC 53.3 V max at IPP 11.3 A (electrical characteristics, SMBJ33(C)A row)",
    ),
)

NOTES = """
All values from DS19002 Rev. 20 - 2, TA = +25 degC.

- Maximum ratings: PPK 600 W (non-repetitive pulse, derated 4.8 W/degC above 25 degC); PM(AV) 5.0 W
  steady state at TL = +75 degC; TJ -55 .. +150 degC. IFSM 100 A and VF 3.5 V at 35 A are for
  unidirectional parts only (note 7).
- SMBJ33CA: VRWM 33.0 V; VBR 36.70 / 42.20 V at IT 1.0 mA (10 .. 15 ms pulse, note 9); IR 5.0 uA;
  VC 53.3 V at IPP 11.3 A; marking CM.
- The VBR range is wider than Littelfuse's SMBJ33CA (40.60 V max) and the leakage 5x higher.
- Not given here: junction capacitance as a number (figure 2 is a typical curve; the model uses the
  Littelfuse figure's 0.5 nF at 0 V as an ESTIMATE), a VBR temperature coefficient.
"""
