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
