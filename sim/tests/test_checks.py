"""``cs sim check`` on blocks of the real designs: each model's own results, and what they let the other checks see."""

from __future__ import annotations

import pytest

from circuit_synth.boardsim import Analysis, Board, checks, load_config
from circuit_synth.boardsim.results import FAIL, INFO, PASS, WARN

from . import blocks
from .netlist import design, inputs


def run(tmp_path, parts, toml):
    cfg = load_config(design(tmp_path / "d", parts, toml))
    an = Analysis(Board.load(cfg.netlist), cfg)
    return an, checks.run(an)


def rows(report, ref: str) -> dict[str, object]:
    """Results whose name starts with the reference, keyed by the text after the part."""
    out = {}
    for r in report.rows:
        if r.name.startswith(f"{ref} ") and ": " in r.name:
            out[r.name.split(": ", 1)[1]] = r
    return out


def test_tlv755p_rail_and_checks(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.LDO, inputs(V5V=(4.75, 5.0, 5.25)))
    rail = an.rail("V3V3")
    assert rail is not None and rail.vnom == pytest.approx(3.3)
    assert rail.vmin == pytest.approx(3.3 * 0.985) and rail.vmax == pytest.approx(3.3 * 1.015)
    r = rows(rep, "U2")
    assert r["input above the output"].status == PASS  # 4.75 V >= 3.8 V
    assert r["input range"].status == PASS
    assert r["effective output capacitance"].status == PASS


def test_tlv755p_in_dropout(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.LDO, inputs(V5V=(3.3, 3.4, 3.5)))
    assert rows(rep, "U2")["input above the output"].status == FAIL
    assert an.rail("V3V3").vmin < 3.3


def test_lmr51430_output_enable_and_limits(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.BUCK, inputs(VM=(18.0, 24.0, 30.0)))
    f = an.facts(an.board.parts["U1"])
    assert f["vout"].nom == pytest.approx(0.6 * (1 + 100 / 12.7), rel=1e-3)  # 5.32 V
    assert f["fsw"].nom == pytest.approx(500e3)
    assert f["en_start"].nom == pytest.approx(1.227 * (1 + 510 / 100), rel=1e-3)  # 7.48 V
    r = rows(rep, "U1")
    for name in ("input voltage range", "start voltage below the lowest input", "upper feedback resistor",
                 "bootstrap capacitor", "input capacitance", "on-time at the highest input"):
        assert r[name].status == PASS, (name, r[name])
    assert an.rail("V5V_BUCK").vnom == pytest.approx(5.32, rel=1e-2)


def test_lm74502_rail_dividers_and_pump(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.INPUT_PROTECTION, inputs(V24_F=(18.0, 24.0, 30.0)))
    vm = an.rail("VM")
    assert vm is not None and vm.vmax == pytest.approx(30.0)
    f = an.facts(an.board.parts["U8"])
    assert f["ov"]["up"].nom == pytest.approx(1.25 * (1 + 100 / 3.92), rel=1e-3)  # 33.1 V cut-off
    assert f["uvlo"]["up"].nom == pytest.approx(1.24 * 11, rel=1e-3)  # 13.6 V start
    assert [q.ref for q in f["fets"]] == ["Q1", "Q2"] or sorted(q.ref for q in f["fets"]) == ["Q1", "Q2"]
    r = rows(rep, "U8")
    assert r["over-voltage cut-off above the input range"].status == PASS
    assert r["over-voltage release above the input range"].status == WARN  # 27.6 V at the low corner
    assert r["UVLO start below the lowest input"].status == PASS
    assert r["charge pump capacitor (VCAP to VS)"].status == PASS
    # the 1 uF 25 V VCAP capacitor sits between VCAP and VS: the model says what is across it
    assert not any(x.status in (FAIL, WARN) and "C43" in x.name for x in rep.rows)


def test_lm74502_too_high_an_input_trips_the_cutoff(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.INPUT_PROTECTION, inputs(V24_F=(18.0, 24.0, 32.0)))
    assert rows(rep, "U8")["over-voltage cut-off above the input range"].status == FAIL


