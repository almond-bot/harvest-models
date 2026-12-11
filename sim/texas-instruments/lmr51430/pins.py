"""Texas Instruments LMR51430 (SOT-23-6 DDC): pin data.

Source: Texas Instruments SLUSEF4A, "LMR51430 SIMPLE SWITCHER Power Converter 4.5-V to 36-V, 3-A,
Synchronous Buck Converter in a SOT-23 Package", June 2022, revised November 2022. Transcribed for
harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, GND, IN, POWER_IN, PinSpec

DOC = "Texas Instruments SLUSEF4A (LMR51430), rev A, November 2022"

PINS = (
    PinSpec(
        "VIN",
        POWER_IN,
        op_min=4.5,
        op_max=36.0,
        abs_max=38.0,
        decap=4.7e-6,
        note="supply of the bias LDO and high-side FET, pin 3 (Table 6-1). Recommended 4.5 .. 36 V (7.3), abs max "
        "-0.3 .. 38 V (7.1). 4.7 uF or more of X5R/X7R ceramic recommended, plus 0.1 uF close to the pins "
        "(9.2.2.6). UVLO rising 3.89 typ / 4.5 max V, falling 3.35 min / 3.58 typ V (7.5)",
    ),
    PinSpec("GND", GND, note="power ground, source of the low-side FET, pin 1 (Table 6-1)"),
    PinSpec(
        "SW",
        ANALOG,
        abs_max=38.0,
        abs_min=-0.3,
        note="switch node to the inductor, pin 2 (Table 6-1). Abs max -0.3 .. 38 V DC, -3.0 V for < 20 ns (7.1)",
    ),
    PinSpec(
        "FB",
        ANALOG,
        abs_max=5.5,
        note="feedback, pin 4 (Table 6-1). Abs max -0.3 .. 5.5 V (7.1), recommended 0 .. 4.5 V (7.3). VREF "
        "0.591 / 0.6 / 0.609 V; leakage 0.8 / 50 nA at 1.2 V (7.5). Never short FB to ground in operation. RFBT "
        "10 k .. 100 k recommended, not above 1 Mohm (8.3.2)",
    ),
    PinSpec(
        "EN",
        IN,
        supply="VIN",
        abs_max="VIN+0.3",
        vih=1.36,
        vil=0.95,
        note="precision enable, pin 5 (Table 6-1): vih = VEN(R) max 1.36 V, vil = VEN(F) min 0.95 V (7.5; rising "
        "1.1 / 1.227 / 1.36 V, falling 0.95 / 1.08 / 1.22 V). Abs max VIN + 0.3 V (7.1), recommended 0 .. VIN "
        "(7.3 note 2). Do not float: no internal pull, a floating EN disables the part (Table 6-1). EN may be "
        "tied to VIN; do not apply EN with VIN at 0 V (8.3.3). Source current after the rising threshold "
        "10 typ / 200 max nA at 3 V",
    ),
    PinSpec(
        "CB",
        ANALOG,
        abs_max=43.5,
        note="bootstrap, pin 6 (Table 6-1). Abs max -0.3 .. 43.5 V to GND and -0.3 .. 5.5 V to SW (7.1). 100 nF, "
        ">= 16 V, X5R/X7R from CB to SW (8.3.5, 9.2.2.7)",
    ),
)

NOTES = """
All values from SLUSEF4A (Electrical Characteristics 7.5 over TJ = -40 .. 150 degC, VIN = 4.5 .. 36 V).

Orderable versions (Table 5, Device Comparison): LMR51430X = 500 kHz, PFM at light load;
LMR51430XF = 500 kHz, forced PWM; LMR51430Y = 1.1 MHz PFM; LMR51430YF = 1.1 MHz FPWM. All
adjustable. The suffix DDCR = SOT-23-6, reel.

- Reference 0.591 / 0.6 / 0.609 V. Soft start 3.2 / 4.0 / 5.4 ms (internal, fixed).
- fSW 450 / 500 / 560 kHz (X) and 0.95 / 1.1 / 1.25 MHz (Y).
- High-side peak limit 3.67 / 4.76 / 6.68 A; low-side valley limit 2.75 / 3.5 / 4.2 A; negative
  limit -1.6 A typ (FPWM only); zero-cross threshold 20 mA typ (PFM).
- Maximum output current with both limits: (ILS_LIMIT + ISC) / 2 (equation 8).
- Hiccup: FB below 40 % of VREF while in valley limit for 256 consecutive cycles, then off for
  135 ms typ (8.3.6); hiccup blanked for 33 ms typ after power-up (8.3.7). System
  characteristics: FB at 0.24 V trips hiccup (7.6).
- RDS(on) 0.12 ohm (high side), 0.07 ohm (low side) at 25 degC, typ only.
- tON(min) 70 ns, tON(max) 6.76 us, tOFF(min) 150 ns typ; DMAX 98 % (7.6); frequency fold-back
  down to about 133 kHz in dropout (8.3.4).
- Supply current 40 / 65 uA non-switching (PFM version only); shutdown 3 / 15 uA.
- PFM minimum peak current IPEAK_MIN 0.48 A typ (8.4.4).
- Table 9-1 (500 kHz): 3.3 V: 5.6 uH, 2 x 22 uF / 25 V; 5 V: 6.8 uH, 2 x 22 uF; 12 V: 12 uH, 3 x 22 uF.
  Table 9-2 (1.1 MHz): 3.3 V: 2.2 uH, 2 x 10 uF; 5 V: 3.3 uH, 2 x 10 uF; 12 V: 6.8 uH, 3 x 10 uF.
- Inductor ripple KIND 20 % .. 60 % of the maximum output current (9.2.2.4).
- No limits are given for the soft-start time beyond 3.2 .. 5.4 ms, for the hiccup times, or for the
  on-resistances; the model uses the typical values and says so.
"""
