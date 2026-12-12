"""Blocks of the circuits-py designs as tables: each model is tested on the netlist it will meet.

Copied from the KiCad netlists of ~/circuits-py/designs (jelly_legs, axol_hub, almond_safety, almond_can_hub) with the
part references, value texts, part numbers and pin names as the schematic generator wrote them. The
AQY212 block is synthetic (a resistor-driven LED) so that its LED current check has something to compute.
"""

# fmt: off
from .netlist import part

# jelly_legs: TLV75533P from V5V, EN tied to IN, 1 uF in and out
LDO = [
    part("C7", "1µF ±10% 25V X7R", "ldo.c_in", {'2': 'GND', '1': 'V5V'}, mpn="CGA3E1X7R1E105K080AC"),
    part("C8", "1µF ±10% 25V X7R", "ldo.c_out", {'2': 'GND', '1': 'V3V3'}, mpn="CGA3E1X7R1E105K080AC"),
    part("U2", "TLV75533PDBVR", "ldo.ldo", {'2': ('GND', 'GND'), '5': ('OUT', 'V3V3'), '1': ('IN', 'V5V'), '3': ('EN', 'V5V'), '4': ('N/C', 'unconnected-(U2-N{slash}C-Pad4)')}, mpn="TLV75533PDBVR"),
]

# jelly_legs: LMR51430X 24 V -> 5.3 V, EN divider from VM
BUCK = [
    part("C1", "4.7µF ±10% 50V X7R", "buck.c_in_1", {'2': 'GND', '1': 'VM'}, mpn="C1206C475K5RACTU"),
    part("C2", "4.7µF ±10% 50V X7R", "buck.c_in_2", {'2': 'GND', '1': 'VM'}, mpn="C1206C475K5RACTU"),
    part("C3", "100nF ±10% 50V X7R", "buck.c_in_hf", {'2': 'GND', '1': 'VM'}, mpn="CC0603KRX7R9BB104"),
    part("C4", "100nF ±10% 50V X7R", "buck.c_cb", {'1': '/buck/CB', '2': '/buck/SW'}, mpn="CC0603KRX7R9BB104"),
    part("C5", "22µF ±10% 25V X5R", "buck.c_out_1", {'2': 'GND', '1': 'V5V_BUCK'}, mpn="12063D226KAT2A"),
    part("C6", "22µF ±10% 25V X5R", "buck.c_out_2", {'2': 'GND', '1': 'V5V_BUCK'}, mpn="12063D226KAT2A"),
    part("L1", "10uH", "buck.inductor", {'1': '/buck/SW', '2': 'V5V_BUCK'}, mpn="SRP6540-100M"),
    part("R1", "100kΩ ±1% 100mW", "buck.r_fb1", {'2': '/buck/FB', '1': 'V5V_BUCK'}, mpn="RC0603FR-07100KL"),
    part("R2", "12.7kΩ ±1% 100mW", "buck.r_fb2", {'1': '/buck/FB', '2': 'GND'}, mpn="RC0603FR-0712K7L"),
    part("R3", "510kΩ ±1% 100mW", "buck.r_en1", {'2': '/buck/EN', '1': 'VM'}, mpn="RC0603FR-07510KL"),
    part("R4", "100kΩ ±1% 100mW", "buck.r_en2", {'1': '/buck/EN', '2': 'GND'}, mpn="RC0603FR-07100KL"),
    part("U1", "LMR51430XDDCR", "buck.regulator", {'6': ('CB', '/buck/CB'), '5': ('EN', '/buck/EN'), '4': ('FB', '/buck/FB'), '2': ('SW', '/buck/SW'), '1': ('GND', 'GND'), '3': ('VIN', 'VM')}, mpn="LMR51430XDDCR"),
]