def test_ucc33420_and_iso1044(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.ISOLATED_CAN, inputs(V5V=(4.75, 5.0, 5.25), V3V3=(3.25, 3.3, 3.35)))
    iso = an.rail("V5V_ISO")
    assert iso is not None and (iso.vmin, iso.vnom, iso.vmax) == pytest.approx((4.8, 5.0, 5.2))
    u9, u1 = rows(rep, "U9"), rows(rep, "U1")
    assert u9["EN/FLT pull-up"].status == PASS  # 20 kohm
    assert u9["VCC capacitors"].status == PASS  # to GND_ISO
    assert u9["VINP range"].status == PASS
    assert u1["VCC2 bypass to GND_ISO"].status == PASS
    assert u1["bus termination on the board"].status == PASS
    # the ISO1044's VCC2 is checked against the UCC33420's rail
    assert not any(x.status == FAIL and "U1.VCC2" in (x.value + x.name) for x in rep.rows)


def test_ucc33420_sel_open_and_weak_pullup(tmp_path, loaded):
    parts = [p for p in blocks.ISOLATED_CAN if p["ref"] != "R15"]
    parts = [dict(p, pins={**p["pins"], "7": ("SEL", "SEL_OPEN")}) if p["ref"] == "U9" else p for p in parts]
    parts.append(blocks.part("R15", "10kΩ ±1% 100mW", "v_bus_bridge.r_en", {"2": "/v_bus_bridge/EN_FLT", "1": "V5V"}))
    an, rep = run(tmp_path, parts, inputs(V5V=(4.75, 5.0, 5.25), V3V3=(3.25, 3.3, 3.35)))
    u9 = rows(rep, "U9")
    assert u9["SEL strap"].status == FAIL
    assert u9["EN/FLT pull-up"].status == FAIL
    assert an.rail("V5V_ISO") is None


def test_drv8245_and_rp2354(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.MOTOR_MCU, inputs(VM=(18.0, 24.0, 30.0), V3V3=(3.25, 3.3, 3.35)))
    drv, mcu = rows(rep, "U6"), rows(rep, "U3")
    assert drv["IPROPI resistor"].status == PASS
    assert drv["nFAULT pull-up"].status == PASS
    assert drv["VM below the over-voltage shutdown"].status == PASS
    # IPROPI's 5.5 V clamp reaches GPIO26_ADC0 (IOVDD + 0.5 V abs max) through the 1 kohm filter resistor
    clamp = drv["IPROPI clamp against U3.GPIO26_ADC0"]
    assert clamp.status == WARN and "mA into" in clamp.value
    dvdd = an.rail("/mcu/DVDD")
    assert dvdd is not None and dvdd.vnom == pytest.approx(1.1)
    for name in ("core regulator inductor", "regulator output capacitance on DVDD", "VREG_AVDD RC filter",
                 "VREG_VIN and VREG_AVDD from one supply", "QSPI_IOVDD at 3.3 V for the internal flash"):
        assert mcu[name].status == PASS, (name, mcu[name])
    # the crystal hangs on the RP2354: the crystal checks find both models
    xt = [x for x in rep.rows if x.check == "crystals" and "ABM8-272-T3" in x.name]
    assert xt and any("load capacitance" in x.name for x in xt)
    # MCU GPIOs drive the DRV8245 logic inputs: no floating-input findings on them
    assert not any(x.status == FAIL and x.check == "opendrain" and "U6." in x.value for x in rep.rows)


def test_aqy212_led_current_and_output(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.SSR, inputs(V5V=(4.75, 5.0, 5.25), V24=(18.0, 24.0, 30.0)))
    r = rows(rep, "U1")
    assert r["LED current"].status == PASS  # 21 .. 29 mA
    assert r["voltage across the output"].status == PASS  # 30 V <= 48 V
    an, rep = run(tmp_path / "hi", blocks.SSR, inputs(V5V=(4.75, 5.0, 5.25), V24=(40.0, 48.0, 55.0)))
    assert rows(rep, "U1")["voltage across the output"].status == WARN


