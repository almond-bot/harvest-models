"""WIZnet W5500 (LQFP-48): hardwired TCP/IP Ethernet controller with 10/100 PHY, SPI: pin data.

Source: WIZnet "W5500 Datasheet", Version 1.1.0. Transcribed for harvest-models; the numbers are the data
sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, GND, IN, NC, OUT, POWER_IN, POWER_OUT, PinSpec

DOC = "WIZnet W5500 Datasheet, Version 1.1.0"

_IN = "VIH 2.0 V min, VIL 0.8 V max; Schmitt thresholds 1.53 .. 1.73 V rising, 0.95 .. 1.09 V falling; DC input voltage -0.5 .. 6 V abs, VIH up to 5.5 V (5.1, 5.3)"
_OUT = "VOL 0.4 V max at 8 mA, VOH 2.4 V min at 8 mA; IOL 8.6 / 13.9 / 18.9 mA at 0.4 V; DC output voltage -0.5 .. 4.6 V abs (5.1, 5.3)"

PINS = (
    PinSpec("VDD", POWER_IN, op_min=2.97, op_max=3.63, abs_max=4.6,
            note="digital 3.3 V supply, pin 28 (table 2). VDD 2.97 / 3.3 / 3.63 V (5.3); -0.5 .. 4.6 V abs (5.1). "
            "IDD1 132 mA typ at 100M transmitting, 13 mA in power down (5.3, 5.4)"),
    PinSpec("AVDD", POWER_IN, op_min=2.97, op_max=3.63, abs_max=4.6,
            note="analog 3.3 V supply, pins 4, 8, 11, 15, 17, 21 (table 2). Same range as VDD (5.3: 'Apply VDD, AVDD')"),
    PinSpec("GND|AGND", GND, note="digital ground pin 29, analog ground pins 3, 9, 14, 16, 19, 48 (table 2)"),
    PinSpec("SCSn|SCSN", IN, supply="VDD", abs_max=6.0, vih=2.0, vil=0.8, pull="up:77k", tolerant_off=False,
            note=f"SPI chip select, active low, pin 32; internal pull-up 50 / 77 / 112 kohm (table 2, 5.3). {_IN}"),
    PinSpec("SCLK|MOSI", IN, supply="VDD", abs_max=6.0, vih=2.0, vil=0.8, note=f"SPI clock / data in, pins 33 and 35. {_IN}"),
    PinSpec("RSTn|RSTN", IN, supply="VDD", abs_max=6.0, vih=2.0, vil=0.8, pull="up:77k",
            note=f"reset, active low, pin 37: hold low at least 500 us (TRC, 5.5.1); PLL locked 1 ms after (TPL); internal "
            f"pull-up 50 / 77 / 112 kohm. {_IN}"),
    PinSpec("PMODE[0-2]", IN, supply="VDD", abs_max=6.0, vih=2.0, vil=0.8, pull="up:77k",
            note=f"PHY mode straps, pins 43 .. 45, internal pull-up 50 / 77 / 112 kohm; 111 = all capable, auto-negotiation "
            f"(table 2). {_IN}"),
    PinSpec("RSVD", IN, supply="VDD", abs_max=6.0, pull="down:85k",
            note="reserved, pins 23 and 38 .. 42: pin 23 'must be tied to GND'; 38 .. 42 have pull-downs 48 / 85 / 174 kohm "
            "(table 2, 5.3)"),
    PinSpec("MISO", OUT, supply="VDD", abs_max=4.6, voh=2.4, vol=0.4, iol=8e-3,
            note=f"SPI data out, pin 34, high impedance while SCSn is high (table 2). {_OUT}"),
    PinSpec("INTn|INTN", OUT, supply="VDD", abs_max=4.6, voh=2.4, vol=0.4, iol=8e-3,
            note=f"interrupt, active low, pin 36 (table 2: an output, not open-drain). {_OUT}"),
    PinSpec("SPDLED|LINKLED|DUPLED|ACTLED", OUT, supply="VDD", abs_max=4.6, voh=2.4, vol=0.4, iol=8e-3,
            note=f"status LEDs, active low, pins 24 .. 27 (table 2). {_OUT}"),
    PinSpec("TX[PN]|RX[PN]", ANALOG, abs_max=4.6, note="PHY transmit pair pins 1, 2 and receive pair pins 5, 6 (table 2); "
            "the reference circuit biases TX through 49.9 ohm to AVDD (figure 4 / reference schematics)"),
    PinSpec("EXRES1", ANALOG, abs_max=4.6, note="external reference resistor, pin 10: 12.4 kohm 1 % to AGND (table 2, figure 2)"),
    PinSpec("TOCAP", ANALOG, abs_max=4.6, note="external reference capacitor, pin 20: 4.7 uF, short trace (table 2)"),
    PinSpec("1V2O", POWER_OUT, abs_max=4.6, note="1.2 V internal regulator output, pin 22: 10 nF to ground (table 2)"),
    PinSpec("VBG", ANALOG, abs_max=4.6, note="band gap output, pin 18, about 1.2 V at 25 degC: must be left floating (table 2)"),
    PinSpec("XI/CLKIN|XI", ANALOG, abs_max=4.6, note="25 MHz crystal in or 3.3 V clock in, pin 30 (table 2). Crystal: 25 MHz "
            "+/-30 ppm, CL 18 pF, C0 7 pF max, drive 59.12 uW (5.5.3)"),
    PinSpec("XO", ANALOG, abs_max=4.6, note="crystal out, pin 31; float with an external clock (table 2)"),
    PinSpec("DNC|NC", NC, note="do not connect (pin 7) and no connect (12, 13, 46, 47) (table 2)"),
)

NOTES = """
All values from the W5500 Datasheet Version 1.1.0 (5.3 over Ta = -40 .. 85 degC).

- Absolute maximum (5.1): VDD -0.5 .. 4.6 V; DC input voltage -0.5 .. 6 V; DC output voltage
  -0.5 .. 4.6 V; DC input current 5 mA; Top -40 .. 85 degC; TJ 125 degC.
- DC (5.3): VDD/AVDD 2.97 / 3.3 / 3.63 V; VIH 2.0 .. 5.5 V; VIL -0.3 .. 0.8 V; Schmitt VT+ 1.53 / 1.64 /
  1.73 V, VT- 0.95 / 1.02 / 1.09 V; IL 1 uA; RPU 50 / 77 / 112 kohm (SCSn, RSTn, PMODE[2:0]); RPD 48 /
  85 / 174 kohm (RSVD pins 23, 38 .. 42); VOL 0.4 V at 8 mA; VOH 2.4 V at 8 mA.
- Power (5.4, typical at 3.3 V): 100M link 128 mA, 10M link 75 mA, unlinked 65 mA, 100M transmitting
  132 mA, 10M transmitting 79 mA, power down 13 mA. No maximum is given.
- Timing (5.5): reset low at least 500 us; PLL lock within 1 ms of reset; regulator wake-up 10 us.
- Crystal (5.5.3): 25 MHz, +/-30 ppm at 25 degC, C0 7 pF max, drive level 59.12 uW, CL 18 pF.
- Not given: decoupling capacitance per supply pin (only the reference schematics show 0.1 uF per pin),
  power-up sequencing between VDD and AVDD, an input leakage of the analog pins.
"""
