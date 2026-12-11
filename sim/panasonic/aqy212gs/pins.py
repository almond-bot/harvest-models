"""Panasonic PhotoMOS AQY212GS / AQY212GSX (GU SOP4, 1 Form A, 60 V, 1.0 A): pin data.

Source: Panasonic Industry catalog ASCTB133E 202601 (2026.1), "PhotoMOS GU SOP4 1 Form A (40 V, 60 V)
(1.0 to 1.8 A)". Transcribed for harvest-models; the numbers are the catalog's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, PinSpec

DOC = "Panasonic ASCTB133E 202601 (PhotoMOS GU SOP4 1 Form A, AQY212GS), January 2026"

PINS = (
    PinSpec(
        "1",
        ANALOG,
        note="LED anode (schematic, page 1). IF 50 mA abs, 5 .. 30 mA recommended; peak 1 A at 100 Hz, 0.1 % duty; input "
        "dissipation 75 mW (absolute maximum ratings, recommended operating conditions). VF 1.14 V typ at 5 mA, 1.32 typ / "
        "1.5 max V at 50 mA. IFon 1.1 typ / 3 max mA, IFoff 0.3 min / 1.0 typ mA (IL = 100 mA)",
    ),
    PinSpec("2", ANALOG, note="LED cathode (page 1). LED reverse voltage 5 V max (absolute maximum ratings)"),
    PinSpec(
        "[34]",
        ANALOG,
        note="MOSFET output, either polarity (AC/DC), pins 3 and 4. Load voltage 60 V peak abs, 48 V recommended; continuous "
        "load current 1.0 A (peak AC and DC), 3 A for 100 ms one shot; output dissipation 400 mW. Ron 0.34 typ / 0.7 max "
        "ohm at IF 5 mA; off-state leakage 1 uA max at 60 V. Isolation 1500 V rms",
    ),
)

NOTES = """
All values from ASCTB133E 202601, AQY212GS column, ambient 25 degC.

- Absolute maximum: IF 50 mA, VR 5 V, IFP 1 A (100 Hz, 0.1 % duty), Pin 75 mW; VL 60 V (peak AC);
  IL 1.0 A; Ipeak 3 A (100 ms, one shot, DC); Pout 400 mW; PT 450 mW; Viso 1500 V rms; Topr
  -40 .. +85 degC; Tstg -40 .. +100 degC; Tj 125 degC.
- Electrical: IFon 1.1 mA typ, 3 mA max; IFoff 0.3 mA min, 1.0 mA typ (IL = 100 mA); VF 1.32 V typ
  (1.14 V at 5 mA), 1.5 V max at 50 mA; Ron 0.34 typ / 0.7 max ohm (IF 5 mA, IL max, within 1 s);
  leakage 1 uA max; Ton 1.3 / 5.0 ms and Toff 0.1 / 0.5 ms (IF 5 mA, IL 100 mA, VL 10 V); Ciso
  0.8 / 1.5 pF; Riso 1000 Mohm min; max operating frequency 5 cps.
- Recommended: IF 5 .. 30 mA; VL <= 48 V; IL <= 1.0 A.
- Not given: a minimum IFon, a maximum IFoff, a minimum VF at 50 mA, minimum switching times.
- Ton / Toff are measured 10 % / 90 % of the output (catalog figure); the SPICE model uses them as
  delays.
"""