# jelly_legs: LM74502-Q1 with back-to-back BSC028N06NS, UVLO and OV dividers from V24_F, dV/dt capacitor on GATE
INPUT_PROTECTION = [
    part("C42", "100nF ±10% 50V X7R", "input_protection.c_vs", {'2': 'GND', '1': 'V24_F'}, mpn="CC0603KRX7R9BB104"),
    part("C43", "1µF ±10% 25V X7R", "input_protection.c_vcap", {'1': '/input_protection/VCAP', '2': 'V24_F'}, mpn="CGA3E1X7R1E105K080AC"),
    part("C44", "47nF ±10% 100V X7R", "input_protection.c_gate", {'1': '/input_protection/GATE_SLEW', '2': 'GND'}, mpn="C0603C473K1RACTU"),
    part("C45", "100nF ±10% 50V X7R", "input_protection.c_ov", {'1': '/input_protection/OV', '2': 'GND'}, mpn="CC0603KRX7R9BB104"),
    part("D10", "SMCJ30CA", "input_protection.tvs_in", {'2': ('A', 'GND'), '1': ('K', 'V24_F')}, mpn="SMCJ30CA"),
    part("D11", "BZT52C12", "input_protection.d_gate", {'1': ('K', '/input_protection/GATE'), '2': ('A', '/input_protection/SRC')}, mpn="BZT52C12-13-F"),
    part("Q1", "BSC028N06NS", "input_protection.fet_a", {'4': ('G', '/input_protection/GATE'), '1': ('S', '/input_protection/SRC'), '2': ('S', '/input_protection/SRC'), '3': ('S', '/input_protection/SRC'), '5': ('D', 'V24_F'), '6': ('D', 'V24_F'), '7': ('D', 'V24_F'), '8': ('D', 'V24_F'), '9': ('D', 'V24_F')}, mpn="BSC028N06NSATMA1"),
    part("Q2", "BSC028N06NS", "input_protection.fet_b", {'4': ('G', '/input_protection/GATE'), '1': ('S', '/input_protection/SRC'), '2': ('S', '/input_protection/SRC'), '3': ('S', '/input_protection/SRC'), '5': ('D', 'VM'), '6': ('D', 'VM'), '7': ('D', 'VM'), '8': ('D', 'VM'), '9': ('D', 'VM')}, mpn="BSC028N06NSATMA1"),
    part("R40", "100kΩ ±1% 100mW", "input_protection.r_uvlo_top", {'2': '/input_protection/EN', '1': 'V24_F'}, mpn="RC0603FR-07100KL"),
    part("R41", "10kΩ ±1% 100mW", "input_protection.r_uvlo_bottom", {'1': '/input_protection/EN', '2': 'GND'}, mpn="ERJ-3EKF1002V"),
    part("R42", "100kΩ ±1% 100mW", "input_protection.r_ov_top", {'2': '/input_protection/OV', '1': 'V24_F'}, mpn="RC0603FR-07100KL"),
    part("R43", "3.92kΩ ±1% 100mW", "input_protection.r_ov_bottom", {'1': '/input_protection/OV', '2': 'GND'}, mpn="RC0603FR-073K92L"),
    part("R44", "1kΩ ±1% 100mW", "input_protection.r_gate", {'1': '/input_protection/GATE', '2': '/input_protection/GATE_SLEW'}, mpn="RC0603FR-071KL"),
    part("U8", "LM74502-Q1", "input_protection.ctrl", {'1': ('EN/UVLO', '/input_protection/EN'), '6': ('GATE', '/input_protection/GATE'), '7': ('OV', '/input_protection/OV'), '8': ('SRC', '/input_protection/SRC'), '4': ('VCAP', '/input_protection/VCAP'), '2': ('GND', 'GND'), '5': ('VS', 'V24_F'), '3': ('NC', 'unconnected-(U8-NC-Pad3)')}, mpn="LM74502QDDFRQ1"),
    part("C35", "470µF 35V", "bulk_cap_1", {'2': ('NEG', 'GND'), '1': ('POS', 'VM')}, mpn="EEV-FK1V471Q"),
]

