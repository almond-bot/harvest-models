"""Texas Instruments TLV755P (fixed-output versions, SOT-23-5 DBV): pin data.

Source: Texas Instruments SBVS320D, "TLV755P 500mA, Low-IQ, Small-Size, Low-Dropout Regulator",
November 2017, revised September 2024. Transcribed for harvest-models from the data sheet; the
numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import GND, IN, NC, POWER_IN, POWER_OUT, PinSpec

DOC = "Texas Instruments SBVS320D (TLV755P), rev D, September 2024"

PINS = (
    PinSpec(
        "IN",
        POWER_IN,
        op_min=1.45,
        op_max=5.5,
        abs_max=6.0,
        decap=1e-6,
        note="input, pin 1 of the DBV package (Table 4-1). Recommended 1.45 .. 5.5 V (5.3), abs max -0.3 .. 6.0 V "
        "(5.1). A 1 uF or larger capacitor from IN to ground is required (Table 4-1, 5.3 CIN 1 uF min); the "
        "effective capacitance must stay above 0.47 uF (Table 4-1 note 1). UVLO rising 1.21 / 1.3 / 1.44 V, "
        "hysteresis 40 mV typ (5.5)",
    ),
    PinSpec(
        "OUT",
        POWER_OUT,
        supply="IN",
        abs_max="min(6.0, IN+0.3)",
        decap=1e-6,
        note="regulated output, pin 5 (Table 4-1). Abs max -0.3 V .. VIN + 0.3 V or 6.0 V, whichever is smaller "
        "(5.1 note 2). Output capacitor 1 .. 200 uF (5.3); effective capacitance above 0.47 uF (Table 4-1 "
        "note 1). Active pull-down 120 ohm typ while disabled (5.5, P versions)",
    ),
    PinSpec(
        "EN",
        IN,
        supply="IN",
        abs_max=6.0,
        vih=1.0,
        vil=0.3,
        tolerant_off=True,
        note="enable, high = on, pin 3 (Table 4-1). VHI 1.0 V min, VLO 0.3 V max (5.5); 0 .. 5.5 V recommended "
        "(5.3), abs max -0.3 .. 6.0 V independent of VIN (5.1), so EN may be tied to IN or driven while IN is "
        "off. IEN 10 nA typ at 5.5 V. The data sheet states no internal pull: EN must be driven or tied. "
        "Toggle frequency 10 kHz max (5.3)",
    ),
    PinSpec("GND", GND, note="ground, pin 2 (Table 4-1)"),
    PinSpec("N/?C", NC, note="no internal connection, pin 4 of the DBV package (Table 4-1)"),
)

NOTES = """
All values from SBVS320D; SOT-23-5 (DBV) pins per Figure 4-2: 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT.

Part number: TLV755 + output voltage (two digits = x.x V, three = x.xx V) + P (active output
discharge) + package. TLV75533PDBVR = 3.3 V, DBV (SOT-23-5), reel.

Electrical characteristics (5.5), TJ = -40 .. 125 degC unless noted
- Output accuracy, DBV / DRV: -1 .. +1 % at -40 .. 85 degC; -1.5 .. +1.5 % (VOUT >= 1 V) over the
  full -40 .. 125 degC range.
- Line regulation 2 mV typ; load regulation 0.060 V/A typ (DBV, 0.1 .. 500 mA).
- Ground current 25 uA typ (25 degC), 31 uA max at 25 degC, 33 uA max at 85 degC, 40 uA max at
  125 degC; shutdown 0.1 / 1 uA.
- Current limit 560 / 720 / 865 mA (1.5 V < VOUT <= 4.5 V, VOUT = 0.9 x nominal); short-circuit
  (foldback) 355 mA typ at VOUT = 0.
- Dropout at 500 mA, 3.3 V <= VOUT < 5.0 V: 150 mV typ, 215 mV max (-40 .. 85 degC, DBV),
  238 mV max (-40 .. 125 degC, DBV); the DYD package 238 / 258 mV max.
- Start-up time 550 us typ; thermal shutdown 165 degC, reset 155 degC.
- The data sheet gives no minimum for the ground current, start-up time or pull-down.
"""
