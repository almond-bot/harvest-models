"""Raspberry Pi RP2354A (RP2350 with 2 MB stacked flash, QFN-60): pin data.

Source: Raspberry Pi "RP2350 Datasheet", build-version d126e9e-clean, build-date 2025-07-29
(chapter 14.8 pinout, tables 1426 .. 1432; 14.9 electrical specifications, tables 1433 .. 1442;
chapter 6 power). The RP2354 is an RP2350 with flash in the package; the data sheet covers both.
Transcribed for harvest-models; the numbers are the data sheet's, the text is ours.
"""

from circuit_synth.boardsim.parts.base import ANALOG, GND, IN, IO, POWER_IN, PinSpec

DOC = "Raspberry Pi RP2350 Datasheet (RP2350 / RP2354), build d126e9e, 2025-07-29"

# Table 1436 (standard and FT digital IO): thresholds by IOVDD range
_VIH = "2.0 if {s} >= 2.97 else (1.7 if {s} >= 2.25 else 0.65*{s})"
_VIL = "0.8 if {s} >= 2.97 else (0.7 if {s} >= 2.25 else 0.35*{s})"
_VOH = "2.62 if {s} >= 2.97 else (1.78 if {s} >= 2.25 else 1.24)"
_VOL = "0.5 if {s} >= 2.97 else (0.4 if {s} >= 2.25 else 0.3)"
# Table 1433: FT pins 5.5 V at IOVDD 3.3 V, 4.2 V at 2.5 V, 3.63 V at 1.8 V or unpowered
_FT = "5.5 if IOVDD >= 2.97 else (4.2 if IOVDD >= 2.25 else 3.63)"
_LEVELS = "VIH / VIL / VOH / VOL by IOVDD: 2.0 / 0.8 / 2.62 / 0.5 V at 3.3 V, 1.7 / 0.7 / 1.78 / 0.4 V at 2.5 V, " \
          "0.65 / 0.35 x IOVDD / 1.24 / 0.3 V at 1.8 V; VOH / VOL at the selected 2 / 4 / 8 / 12 mA drive (table 1436)"


def _io(name: str, supply: str, abs_max: str, note: str, kind: str = IO, **kw) -> PinSpec:
    return PinSpec(name, kind, supply=supply, abs_max=abs_max, vih=_VIH.format(s=supply), vil=_VIL.format(s=supply),
                   voh=_VOH.format(s=supply), vol=_VOL.format(s=supply), iol=4e-3, note=note, **kw)