def test_lmr50410_fixed_output_and_checks(tmp_path, loaded):
    an, rep = run(tmp_path, blocks.BUCK_3V3, inputs(V5V=(4.6, 5.0, 5.4)))
    rail = an.rail("V3V3")
    assert (rail.vmin, rail.vnom, rail.vmax) == pytest.approx((3.25, 3.3, 3.35))  # Y3F, 7.5
    f = an.facts(an.board.parts["U2"])
    assert f["fsw"].nom == pytest.approx(2.1e6)
    r = rows(rep, "U2")
    for name in ("input voltage range", "EN", "bootstrap capacitor", "inductance against table 9-1",
                 "output capacitance against table 9-1", "input capacitance"):
        assert r[name].status == PASS, (name, r[name])
    _an, rep = run(tmp_path / "hi", blocks.BUCK_3V3, inputs(V5V=(30.0, 36.0, 40.0)))
    assert rows(rep, "U2")["input voltage range"].status == FAIL


def test_w5500_bias_parts_and_straps(tmp_path, loaded):
    _an, rep = run(tmp_path, blocks.ETHERNET, inputs(V3V3=(3.2, 3.3, 3.4)))
    r = rows(rep, "U3")
    for name in ("EXRES1 reference resistor", "TOCAP reference capacitor", "1V2O regulator capacitor", "VBG floating",
                 "RSVD pin 23", "PHY mode (PMODE[2:0])"):
        assert r[name].status == PASS, (name, r[name])
    assert "111" in r["PHY mode (PMODE[2:0])"].value
    assert r["RSTn power-on delay"].status == INFO
    wrong = [dict(p, value="12kΩ ±1% 100mW") if p["ref"] == "R6" else p for p in blocks.ETHERNET]
    _an, rep = run(tmp_path / "r", wrong, inputs(V3V3=(3.2, 3.3, 3.4)))
    assert rows(rep, "U3")["EXRES1 reference resistor"].status == FAIL


def test_tlp172am_led_current_through_a_low_side_switch(tmp_path, loaded):
    _an, rep = run(tmp_path, blocks.TERMINATION, inputs(V3V3=(3.25, 3.3, 3.35)))
    r = rows(rep, "U14")
    assert r["LED current"].status == PASS  # (3.25 - 1.4) / 333 .. (3.35 - 1.1) / 327: 5.6 .. 6.9 mA
    # the LED and its resistor pull the FET's drain up: no open-drain finding on the cathode net
    assert not any(x.status == FAIL and x.check == "opendrain" and "LED_K" in x.name for x in rep.rows)
    strong = [dict(p, value="68Ω ±1% 100mW") if p["ref"] == "R49" else p for p in blocks.TERMINATION]
    _an, rep = run(tmp_path / "s", strong, inputs(V3V3=(3.25, 3.3, 3.35)))
    assert rows(rep, "U14")["LED current"].status == FAIL  # up to 33 mA > 30 mA


def test_tvs_stand_off_and_schottky_reverse_voltage(tmp_path, loaded):
    _an, rep = run(tmp_path, blocks.DIODES, inputs(**{"/V24": (18.0, 24.0, 29.5), "V24": (18.0, 24.0, 29.5)}))
    assert rows(rep, "D7")["stand-off voltage"].status == FAIL  # SMBJ26A: 29.5 V > 26 V
    assert rows(rep, "D5")["stand-off voltage"].status == PASS  # SMCJ30A: 29.5 V <= 30 V
    assert rows(rep, "D12")["stand-off voltage"].status == PASS  # SMBJ33CA (Diodes): 29.5 V <= 33 V
    assert rows(rep, "D8")["reverse voltage"].status == PASS  # B340A
    _an, rep = run(tmp_path / "lo", blocks.DIODES, inputs(**{"/V24": (18.0, 24.0, 26.0), "V24": (18.0, 24.0, 26.0)}))
    assert rows(rep, "D7")["stand-off voltage"].status == PASS


def test_g2rl_coil_and_contacts(tmp_path, loaded):
    _an, rep = run(tmp_path, blocks.RELAY_PUMP, inputs(V24=(18.0, 24.0, 29.5)))
    r = rows(rep, "K2")
    assert r["coil voltage"].status == PASS  # 18 V >= 16.8 V must-operate
    # the coil is the pull-up of Q2's drain
    assert not any(x.status == FAIL and x.check == "opendrain" and "K_SW_COIL" in x.name for x in rep.rows)
    _an, rep = run(tmp_path / "lo", blocks.RELAY_PUMP, inputs(V24=(15.0, 24.0, 29.5)))
    assert rows(rep, "K2")["coil voltage"].status == FAIL
