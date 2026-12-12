"""The behavioural and averaged SPICE models, each run on its block and held against its own data sheet figures."""

from __future__ import annotations

import pytest

from circuit_synth.boardsim import Analysis, Board, load_config
from circuit_synth.boardsim.spice import Corner, Deck
from circuit_synth.boardsim.spice import measure as m
from circuit_synth.boardsim.spice.runner import run

from . import blocks
from .conftest import needs_ngspice
from .netlist import design, inputs

pytestmark = needs_ngspice


def setup(tmp_path, parts, toml):
    cfg = load_config(design(tmp_path / "d", parts, toml))
    board = Board.load(cfg.netlist)
    return board, Analysis(board, cfg)


def simulate(deck, *analyses, save=()):
    return run(deck.text(analyses, save)).plot()


def test_lm74502_starts_after_its_charge_pump_and_cuts_off_on_over_voltage(tmp_path, loaded):
    board, an = setup(tmp_path, blocks.INPUT_PROTECTION, inputs(V24_F=(18.0, 24.0, 30.0)))
    f = an.facts(board.parts["U8"])
    deck = Deck(board, Corner())
    deck.include("input_protection.*", "bulk_cap_1")
    # 0 -> 24 V in 1 ms, then a surge to 40 V at 150 ms, back to 24 V at 170 ms
    deck.vsource("tb_in", "V24_F", "PWL(0 0 1m 24 150m 24 151m 40 170m 40 171m 24)")
    deck.rload("tb_load", "VM", 48.0)  # 0.5 A
    p = simulate(deck, ".tran 10u 260m", save=["v(vm)", "v(v24_f)", "v(/input_protection/gate)", "v(/input_protection/src)"])
    # equation 1: the gate driver starts after the pump has charged VCAP to its UVLO (t_drv_en), then the 60 uA
    # source slews the gate through the dV/dt capacitor
    t_on = m.cross(p, "vm", 12.0)
    assert f["t_drv_en"].lo < t_on
    assert m.at(p, "vm", 140e-3) == pytest.approx(24.0, abs=0.2)
    # over-voltage at 40 V (cut-off 33.1 V): the FETs open within a microsecond of the OV pin crossing its
    # threshold; the output stops near the cut-off and decays into the load (470 uF, 48 ohm: 23 ms)
    assert m.vmax(p, "vm", 150e-3, 170e-3) < f["ov"]["up"].hi + 1.0
    assert m.at(p, "vm", 160e-3) < m.at(p, "vm", 152e-3) - 5.0
    # back to 24 V: the gate is driven again (OV release 30.3 V typ) and the output returns
    assert m.at(p, "vm", 250e-3) == pytest.approx(24.0, abs=0.3)


def test_aqy212_switches_with_its_delays(tmp_path, loaded):
    board, an = setup(tmp_path, blocks.SSR, inputs(V5V=(4.75, 5.0, 5.25), V24=(18.0, 24.0, 30.0)))
    model = an.model(board.parts["U1"])
    deck = Deck(board, Corner())
    deck.include("ssr.*")
    deck.vsource("tb_v24", "V24", 24.0)
    deck.vsource("tb_v5", "V5V", "PWL(0 0 1m 0 1.001m 5 11m 5 11.001m 0)")
    p = simulate(deck, ".tran 5u 20m", save=["v(load)", "i(vu1_if)"])
    on = m.cross(p, "load", 12.0) - 1e-3
    off = m.cross(p, "load", 12.0, rising=False, after=11e-3) - 11e-3
    assert model.params["t_on"].typ * 0.8 < on < model.params["t_on"].typ * 1.3
    assert model.params["t_off"].typ * 0.5 < off < model.params["t_off"].typ * 2.0
    # on: Ron 0.34 ohm into 2.4 kohm, the load sees the input
    assert m.at(p, "load", 8e-3) == pytest.approx(24.0, rel=1e-3)
    # LED current from the diode fit: (5 V - VF) / 150 ohm, VF about 1.2 V at 25 mA
    i_led = abs(m.at(p, "i(vu1_if)", 8e-3))
    assert 0.02 < i_led < 0.03


def test_lmr51430_starts_at_its_enable_threshold(tmp_path, loaded):
    board, an = setup(tmp_path, blocks.BUCK, inputs(VM=(18.0, 24.0, 30.0)))
    part = board.parts["U1"]
    f = an.facts(part)
    deck = Deck(board, Corner())
    deck.include("buck.*")
    deck.vsource("tb_in", "VM", "PWL(0 0 6m 24)")  # 4 V/ms
    deck.rload("tb_load", "V5V_BUCK", 5.3)  # 1 A
    p = simulate(deck, ".tran 2u 20m", save=["v(v5v_buck)", "v(vm)"])
    start = m.cross(p, "v5v_buck", 0.1)
    # EN crosses 1.227 V at 7.48 V; the output leaves 0 V a start delay and a little soft start later (4 V/ms ramp)
    assert f["en_start"].nom < m.at(p, "vm", start) < f["en_start"].hi
    assert m.at(p, "v5v_buck", 19e-3) == pytest.approx(f["vout"].nom, rel=0.015)
    rise = m.cross(p, "v5v_buck", 0.9 * f["vout"].nom) - m.cross(p, "v5v_buck", 0.1 * f["vout"].nom)
    assert f["tss"].lo * 0.6 < rise < f["tss"].hi


