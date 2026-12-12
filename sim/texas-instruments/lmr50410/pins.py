"""Texas Instruments LMR50410-Q1 (SOT-23-6 DBV): 4 V to 36 V, 1 A synchronous buck, 2.1 MHz: pin data.

Source: Texas Instruments SLUSDW4A, "LMR50410-Q1 SIMPLE SWITCHER 4-V to 36-V, 1-A Buck Converter in
SOT-23-6 Package", October 2019, revised November 2020. Transcribed for harvest-models; the numbers are
the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, GND, IN, POWER_IN, PinSpec

DOC = "Texas Instruments SLUSDW4A (LMR50410-Q1), rev A, November 2020"

PINS = (
    PinSpec(
        "VIN",
        POWER_IN,
        op_min=4.0,
        op_max=36.0,
        abs_max=38.0,
        decap=2.2e-6,
        note="input of the bias LDO and high-side FET, pin 5 (table 6-1). Recommended 4 .. 36 V (7.3), abs max -0.3 .. "
        "38 V (7.1). High-frequency input capacitor 2.2 uF or more, X5R/X7R (9.2.2.6). UVLO rising 3.55 / 3.75 / 4.0 V, "
        "falling 3.25 / 3.45 / 3.65 V (7.5)",
    ),
    PinSpec("GND", GND, note="power ground, source of the low-side FET, pin 2 (table 6-1)"),
    PinSpec(
        "SW",
        ANALOG,
        abs_max="VIN+0.3",
        abs_min=-0.3,
        note="switch node, pin 6 (table 6-1). Abs max -0.3 .. VIN + 0.3 V; -3.5 .. 38 V for less than 10 ns (7.1)",
    ),
    PinSpec(
        "FB",
        ANALOG,
        abs_max=5.5,
        note="feedback, pin 3 (table 6-1): a divider on the adjustable versions (VFB 0.99 / 1.0 / 1.01 V), the output "
        "itself on the fixed versions (Y3F 3.25 / 3.3 / 3.35 V, Y5F 4.925 / 5.0 / 5.075 V at VIN 12 V; 1.7 uA / 2.6 uA "
        "into FB) (7.5). Abs max -0.3 .. 5.5 V (7.1). Never short FB to ground in operation",
    ),
    PinSpec(
        "EN",
        IN,
        supply="VIN",
        abs_max="VIN+0.3",
        vih=1.36,
        vil=0.95,
        note="precision enable, pin 4 (table 6-1): rising 1.1 / 1.23 / 1.36 V, falling 0.95 / 1.1 / 1.22 V, hysteresis "
        "130 mV; leakage 10 / 200 nA at 3.3 V (7.5). Abs max VIN + 0.3 V (7.1); recommended 0 .. VIN (7.3). Do not "
        "float; may be tied to VIN",
    ),
    PinSpec(
        "CB",
        ANALOG,
        abs_max="SW+5.5",
        note="bootstrap, pin 1 (table 6-1): 100 nF, 16 V or more, X5R/X7R from CB to SW (8.3.5). CB to SW -0.3 .. 5.5 V (7.1)",
    ),
)

NOTES = """
All values from SLUSDW4A (7.5 over TJ = -40 .. 150 degC, VIN = 4 .. 36 V).

Orderable versions (5, device comparison): LMR50410YQDBVRQ1 2.1 MHz PFM adjustable;
LMR50410YFQDBVRQ1 2.1 MHz FPWM adjustable; LMR50410Y3FQDBVRQ1 2.1 MHz FPWM fixed 3.3 V;
LMR50410Y5FQDBVRQ1 2.1 MHz FPWM fixed 5.0 V.

- Absolute maximum (7.1): VIN -0.3 .. 38 V; EN -0.3 .. VIN + 0.3 V; FB -0.3 .. 5.5 V; SW -0.3 .. VIN +
  0.3 V (-3.5 .. 38 V < 10 ns); CB to SW -0.3 .. 5.5 V; TJ -40 .. 150 degC.
- Recommended (7.3): VIN 4 .. 36 V; EN 0 .. VIN; VOUT 1 .. 28 V (up to 90 % of VIN); IOUT 0 .. 1 A.
- 7.5: VIN UVLO 3.55 / 3.75 / 4.0 V rising, 3.25 / 3.45 / 3.65 V falling; IQ 80 / 120 uA (PFM only);
  ISD 3 / 10 uA; EN 1.1 / 1.23 / 1.36 V rising, 0.95 / 1.1 / 1.22 V falling; VFB 0.99 / 1.0 / 1.01 V;
  VOUT 3.25 / 3.3 / 3.35 V (Y3F) and 4.925 / 5.0 / 5.075 V (Y5F), stated at VIN = 12 V; ISC (high-side
  peak) 1.25 / 1.6 / 1.9 A; ILS (low-side valley) 0.9 / 1.1 / 1.3 A; IL-NEG -0.6 A typ (FPWM); RDS(on)
  450 / 240 mohm typ (25 degC, VIN 12 V); TSD 170 / 158 degC.
- 7.6: tON(min) 60 ns, tOFF(min) 110 ns, tON(max) 7.5 us, tSS 1.8 ms, tHC 135 ms (typical only).
- 7.7: fSW 1.8 / 2.1 / 2.4 MHz.
- 7.8 (system, not production tested): output regulation -1.5 % .. +1.5 % FPWM (adjustable); DMAX 98 %.
- 8.3.6: hiccup after 256 cycles in valley limit with FB below 40 % of VREF, off 135 ms;
  IOUT(max) = (ILS + ISC) / 2 (equation 6).
- 9.2.2: table 9-1 at 2.1 MHz: 3.3 V: 3.3 uH, 10 uF / 10 V; 5 V: 4.7 uH, 10 uF / 10 V; 12 V: 10 uH,
  22 uF / 25 V. KIND 0.2 .. 0.6. Input 2.2 uF or more plus a high-frequency capacitor. CB 0.1 uF.
- Not given: limits on the soft-start, hiccup, on-time and on-resistance figures (typical only); the
  fixed versions' output accuracy over the input range (stated at 12 V only).
"""
