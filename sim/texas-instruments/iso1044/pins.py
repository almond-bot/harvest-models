"""Texas Instruments ISO1044 / ISO1044B (SOIC-8 D): pin data.

Source: Texas Instruments SLLSFB0A, "ISO1044 Isolated CAN FD Transceiver", March 2020, revised July
2020. Transcribed for harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import GND, IN, IO, OUT, POWER_IN, PinSpec

DOC = "Texas Instruments SLLSFB0A (ISO1044), rev A, July 2020"

PINS = (
    PinSpec(
        "VCC1",
        POWER_IN,
        op_min=1.71,
        op_max=5.5,
        abs_max=6.0,
        decap=100e-9,
        note="logic-side supply, pin 1. Recommended 1.71 .. 1.89 V or 2.25 .. 5.5 V (6.3; the range between is not "
        "covered), abs -0.5 .. 6 V (6.1). UV rising 1.7 V max, falling 1.0 V min (6.5). 0.1 uF bypass "
        "(section 10). ICC1 2.4 / 3.5 mA dominant, 1.3 / 2.1 mA recessive (2.25 .. 5.5 V)",
    ),
    PinSpec(
        "TXD",
        IN,
        supply="VCC1",
        abs_max="min(6, VCC1+0.5)",
        vih="0.7*VCC1",
        vil="0.3*VCC1",
        cin=2e-12,
        note="transmit data, pin 2: low = dominant. VIH 0.7 x VCC1 min, VIL 0.3 x VCC1 max, IIL -20 uA min at 0 V, "
        "CI 2 pF (6.5). Abs -0.5 .. VCC1 + 0.5 V, 6 V max (6.1 note 3). Internal pull-up, value not given; "
        "'should not be relied upon by design' (8.3.3.4), so no pull is entered here. TXD dominant time-out "
        "1.2 / 3.8 ms",
    ),
    PinSpec(
        "RXD",
        OUT,
        supply="VCC1",
        abs_max="min(6, VCC1+0.5)",
        voh="VCC1-0.4 if VCC1 >= 4.5 else (VCC1-0.2 if VCC1 >= 3.0 else VCC1-0.1)",
        vol="0.4 if VCC1 >= 4.5 else (0.2 if VCC1 >= 3.0 else 0.1)",
        iol=2e-3,
        note="receive data, pin 3: low = dominant. VOH VCC1 - 0.4 / - 0.2 / - 0.1 V and VOL 0.4 / 0.2 / 0.1 V max at "
        "4 / 2 / 1 mA for VCC1 4.5 .. 5.5 / 3.0 .. 3.6 / below 2.75 V (6.5, 6.3 IOH/IOL). Output current "
        "abs +/-15 mA (6.1)",
    ),
    PinSpec("GND1", GND, note="logic-side ground, pin 4"),
    PinSpec(
        "CANL",
        IO,
        abs_max=58.0,
        abs_min=-58.0,
        cin=20e-12,
        note="CAN low, pin 5. Abs -58 .. 58 V, differential +/-45 V (6.1). Common mode -12 .. 12 V; input "
        "resistance 20 .. 45 kohm, differential 40 .. 90 kohm; 20 pF typ to ground (6.5). Off leakage 5 uA max",
    ),
    PinSpec(
        "CANH",
        IO,
        abs_max=58.0,
        abs_min=-58.0,
        cin=20e-12,
        note="CAN high, pin 6. As CANL (6.1, 6.5)",
    ),
    PinSpec("GND2", GND, note="bus-side ground, pin 7; on its own isolated ground when the part isolates"),
    PinSpec(
        "VCC2",
        POWER_IN,
        op_min=4.5,
        op_max=5.5,
        abs_max=6.0,
        note="bus-side supply, pin 8. Recommended 4.5 .. 5.5 V (6.3), abs -0.5 .. 6 V (6.1). UV rising 4.2 / 4.45 V, "
        "falling 3.8 / 4.0 / 4.25 V (6.5). 0.1 uF plus 4.7 uF bulk (section 10); the model checks them against GND2 "
        "(no decap here: the generic decoupling check counts only capacitors to GND). ICC2 52 / 70 mA dominant "
        "into 60 ohm, 5.9 / 9 mA recessive",
    ),
)

NOTES = """
All values from SLLSFB0A, 6.5 Electrical Characteristics: typ at VCC1 = 3.3 V, VCC2 = 5 V; min/max
over the recommended operating conditions.

- Loop delay TXD to RXD 150 typ / 199 max ns (1.71 .. 1.89 V), 175 / 212 ns (2.25 .. 5.5 V).
- Isolation: VIOWM 637 VDC, VIORM 637 VPK, VIOTM 4242 VPK (6.6).
- Bus: driver dominant and receiver thresholds per ISO 11898-2; not entered in the pin data.
- The TXD pull-up value is not stated anywhere in the data sheet.
"""