# axol_hub: UCC33420-Q1 (5.0 V, SEL on VCC) feeding an ISO1044B, 120 ohm termination
ISOLATED_CAN = [
    part("R2", "120Ω ±1% 100mW", "can_0_term_res.r", {'1': 'CAN_0_H', '2': 'CAN_0_L'}, mpn="RC0603FR-07120RL"),
    part("C1", "100nF ±10% 50V X7R", "can_transceiver_0.c_digital", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C2", "100nF ±10% 50V X7R", "can_transceiver_0.c_transceiver_1", {'2': 'GND_ISO', '1': 'V5V_ISO'}, mpn="CC0603KRX7R9BB104"),
    part("C3", "4.7µF ±10% 16V X5R", "can_transceiver_0.c_transceiver_2", {'2': 'GND_ISO', '1': 'V5V_ISO'}, mpn="C1608X5R1C475K080AC"),
    part("R4", "10kΩ ±1% 100mW", "can_transceiver_0.txd_pu", {'1': 'CAN_0_TX', '2': 'V3V3'}, mpn="ERJ-3EKF1002V"),
    part("U1", "ISO1044BDR", "can_transceiver_0.transceiver", {'6': ('CANH', 'CAN_0_H'), '5': ('CANL', 'CAN_0_L'), '3': ('RXD', 'CAN_0_RX'), '2': ('TXD', 'CAN_0_TX'), '4': ('GND1', 'GND'), '7': ('GND2', 'GND_ISO'), '1': ('VCC1', 'V3V3'), '8': ('VCC2', 'V5V_ISO')}, mpn="ISO1044BDR"),
    part("C29", "15nF ±10% 50V X7R", "v_bus_bridge.c_in_1", {'2': 'GND', '1': 'V5V'}, mpn="CC0603KRX7R9BB153"),
    part("C30", "10µF ±10% 16V X7R", "v_bus_bridge.c_in_2", {'2': 'GND', '1': 'V5V'}, mpn="885012207092"),
    part("C31", "15nF ±10% 50V X7R", "v_bus_bridge.c_out_1", {'2': 'GND_ISO', '1': 'V5V_ISO'}, mpn="CC0603KRX7R9BB153"),
    part("C32", "22µF ±20% 10V X7R", "v_bus_bridge.c_out_2", {'2': 'GND_ISO', '1': 'V5V_ISO'}, mpn="GMC21X7S226M10NT"),
    part("R15", "20kΩ ±1% 100mW", "v_bus_bridge.r_en", {'2': '/v_bus_bridge/EN_FLT', '1': 'V5V'}, mpn="RC0603FR-0720KL"),
    part("U9", "UCC33420QRAQRQ1", "v_bus_bridge.iso", {'1': ('EN/FLT', '/v_bus_bridge/EN_FLT'), '3': ('GNDP', 'GND'), '6': ('GNDP', 'GND'), '12': ('GNDS', 'GND_ISO'), '9': ('GNDS', 'GND_ISO'), '2': ('VINP', 'V5V'), '7': ('SEL', 'V5V_ISO'), '8': ('VCC', 'V5V_ISO')}, mpn="UCC33420QRAQRQ1"),
]

# jelly_legs: DRV8245S (motor 1) and the RP2354A that reads its IPROPI, with the ABM8-272-T3 crystal
MOTOR_MCU = [
    part("C27", "100nF ±10% 50V X7R", "m1_drv.c_vm", {'2': 'GND', '1': 'VM'}, mpn="CC0603KRX7R9BB104"),
    part("C28", "10nF ±10% 50V X7R", "m1_drv.c_filt", {'2': 'GND', '1': 'M1_ISENSE'}, mpn="CC0603KRX7R9BB103"),
    part("R13", "10kΩ ±1% 100mW", "m1_drv.r_fault", {'1': 'M1_NFAULT', '2': 'V3V3'}, mpn="ERJ-3EKF1002V"),
    part("R14", "2kΩ ±1% 100mW", "m1_drv.r_sense", {'1': '/m1_drv/IPROPI', '2': 'GND'}, mpn="RC0603FR-072KL"),
    part("R15", "1kΩ ±1% 100mW", "m1_drv.r_filt", {'1': '/m1_drv/IPROPI', '2': 'M1_ISENSE'}, mpn="RC0603FR-071KL"),
    part("R45", "10kΩ ±1% 100mW", "m1_drv.r_cs", {'1': 'M1_NSCS', '2': 'V3V3'}, mpn="ERJ-3EKF1002V"),
    part("U6", "DRV8245SQRXZRQ1", "m1_drv.driver", {'2': ('IPROPI', '/m1_drv/IPROPI'), '7': ('GND', 'GND'), '11': ('EN/IN1', 'M1_IN1'), '12': ('PH/IN2', 'M1_IN2'), '1': ('nFAULT', 'M1_NFAULT'), '13': ('nSCS', 'M1_NSCS'), '3': ('nSLEEP', 'M1_NSLEEP'), '8': ('OUT1', 'M1_OUT1'), '9': ('OUT1', 'M1_OUT1'), '5': ('OUT2', 'M1_OUT2'), '6': ('OUT2', 'M1_OUT2'), '10': ('DRVOFF', 'M_DRVOFF'), '14': ('SCLK', 'M_SCLK'), '15': ('SDI', 'M_SDI'), '16': ('SDO', 'M_SDO'), '4': ('VM', 'VM')}, mpn="DRV8245SQRXZRQ1"),
    part("C9", "100nF ±10% 50V X7R", "mcu.iovdd_bypass_cap_1", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C10", "100nF ±10% 50V X7R", "mcu.iovdd_bypass_cap_2", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C11", "100nF ±10% 50V X7R", "mcu.iovdd_bypass_cap_3", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C12", "100nF ±10% 50V X7R", "mcu.iovdd_bypass_cap_4", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C13", "100nF ±10% 50V X7R", "mcu.iovdd_bypass_cap_5", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C14", "100nF ±10% 50V X7R", "mcu.iovdd_bypass_cap_6", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C15", "100nF ±10% 50V X7R", "mcu.usb_otp_vdd_bypass_cap", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C16", "100nF ±10% 50V X7R", "mcu.adc_avdd_bypass_cap", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C17", "100nF ±10% 50V X7R", "mcu.qspi_iovdd_bypass_cap", {'2': 'GND', '1': 'V3V3'}, mpn="CC0603KRX7R9BB104"),
    part("C18", "4.7µF ±10% 16V X5R", "mcu.vreg_avdd_cap", {'1': '/mcu/VREG_AVDD', '2': 'GND'}, mpn="C1608X5R1C475K080AC"),
    part("C19", "4.7µF ±10% 16V X5R", "mcu.vreg_fb_bypass_cap", {'1': '/mcu/DVDD', '2': 'GND'}, mpn="C1608X5R1C475K080AC"),
    part("C20", "4.7µF ±10% 16V X5R", "mcu.vreg_vin_bypass_cap", {'2': 'GND', '1': 'V3V3'}, mpn="C1608X5R1C475K080AC"),
    part("C21", "100nF ±10% 50V X7R", "mcu.dvdd_bypass_cap_1", {'1': '/mcu/DVDD', '2': 'GND'}, mpn="CC0603KRX7R9BB104"),
    part("C22", "4.7µF ±10% 16V X5R", "mcu.dvdd_bypass_cap_2", {'1': '/mcu/DVDD', '2': 'GND'}, mpn="C1608X5R1C475K080AC"),
    part("C23", "100nF ±10% 50V X7R", "mcu.dvdd_bypass_cap_3", {'1': '/mcu/DVDD', '2': 'GND'}, mpn="CC0603KRX7R9BB104"),
    part("C24", "15pF ±5% 50V C0G", "mcu.osc_cap_1", {'1': '/mcu/XIN', '2': 'GND'}, mpn="CC0603JRNPO9BN150"),
    part("C25", "15pF ±5% 50V C0G", "mcu.osc_cap_2", {'1': '/mcu/XTAL_OUT', '2': 'GND'}, mpn="CC0603JRNPO9BN150"),
    part("L2", "3.3uH", "mcu.internal_vr_inductor", {'1': '/mcu/DVDD', '2': '/mcu/VREG_LX'}, mpn="AOTA-B201610S3R3-101-T"),
    part("R5", "33Ω ±1% 100mW", "mcu.vreg_avdd_res", {'2': '/mcu/VREG_AVDD', '1': 'V3V3'}, mpn="RC0603FR-0733RL"),
    part("R6", "10kΩ ±1% 100mW", "mcu.bootsel_res", {'1': 'BOOTSEL', '2': 'V3V3'}, mpn="ERJ-3EKF1002V"),
    part("R7", "1kΩ ±1% 100mW", "mcu.osc_series_resistor", {'2': '/mcu/XOUT', '1': '/mcu/XTAL_OUT'}, mpn="RC0603FR-071KL"),
    part("U3", "RP2354A", "mcu.mcu", {'23': ('DVDD', '/mcu/DVDD'), '39': ('DVDD', '/mcu/DVDD'), '50': ('VREG_FB', '/mcu/DVDD'), '6': ('DVDD', '/mcu/DVDD'), '24': ('SWCLK', '/mcu/SWCLK'), '25': ('SWDIO', '/mcu/SWDIO'), '46': ('VREG_AVDD', '/mcu/VREG_AVDD'), '48': ('VREG_LX', '/mcu/VREG_LX'), '21': ('XIN', '/mcu/XIN'), '22': ('XOUT', '/mcu/XOUT'), '60': ('QSPI_SS', 'BOOTSEL'), '28': ('GPIO17', 'CAN_RX'), '29': ('GPIO18', 'CAN_TX'), '47': ('VREG_PGND', 'GND'), '61': ('EP', 'GND'), '14': ('GPIO10', 'M1_HA'), '15': ('GPIO11', 'M1_HB'), '32': ('GPIO20', 'M1_IN1'), '33': ('GPIO21', 'M1_IN2'), '40': ('GPIO26_ADC0', 'M1_ISENSE'), '35': ('GPIO23', 'M1_NFAULT'), '36': ('GPIO24', 'M1_NSCS'), '34': ('GPIO22', 'M1_NSLEEP'), '18': ('GPIO14', 'M2_HA'), '19': ('GPIO15', 'M2_HB'), '9': ('GPIO6', 'M2_IN1'), '10': ('GPIO7', 'M2_IN2'), '42': ('GPIO28_ADC2', 'M2_ISENSE'), '13': ('GPIO9', 'M2_NFAULT'), '8': ('GPIO5', 'M2_NSCS'), '12': ('GPIO8', 'M2_NSLEEP'), '51': ('USB_DM', 'MCU_USB_DM'), '52': ('USB_DP', 'MCU_USB_DP'), '16': ('GPIO12', 'M_DRVOFF'), '4': ('GPIO2', 'M_SCLK'), '5': ('GPIO3', 'M_SDI'), '7': ('GPIO4', 'M_SDO'), '41': ('GPIO27_ADC1', 'STATUS'), '1': ('IOVDD', 'V3V3'), '11': ('IOVDD', 'V3V3'), '20': ('IOVDD', 'V3V3'), '26': ('RUN', 'V3V3'), '30': ('IOVDD', 'V3V3'), '38': ('IOVDD', 'V3V3'), '44': ('ADC_AVDD', 'V3V3'), '45': ('IOVDD', 'V3V3'), '49': ('VREG_VIN', 'V3V3'), '53': ('USB_OTP_VDD', 'V3V3'), '54': ('QSPI_IOVDD', 'V3V3'), '43': ('GPIO29_ADC3', 'V24_SENSE'), '2': ('GPIO0', 'unconnected-(U3-GPIO0-Pad2)'), '3': ('GPIO1', 'unconnected-(U3-GPIO1-Pad3)'), '17': ('GPIO13', 'unconnected-(U3-GPIO13-Pad17)'), '27': ('GPIO16', 'unconnected-(U3-GPIO16-Pad27)'), '31': ('GPIO19', 'unconnected-(U3-GPIO19-Pad31)'), '37': ('GPIO25', 'unconnected-(U3-GPIO25-Pad37)'), '56': ('QSPI_SCLK', 'unconnected-(U3-QSPI_SCLK-Pad56)'), '57': ('QSPI_SD0', 'unconnected-(U3-QSPI_SD0-Pad57)'), '59': ('QSPI_SD1', 'unconnected-(U3-QSPI_SD1-Pad59)'), '58': ('QSPI_SD2', 'unconnected-(U3-QSPI_SD2-Pad58)'), '55': ('QSPI_SD3', 'unconnected-(U3-QSPI_SD3-Pad55)')}, mpn="SC1511(13)-A4"),
    part("U4", "ABM8-272-T3", "mcu.crystal_osc", {'1': ('1', '/mcu/XIN'), '3': ('3', '/mcu/XTAL_OUT'), '2': ('GND', 'GND'), '4': ('GND', 'GND')}, mpn="ABM8-272-T3"),
]

# synthetic: AQY212GSX LED from V5V through 150 ohm, output switching V24 into a 2.4 kohm load
SSR = [
    part("R1", "150Ω ±1% 100mW", "ssr.r_led", {"1": "V5V", "2": "LED_A"}, mpn="RC0603FR-07150RL"),
    part("U1", "AQY212GSX", "ssr.relay", {"1": ("1", "LED_A"), "2": ("2", "GND"), "3": ("3", "V24"), "4": ("4", "LOAD")}, mpn="AQY212GSX"),
    part("R2", "2.4kΩ ±1% 250mW", "ssr.r_load", {"1": "LOAD", "2": "GND"}, mpn="RC1206FR-072K4L"),
]
# almond_can_hub: LMR50410Y3F 5 V -> 3.3 V (fixed output), EN tied to VIN
BUCK_3V3 = [
    part('U2', 'LMR50410Y3FQDBVRQ1', 'buck_3v3.regulator', {'1': ('CB', '/buck_3v3/CB'), '2': ('GND', 'GND'), '3': ('FB', 'V3V3'), '4': ('EN', 'V5V'), '5': ('VIN', 'V5V'), '6': ('SW', '/buck_3v3/SW')}, mpn='LMR50410Y3FQDBVRQ1'),
    part('C7', '100nF ±10% 50V X7R', 'buck_3v3.c_boot', {'1': '/buck_3v3/CB', '2': '/buck_3v3/SW'}, mpn='CC0603KRX7R9BB104'),
    part('C8', '2.2µF ±10% 50V X7R', 'buck_3v3.c_in_1', {'1': 'V5V', '2': 'GND'}, mpn='UMK212BB7225KG-T'),
    part('C9', '100nF ±10% 50V X7R', 'buck_3v3.c_in_2', {'1': 'V5V', '2': 'GND'}, mpn='CC0603KRX7R9BB104'),
    part('C10', '22µF ±20% 10V X7S', 'buck_3v3.c_out', {'1': 'V3V3', '2': 'GND'}, mpn='GMC21X7S226M10NT'),
    part('L2', '3.3uH', 'buck_3v3.inductor', {'1': '/buck_3v3/SW', '2': 'V3V3'}, mpn='SDCL1V4030-3R3M-R'),
]

# almond_can_hub: W5500 bias parts (EXRES1, TOCAP, 1V2O) and the RSTn RC
ETHERNET = [
    part('U3', 'W5500', 'eth.phy', {'1': ('TXN', '/eth/ETH_TXN_C'), '2': ('TXP', '/eth/ETH_TXP_C'), '3': ('AGND', 'GND'), '4': ('AVDD', '/eth/V3V3A'), '5': ('RXN', '/eth/ETH_RXN_C'), '6': ('RXP', '/eth/ETH_RXP_C'), '7': ('DNC', 'unconnected-(U3-DNC-Pad7)'), '8': ('AVDD', '/eth/V3V3A'), '9': ('AGND', 'GND'), '10': ('EXRES1', '/eth/EXRES1'), '11': ('AVDD', '/eth/V3V3A'), '12': ('NC', 'unconnected-(U3-NC-Pad12)'), '13': ('NC', 'unconnected-(U3-NC-Pad13)'), '14': ('AGND', 'GND'), '15': ('AVDD', '/eth/V3V3A'), '16': ('AGND', 'GND'), '17': ('AVDD', '/eth/V3V3A'), '18': ('VBG', 'unconnected-(U3-VBG-Pad18)'), '19': ('AGND', 'GND'), '20': ('TOCAP', '/eth/TOCAP'), '21': ('AVDD', '/eth/V3V3A'), '22': ('1V2O', '/eth/1V2O'), '23': ('RSVD', 'GND'), '24': ('SPDLED', 'unconnected-(U3-SPDLED-Pad24)'), '25': ('LINKLED', '/eth/ETH_LINKLED'), '26': ('DUPLED', 'unconnected-(U3-DUPLED-Pad26)'), '27': ('ACTLED', '/eth/ETH_ACTLED'), '28': ('VDD', 'V3V3'), '29': ('GND', 'GND'), '30': ('XI/CLKIN', '/eth/ETH_XI'), '31': ('XO', '/eth/ETH_XO'), '32': ('SCSn', 'ETH_CS_N'), '33': ('SCLK', 'ETH_SCK'), '34': ('MISO', 'ETH_MISO'), '35': ('MOSI', 'ETH_MOSI'), '36': ('INTn', 'ETH_INT_N'), '37': ('RSTn', 'ETH_RST_N'), '38': ('RSVD', 'GND'), '39': ('RSVD', 'GND'), '40': ('RSVD', 'GND'), '41': ('RSVD', 'GND'), '42': ('RSVD', 'GND'), '43': ('PMODE2', 'V3V3'), '44': ('PMODE1', 'V3V3'), '45': ('PMODE0', 'V3V3'), '46': ('NC', 'unconnected-(U3-NC-Pad46)'), '47': ('NC', 'unconnected-(U3-NC-Pad47)'), '48': ('AGND', 'GND')}, mpn='W5500'),
    part('R6', '12.4kΩ ±1% 100mW', 'eth.r_exres', {'1': '/eth/EXRES1', '2': 'GND'}, mpn='ERJ-3EKF1242V'),
    part('C24', '4.7µF ±10% 16V X5R', 'eth.c_tocap', {'1': '/eth/TOCAP', '2': 'GND'}, mpn='EMK107ABJ475KA-T'),
    part('C25', '10nF ±10% 50V X7R', 'eth.c_1v2', {'1': '/eth/1V2O', '2': 'GND'}, mpn='CC0603KRX7R9BB103'),
    part('R9', '10kΩ ±1% 100mW', 'eth.rst_pu', {'1': 'ETH_RST_N', '2': 'V3V3'}, mpn='ERJ-3EKF1002V'),
    part('C28', '100nF ±10% 50V X7R', 'eth.c_rst', {'1': 'ETH_RST_N', '2': 'GND'}, mpn='CC0603KRX7R9BB104'),
]

# almond_can_hub: TLP172AM CAN termination switch, LED from V3V3 through 330 ohm into a BSS138P
TERMINATION = [
    part('U14', 'TLP172AM', 'can_0_term_relay', {'1': '/CAN0_TERM_LED_A', '3': '/CAN0_TERM_LED_K', '4': 'CAN0_TERM', '6': 'CAN0_L'}, mpn='TLP172AM(TPR,E'),
    part('R49', '330Ω ±1% 100mW', 'can_0_term_led_res', {'1': 'V3V3', '2': '/CAN0_TERM_LED_A'}, mpn='ERJ-3EKF3300V'),
    part('Q3', 'BSS138P', 'can_0_term_fet', {'1': ('G', 'CAN0_TERM_EN'), '2': ('S', 'GND'), '3': ('D', '/CAN0_TERM_LED_K')}, mpn='BSS138P,215'),
    part('R50', '10kΩ ±1% 100mW', 'can_0_term_pulldown', {'1': 'CAN0_TERM_EN', '2': 'GND'}, mpn='ERJ-3EKF1002V'),
    part('R20', '120Ω ±1% 100mW', 'can_0_term_res.r', {'1': 'CAN0_H', '2': 'CAN0_TERM'}, mpn='ERJ-3EKF1200V'),
]

# almond_can_hub / almond_safety / jelly_legs: the TVS and Schottky diodes on the 24 V inputs and outputs
DIODES = [
    part('D7', 'SMBJ26A', 'tvs_24v', {'1': ('K', '/V24'), '2': ('A', 'GND')}, mpn='SMBJ26A'),
    part('D8', 'B340A', 'd_24v', {'1': ('K', 'V24_HUB'), '2': ('A', '/V24')}, mpn='B340A-E3/61T'),
    part('D5', 'SMCJ30A', 'tvs_v24', {'1': ('K', 'V24'), '2': ('A', 'GND')}, mpn='SMCJ30A'),
    part('D12', 'SMBJ33CA', 'tvs_out', {'1': '/ESTOP_OUT', '2': 'GND'}, mpn='SMBJ33CA-13-F'),
    part('D18', 'SMBJ33CA', 'm1_out_tvs', {'1': 'M1_OUT1', '2': 'M1_OUT2'}, mpn='SMBJ33CA'),
    part('R1', '1kΩ ±1% 100mW', 'load', {'1': '/ESTOP_OUT', '2': 'V24'}, mpn='RC0603FR-071KL'),
]

# almond_safety: K2 (G2RL-2 24 V) switched by Q2 BSS138P, whose gate is held up by the BAT54S charge pump from a GPIO
RELAY_PUMP = [
    part('K2', 'G2RL-2 DC24', 'k_sw', {'1': 'V24', '2': 'unconnected-(K2-Pad2)', '3': '/ESTOP_OK', '4': '/SEAL_FEED', '5': '/ESTOP_OUT', '6': '/LATCHED_OUT', '7': 'unconnected-(K2-Pad7)', '8': '/K_SW_COIL'}, mpn='G2RL-2 DC24'),
    part('D9', '1N4148WS', 'k_sw_flyback', {'1': ('C', 'V24'), '2': ('A', '/K_SW_COIL')}, mpn='1N4148WS'),
    part('Q2', 'BSS138P', 'k_sw_driver', {'1': ('G', '/SW_EN_GATE'), '2': ('S', 'GND'), '3': ('D', '/K_SW_COIL')}, mpn='BSS138P,215'),
    part('D10', 'BAT54S', 'sw_en_pump_diodes', {'1': ('A', 'GND'), '2': ('C', '/SW_EN_GATE'), '3': ('A/C', '/SW_EN_X')}, mpn='BAT54SLT1G'),
    part('R12', '100Ω ±1% 100mW', 'sw_en_pump_res', {'1': 'SW_EN_PUMP', '2': '/SW_EN_DRIVE'}, mpn='ERJ-3EKF1000V'),
    part('R13', '100kΩ ±1% 100mW', 'sw_en_gate_res', {'1': '/SW_EN_GATE', '2': 'GND'}, mpn='RMCF0603FT100K'),
    part('C30', '100nF ±10% 50V X7R', 'sw_en_pump_cap', {'1': '/SW_EN_DRIVE', '2': '/SW_EN_X'}, mpn='CC0603KRX7R9BB104'),
    part('C31', '100nF ±10% 50V X7R', 'sw_en_gate_cap', {'1': '/SW_EN_GATE', '2': 'GND'}, mpn='CC0603KRX7R9BB104'),
]
# fmt: on