def test_lmr50410_regulates_its_fixed_output(tmp_path, loaded):
    board, an = setup(tmp_path, blocks.BUCK_3V3, inputs(V5V=(4.6, 5.0, 5.4)))
    deck = Deck(board, Corner())
    deck.include("buck_3v3.*")
    deck.vsource("tb_in", "V5V", "PWL(0 0 1m 5)")
    deck.rload("tb_load", "V3V3", 3.3 / 0.8)  # 0.8 A
    p = simulate(deck, ".tran 2u 8m", save=["v(v3v3)"])
    assert m.at(p, "v3v3", 7.5e-3) == pytest.approx(3.3, rel=0.015)
    rise = m.cross(p, "v3v3", 0.9 * 3.3) - m.cross(p, "v3v3", 0.1 * 3.3)
    assert 0.5e-3 < rise < 3e-3  # tSS 1.8 ms typ


def test_tlp172am_closes_the_termination(tmp_path, loaded):
    board, an = setup(tmp_path, blocks.TERMINATION, inputs(V3V3=(3.25, 3.3, 3.35)))
    model = an.model(board.parts["U14"])
    deck = Deck(board, Corner())
    deck.include("can_0_term*")
    deck.vsource("tb_v3", "V3V3", 3.3)
    deck.vsource("tb_en", "CAN0_TERM_EN", "PWL(0 0 1m 0 1.001m 3.3 6m 3.3 6.001m 0)")
    deck.vsource("tb_h", "CAN0_H", 2.0)
    deck.vsource("tb_l", "CAN0_L", 0.0)
    p = simulate(deck, ".tran 5u 10m", save=["v(can0_term)", "i(vu14_if)"])
    # closed: 2 V across 120 ohm + RON (1 ohm typ): the switch side of the resistor sits near CAN0_L
    assert m.at(p, "can0_term", 5e-3) < 0.05
    assert m.at(p, "can0_term", 0.5e-3) > 1.9
    on = m.cross(p, "can0_term", 1.0, rising=False) - 1e-3
    assert 0.5 * model.params["t_on"].typ < on < model.params["t_on"].hi
    # LED current from the VF fit: (3.3 V - about 1.2 V) / 330 ohm
    assert 5e-3 < abs(m.at(p, "i(vu14_if)", 5e-3)) < 7.5e-3


def test_g2rl_pulls_in_on_the_charge_pump_and_drops_out_when_it_stops(tmp_path, loaded):
    board, an = setup(tmp_path, blocks.RELAY_PUMP, inputs(V24=(18.0, 24.0, 29.5)))
    deck = Deck(board, Corner())
    deck.include("k_sw*", "sw_en*")
    deck.vsource("tb_v24", "V24", 24.0)
    deck.vsource("tb_estop", "/ESTOP_OK", 24.0)
    deck.rload("tb_seal", "/SEAL_FEED", 2.4e3)
    # GPIO20: 10 kHz, 3.3 V, through its ~50 ohm driver, for 60 ms
    deck.vsource("tb_pump", "SW_EN_PUMP", "PULSE(0 3.3 1m 10n 10n 50u 100u 600)")
    p = simulate(deck, ".tran 2u 100m", save=["v(sw_en_gate)", "v(seal_feed)", "v(k_sw_coil)"])
    assert m.vmin(p, "sw_en_gate", 30e-3, 60e-3) > 2.0  # pumped gate holds Q2 on
    assert m.at(p, "seal_feed", 55e-3) == pytest.approx(24.0, abs=0.1)  # K2 pole A closed
    t_on = m.cross(p, "seal_feed", 12.0)
    assert t_on < 20e-3
    t_off = m.cross(p, "seal_feed", 12.0, rising=False, after=61e-3) - 61e-3
    assert t_off < 25e-3  # README: K2 drops within about 10 .. 20 ms of the pump stopping


def test_smbj26a_clamps_above_its_breakdown(tmp_path, loaded):
    board, an = setup(tmp_path, blocks.DIODES, inputs(**{"/V24": (18.0, 24.0, 29.5), "V24": (18.0, 24.0, 29.5)}))
    deck = Deck(board, Corner())
    deck.include("tvs_24v")
    deck.vsource("tb_src", "TB_SRC", 40.0)
    deck.add("Rtb_src tb_src " + deck.node("/V24") + " 100")
    p = simulate(deck, ".tran 1u 100u", save=["v(v24)"])
    assert 28.9 < m.at(p, "v24", 90e-6) < 32.0  # VBR 28.9 .. 31.9 V at 1 mA, about 0.1 A here
