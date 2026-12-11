"""Texas Instruments DRV8245-Q1, SPI (S) variant, VQFN-HR (RXZ): pin data.

Source: Texas Instruments SLVSFJ1E, "DRV8245-Q1 Automotive H-Bridge Driver with Integrated Current
Sense and Diagnostics", November 2021, revised June 2026. Transcribed for harvest-models; the numbers
are the data sheet's, the text is ours. Logic thresholds and pulls are from 6.5 Electrical
Characteristics (Logic I/Os, SPI I/Os).
"""

from circuit_synth.boardsim.parts.base import ANALOG, GND, IN, OD, OUT, POWER_IN, PinSpec

DOC = "Texas Instruments SLVSFJ1E (DRV8245-Q1), rev E, June 2026"

_LOGIC = "Abs -0.3 .. 5.75 V (6.1), recommended 0 .. 5.5 V (6.3)"

PINS = (
    PinSpec(
        "VM",
        POWER_IN,
        op_min=4.5,
        op_max=35.0,
        abs_max=40.0,
        decap=100e-9,
        note="motor supply. Recommended 4.5 .. 35 V (6.3), abs -0.3 .. 40 V (6.1). 0.1 uF low-ESR ceramic plus a "
        "local bulk capacitor of 10 uF or more (table 7-2). Over-voltage shutdown rising 33.6 .. 37 V (default "
        "VMOV_SEL), under-voltage falling 4.2 .. 4.5 V; POR rising 3.9 V max, falling 3.6 V max (6.5.11)",
    ),
    PinSpec("GND", GND, note="device ground"),
    PinSpec(
        "OUT[12]",
        ANALOG,
        supply="VM",
        abs_max="VM+0.9",
        abs_min=-0.9,
        note="half-bridge outputs. Abs -0.9 .. VM + 0.9 V (6.1). RON high side 15.6 / low side 15.2 mohm typ at "
        "25 degC, 30.4 mohm max at 150 degC (VQFN-HR, 6.5). OCP 32 .. 64 A (default), TSD 155 / 170 / 185 degC",
    ),
    PinSpec(
        "nSLEEP",
        IN,
        abs_max=40.0,
        vih=1.55,
        vil=0.65,
        pull="down:100k",
        tolerant_off=True,
        note="sleep (low) / awake (high); also the SPI I/O supply for SDO. VIL 0.65 V max, VIH 1.55 V min, pull-down "
        "100 .. 400 kohm (6.5, 'down:100k' is the strongest). Abs -0.3 .. 40 V (6.1). Wake-up to ready 1 ms max",
    ),
    PinSpec(
        "DRVOFF",
        IN,
        abs_max=40.0,
        vih=1.5,
        vil=0.7,
        tolerant_off=True,
        note="high = outputs off. VIL 0.7 V max, VIH 1.5 V min (6.5). Internal pull-up to the internal VDD, "
        "200 .. 550 kohm (6.5): an open DRVOFF keeps the bridge off. The internal VDD level is not stated, so no "
        "pull is entered here. Abs -0.3 .. 40 V (6.1)",
    ),
    PinSpec(
        "EN/IN1",
        IN,
        abs_max=5.75,
        vih=1.5,
        vil=0.7,
        pull="down:200k",
        tolerant_off=True,
        note=f"EN (PH/EN mode) or IN1 (PWM mode). VIL 0.7 V max, VIH 1.5 V min, pull-down 200 .. 500 kohm (6.5). "
        f"{_LOGIC}. PWM up to 25 kHz (6.3)",
    ),
    PinSpec(
        "PH/IN2",
        IN,
        abs_max=5.75,
        vih=1.5,
        vil=0.7,
        pull="down:200k",
        tolerant_off=True,
        note=f"PH or IN2. VIL 0.7 V max, VIH 1.5 V min, pull-down 200 .. 500 kohm (6.5). {_LOGIC}",
    ),
    PinSpec(
        "nFAULT",
        OD,
        abs_max=5.75,
        vol=0.3,
        iol=5e-3,
        tolerant_off=True,
        note=f"open-drain fault output, low on a fault. Sinks 5 mA min at 0.3 V (6.5). {_LOGIC}. Pull-up 1 .. 10 kohm "
        "to the controller supply typical (table 7-2)",
    ),
    PinSpec(
        "IPROPI",
        ANALOG,
        abs_max=5.75,
        note="current-sense output: high-side current / AIPROPI (6400 A/A on VQFN-HR) into a resistor to ground, "
        "500 .. 5000 ohm typical (table 7-2); internal clamp 4.5 .. 5.5 V (6.5.8). Optional 10 .. 100 nF. Abs -0.3 .. "
        "5.75 V (6.1), recommended 0 .. 5.5 V (6.3)",
    ),
    PinSpec(
        "nSCS",
        IN,
        abs_max=5.75,
        vih=1.5,
        vil=0.7,
        pull="up:200k",
        tolerant_off=True,
        note="SPI chip select, active low. VIL 0.7 V max, VIH 1.5 V min, pull-up 200 .. 500 kohm (6.5; to the "
        "internal supply, level not stated). Abs -0.3 .. 5.75 V (6.1), recommended 0 .. nSLEEP + 0.5 V (6.3)",
    ),
    PinSpec(
        "SCLK",
        IN,
        abs_max=5.75,
        vih=1.5,
        vil=0.7,
        pull="down:150k",
        tolerant_off=True,
        note="SPI clock. VIL 0.7 V max, VIH 1.5 V min, pull-down 150 .. 500 kohm (6.5). Abs -0.3 .. 5.75 V (6.1)",
    ),
    PinSpec(
        "SDI",
        IN,
        abs_max=5.75,
        vih=1.5,
        vil=0.7,
        pull="down:150k",
        tolerant_off=True,
        note="SPI data in. VIL 0.7 V max, VIH 1.5 V min, pull-down 150 .. 500 kohm (6.5). Abs -0.3 .. 5.75 V (6.1)",
    ),
    PinSpec(
        "SDO",
        OUT,
        supply="nSLEEP",
        abs_max=5.75,
        voh="4.1 if nSLEEP >= 4.5 else 2.7",
        vol=0.4,
        iol=0.5e-3,
        note="SPI data out, push-pull on the nSLEEP level, high impedance while nSCS is high. VOL 0.4 V max at 0.5 mA; "
        "VOH 4.1 V min with nSLEEP at 5 V, 2.7 V min with nSLEEP at 3.3 V (6.5). Abs -0.3 .. 5.75 V (6.1)",
    ),
)