PINS = (
    _io(
        r"GPIO([0-9]|1[0-9]|2[0-5])",
        "IOVDD",
        _FT,
        "GPIO0 .. GPIO25, 5 V tolerant (FT) digital IO on IOVDD (table 1427). Abs max 5.5 V with IOVDD at 3.3 V, 4.2 V "
        f"at 2.5 V, 3.63 V at 1.8 V or unpowered (table 1433). {_LEVELS}. Programmable pulls RPU 32 .. 86 kohm, RPD "
        "36 .. 113 kohm at 3.3 V (table 1436); set by firmware, so none is entered. iol: the 4 mA default drive",
    ),
    _io(
        r"GPIO(2[6-9])(_ADC[0-3])?",
        "IOVDD",
        "IOVDD+0.5",
        "GPIO26 .. GPIO29 / ADC0 .. ADC3: standard (not 5 V tolerant) digital IO on IOVDD with ADC input (table 1427). "
        f"Abs max IOVDD + 0.5 V (table 1433). {_LEVELS}. ADC input range 0 .. ADC_AVDD, input impedance 100 kohm min "
        "(table 1438)",
    ),
    _io(
        r"QSPI_(SS|SCLK|SD[0-3])",
        "QSPI_IOVDD",
        "QSPI_IOVDD+0.5",
        "QSPI pins, standard IO on QSPI_IOVDD (table 1428); wired to the internal flash in the RP2354. Reset state: SS, SD2, "
        "SD3 pull-up, SCLK, SD0, SD1 pull-down. QSPI_SS is also the USB BOOTSEL input. Abs max QSPI_IOVDD + 0.5 V "
        f"(table 1433). {_LEVELS}",
    ),
    PinSpec(
        "RUN",
        IN,
        supply="IOVDD",
        abs_max=_FT,
        vih=_VIH.format(s="IOVDD"),
        vil=_VIL.format(s="IOVDD"),
        pull="up:32k",
        note="chip enable / reset_n, FT digital input on IOVDD with pull-up (table 1430); RPU 32 .. 86 kohm at 3.3 V "
        "(table 1436; 'up:32k' is the strongest). Abs max as the FT GPIOs (table 1433)",
    ),
    PinSpec(
        "SWCLK",
        IN,
        supply="IOVDD",
        abs_max=_FT,
        vih=_VIH.format(s="IOVDD"),
        vil=_VIL.format(s="IOVDD"),
        pull="up:32k",
        note="SWD clock, FT digital input with pull-up (table 1430), up to 50 MHz (table 1440)",
    ),
    _io("SWDIO", "IOVDD", _FT, "SWD data, FT digital IO with pull-up (table 1430)", pull="up:32k"),
    PinSpec(
        "USB_D[PM]",
        IO,
        supply="USB_OTP_VDD",
        vih=2.0,
        vil=0.8,
        voh=2.8,
        vol=0.3,
        note="USB data on USB_OTP_VDD; a 27 ohm series resistor is required for USB operation (table 1431). VIHSE 2.0 V, "
        "VILSE 0.8 V, VOH 2.8 V, VOL 0.3 V (table 1437). No absolute maximum is given for the USB pins",
    ),
    PinSpec(
        "XIN",
        ANALOG,
        supply="IOVDD",
        abs_max="IOVDD+0.5",
        note="crystal oscillator input on IOVDD, 1 .. 50 MHz; may be driven by a square wave, VIH 0.65 x IOVDD, VIL "
        "0.35 x IOVDD (tables 1429, 1439). Pin capacitance is not given. The abs max is the standard-IO one; the data "
        "sheet gives none for the XOSC pins",
    ),
    PinSpec("XOUT", ANALOG, supply="IOVDD", note="crystal oscillator output (table 1429); no abs max is given for it"),
    PinSpec(
        "IOVDD",
        POWER_IN,
        op_min=1.62,
        op_max=3.63,
        abs_max=3.63,
        note="IO supply, six pins (table 1432). 1.62 .. 3.63 V (table 1441), abs -0.5 .. 3.63 V (table 1433). Total GPIO "
        "source current 100 mA max (table 1436). The data sheet states no decoupling for IOVDD (the separate hardware "
        "design guide does), so no decap is entered",
    ),
    PinSpec(
        "QSPI_IOVDD",
        POWER_IN,
        op_min=2.97,
        op_max=3.63,
        abs_max=3.63,
        note="QSPI IO supply. RP2354: 2.97 .. 3.63 V, must be 3.3 V for the internal flash (table 1441 and note). Abs "
        "-0.5 .. 3.63 V (table 1433). No decoupling is stated in the data sheet",
    ),
    PinSpec(
        "DVDD",
        POWER_IN,
        op_min=1.05,
        op_max=1.16,
        abs_max=1.21,
        decap=100e-9,
        note="core supply, three pins (table 1432). 1.05 / 1.1 / 1.16 V, short transients within +/-100 mV (table 1441); "
        "abs -0.5 .. 1.21 V (table 1433). 100 nF on the two pins nearest the regulator and 4.7 uF on the third "
        "(6.1.3); normally made by the on-chip regulator from VREG_LX",
    ),
    PinSpec(
        "VREG_VIN",
        POWER_IN,
        op_min=2.7,
        op_max=5.5,
        decap=4.7e-6,
        note="core regulator input, 2.7 .. 5.5 V (table 1441, 6.3.7). 4.7 uF close to the pin (6.1.6); CIN 4.7 uF or more, 50 mohm max (6.3.8.2). No "
        "absolute maximum is given. Should come up together with VREG_AVDD (6.1.8)",
    ),
    PinSpec(
        "VREG_AVDD",
        POWER_IN,
        op_min=3.135,
        op_max=3.63,
        note="core regulator analogue supply, also powers POR and brown-out (6.1.7); 3.135 .. 3.63 V (table 1441). Must "
        "be RC filtered: 33 ohm and 4.7 uF (figure 19, 6.3.8.1). No absolute maximum is given",
    ),
    PinSpec(
        "USB_OTP_VDD",
        POWER_IN,
        op_min=3.135,
        op_max=3.63,
        decap=100e-9,
        note="USB PHY and OTP supply, 3.135 .. 3.63 V (table 1441); 100 nF (6.1.4). No absolute maximum is given",
    ),
    PinSpec(
        "ADC_AVDD",
        POWER_IN,
        op_min=1.62,
        op_max=3.63,
        decap=100e-9,
        note="ADC supply, 1.62 .. 3.63 V, ADC performance compromised below 2.97 V (table 1441); 100 nF (6.1.5); ADC inputs must not exceed IOVDD. No "
        "absolute maximum is given",
    ),
    PinSpec("VREG_LX", ANALOG, note="regulator switch node to the 3.3 uH inductor (6.3.7)"),
    PinSpec("VREG_FB", ANALOG, note="regulator feedback, taken from the output capacitor on DVDD (6.3.8.1)"),
    PinSpec("VREG_PGND", GND, note="regulator power ground"),
    PinSpec("(GND|EP|IOVSS|PAD)", GND, note="ground: the QFN centre pad"),
)

NOTES = """
All numbers from the RP2350 Datasheet (build d126e9e-clean, 2025-07-29). Tables 1426 .. 1442.

- Core regulator (6.3, table 1442): VOUT 1.1 V default, -3 .. +3 % in normal mode; IMAX 200 mA;
  current limit 260 / 500 / 800 mA (normal), 240 .. 300 mA at start-up; fSW 3 MHz typ; VOUT_OK at
  87 / 90 / 93 %. Components (6.3.8.2): CIN >= 4.7 uF, <= 50 mohm; COUT 4.7 uF +/-20 %, <= 250 mohm,
  <= 6 nH; L 3.3 uH +/-20 %, shielded, polarity-marked, <= 250 mohm, Isat >= 1.5 A; the
  AOTA-B201610S3R3-101-T is recommended. A second 4.7 uF on DVDD pin 23 is recommended.
- XOSC (8.2): 1 .. 50 MHz, 12 MHz in the reference design; PLL needs >= 5 MHz; clocks are designed
  for up to 1000 ppm of reference error (8.1.2.3); ABM8-272-T3 recommended (8.2.1.1), tuned for
  IOVDD 3.3 V with the damping resistor of the reference design.
- Not given in the data sheet: XIN / XOUT pin capacitance and oscillator transconductance; absolute
  maxima of VREG_VIN, VREG_AVDD, USB_OTP_VDD, ADC_AVDD and the USB pins; IOVDD / QSPI_IOVDD
  decoupling.
"""
