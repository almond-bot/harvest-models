"""Littelfuse SMCJ30A (SMC, DO-214AB): 30 V stand-off, 1500 W unidirectional TVS: pin data.

Source: Littelfuse "Transient Voltage Suppression Diodes, Surface Mount - 1500W > SMCJ series" data sheet,
revised 11/20/15. Transcribed for harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "Littelfuse SMCJ series data sheet (SMCJ30A), revised 11/20/15"

PINS = (
    PinSpec(
        "K",
        ANALOG,
        note="cathode (band), the protected rail: VRWM 30 V, VBR 33.3 min / 36.8 max V at IT 1 mA, VC 48.4 V max at "
        "IPP 31.0 A (10/1000 us), IR 1 uA max at VRWM (electrical characteristics table, SMCJ30A row)",
    ),
    PinSpec(
        "A",
        ANALOG,
        note="anode, to ground. Forward: VF 3.5 V max at 100 A, single die (maximum ratings, note 4); IFSM 200 A "
        "(8.3 ms half sine)",
    ),
)

NOTES = """
All values from the Littelfuse SMCJ series data sheet, revised 11/20/15, TA = 25 degC.

- Maximum ratings: PPPM 1500 W (10/1000 us, figure 2, derated above TJ 25 degC per figure 3); PD 6.5 W
  on an infinite heat sink at TL = 50 degC; IFSM 200 A (8.3 ms, unidirectional only); VF 3.5 V max at
  100 A (single die); TJ -65 .. 150 degC; RthJL 15 degC/W, RthJA 75 degC/W.
- SMCJ30A: VRWM 30.0 V; VBR 33.30 / 36.80 V at IT 1 mA; VC 48.4 V at IPP 31.0 A; IR 1 uA at VR;
  marking GFK. Typical IR less than 1 uA when VBR min > 12 V (features).
- VBR temperature coefficient: about 0.1 %/degC typical (features); the table's per-part column is not
  given for this revision.
- Typical curves, read by eye (not limits): junction capacitance (figure 5) about 1.2 nF at VR and about
  3 nF at 0 V for a unidirectional part of 35 V breakdown; forward drop (figure 8, single die) about
  0.75 V at 1 A and 1.0 V at 10 A.
- Not given: a typical VBR, a minimum VC, the clamp voltage for an 8/20 us pulse.
"""
