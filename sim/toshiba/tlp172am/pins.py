"""Toshiba TLP172AM (4-pin SO6): 60 V, 0.5 A normally-open photorelay: pin data.

Source: Toshiba TLP172AM data sheet, Rev. 11.0.A, 2026-04-07. Transcribed for harvest-models; the numbers
are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "Toshiba TLP172AM data sheet, Rev. 11.0.A, 2026-04-07"

PINS = (
    PinSpec(
        "1",
        ANALOG,
        note="LED anode (4. pin assignment). IF 30 mA abs (derated -0.3 mA/degC above 25 degC), 5 / 7.5 / 25 mA recommended; "
        "IFP 1 A (100 us, 100 pps); PD 50 mW (6. absolute maximum ratings, 7. recommended operating conditions). VF 1.1 / "
        "1.27 / 1.4 V at 10 mA (10. electrical characteristics). IFT 1 typ / 3 max mA, IFC 0.1 min / 0.5 typ mA (11.)",
    ),
    PinSpec("3", ANALOG, note="LED cathode. VR 6 V abs; IR 10 uA max at 5 V (6., 10.)"),
    PinSpec(
        "4|6",
        ANALOG,
        note="photo-MOSFET drains, the switch, either polarity (4. pin assignment). VOFF 60 V abs, VDD 48 V recommended; ION "
        "500 mA (derated -5 mA/degC above 25 degC), IONP 1.5 A (100 ms, 1/10 duty); PO 300 mW (6., 7.). RON 1 typ / 2 max "
        "ohm at 500 mA, IF 5 mA (11.); IOFF 1 uA max at 60 V; COFF 20 pF typ (10.)",
    ),
)

NOTES = """
All values from the Toshiba TLP172AM data sheet, Rev. 11.0.A (2026-04-07), Ta = 25 degC.

- Absolute maximum: IF 30 mA (-0.3 mA/degC above 25 degC), IFP 1 A, VR 6 V, PD 50 mW; VOFF 60 V;
  ION 500 mA (-5.0 mA/degC above 25 degC), IONP 1.5 A (100 ms, duty 1/10), PO 300 mW; Tj 125 degC;
  Topr -40 .. 110 degC; BVS 3750 Vrms. (UL 508 ratings, section 8/9: Tj 105 degC, Topr -40 .. 85 degC,
  IF 19.5 mA and ION 325 mA recommended at 60 degC.)
- Recommended: VDD <= 48 V; IF 5 / 7.5 / 25 mA; ION <= 500 mA; Topr -40 .. 100 degC.
- Electrical: VF 1.1 / 1.27 / 1.4 V at IF 10 mA; IR 10 uA max at 5 V; Ct 30 pF; IOFF 0.1 nA typ / 1 uA
  max at 60 V; COFF 20 pF.
- Coupled: IFT 1 typ / 3 max mA (ION 500 mA); IFC 0.1 min / 0.5 typ mA (IOFF 100 uA); RON 1 typ / 2 max
  ohm (ION 500 mA, IF 5 mA).
- Switching (RL 200 ohm, VDD 20 V, IF 5 mA): tON 0.6 typ / 2 max ms; tOFF 0.1 typ / 0.5 max ms.
- Not given: a minimum IFT, a maximum IFC, a VF at other currents (figure 14.1.3 is typical), minimum
  switching times.
"""