NOTES = """
All values from SLVSFJ1E. Electrical characteristics 6.5 over TJ = -40 .. 150 degC, VM = 4.5 .. 35 V.

Orderable: DRV8245 + variant (H = hardware, S = SPI with VM-supplied logic, P = SPI with VDD pin)
+ Q + package (RXZ = VQFN-HR 16, PWP = HTSSOP 28) + R (reel) + Q1. DRV8245SQRXZRQ1 = SPI (S),
VQFN-HR.

- IPROPI: AIPROPI 6400 A/A (VQFN-HR), 6150 A/A (HTSSOP); error -5 .. +5 % for 2 .. 10.9 A, -20 ..
  +20 % for 0.5 .. 2 A, -50 .. +50 % for 0.2 .. 0.5 A; offset 15 uA max at no load; bandwidth
  400 kHz min; clamp 4.5 .. 5.5 V. Only high-side (VM to OUTx) current is reported (7.3.3.2).
- ITRIP levels on IPROPI: 1.18 / 1.41 / 1.65 / 1.98 / 2.31 / 2.64 / 2.97 V typ (each about
  -10 .. +10 %); off time 20 .. 50 us (SPI), 30 us (HW).
- OCP high and low side: 32 .. 64 A (default), 24 .. 49 A, 16 .. 34 A; deglitch 6 us typ default.
- VM OV rising 33.6 .. 37 V default (28 .. 31 V, 18 .. 21 V by SPI); UV falling 4.2 .. 4.5 V.
- Supply currents are not entered.
- DRVOFF's and nSCS's internal pull-ups go to an internal supply whose voltage is not stated.
"""
