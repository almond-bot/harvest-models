"""Every sim model loads with circuit-synth's ``load_path``, its part.toml agrees with it, and nothing of a vendor's is here."""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

from circuit_synth.boardsim.netlist import Part
from circuit_synth.boardsim.parts import REGISTRY, external_models, find

from .conftest import SIM

FOLDERS = sorted(p.parent for p in SIM.glob("*/*/model.py"))
ALLOWED = {".py", ".toml", ".md"}


def model_of(folder: Path):
    """The registered model whose class lives in ``folder/model.py``."""
    for m in REGISTRY.models:
        mod = sys.modules.get(type(m).__module__)
        if mod is not None and Path(getattr(mod, "__file__", "")).resolve() == (folder / "model.py").resolve():
            return m
    return None


def part(mpn: str, value: str = "") -> Part:
    return Part(ref="U1", value=value or mpn, footprint="", address="u1", manufacturer="", mpn=mpn, dnp=False, sheet="")


def test_there_are_models():
    assert len(FOLDERS) >= 9


def test_every_folder_loads(loaded):
    loaded_files = {Path(k).resolve() for k in external_models()}
    for folder in FOLDERS:
        assert (folder / "model.py").resolve() in loaded_files, folder
        assert model_of(folder) is not None, f"{folder}: no @register'd PartModel"


def test_part_toml_matches_the_model(loaded):
    for folder in FOLDERS:
        rel = folder.relative_to(SIM).as_posix()
        d = tomllib.loads((folder / "part.toml").read_text())
        p, s, lic = d["part"], d["sim"], d["license"]
        assert p["id"] == rel, rel
        for key in ("name", "manufacturer", "category", "description"):
            assert p.get(key), f"{rel}: [part].{key}"
        assert s["kind"] == "boardsim" and s["model"] == "model.py" and s["pins"] == "pins.py", rel
        assert s["datasheet_url"].startswith("https://") and s.get("datasheet_doc") and s.get("datasheet_revision"), rel
        assert lic.get("license") and lic.get("distribution") == "ours", rel
        m = model_of(folder)
        assert list(m.mpn) == p["mpn"], f"{rel}: part.toml mpn {p['mpn']} != model {list(m.mpn)}"
        assert m.name == p["name"], rel
        assert s["fidelity"] == m.fidelity.kind, f"{rel}: fidelity {s['fidelity']} != {m.fidelity.kind}"
        assert m.fidelity.captures and m.fidelity.omits, f"{rel}: Fidelity needs captures and omits"
        assert m.doc and p.get("mpns_for"), rel


def test_mpn_patterns_match_their_mpns(loaded):
    for folder in FOLDERS:
        d = tomllib.loads((folder / "part.toml").read_text())
        want = model_of(folder)
        for mpn in d["part"]["mpns_for"]:
            got = find(part(mpn))
            assert got is want, f"{mpn}: found {got and got.name}, expected {want.name} ({folder.name})"


def test_pins_cite_their_data_sheet(loaded):
    for folder in FOLDERS:
        m = model_of(folder)
        assert m.pins, folder
        for spec in m.pins:
            assert spec.note, f"{folder.name} {spec.name}: every pin says where its numbers come from"
        text = (folder / "pins.py").read_text()
        assert re.search(r'^DOC = ".+"', text, re.M), folder
        assert "NOTES" in text, folder


def test_vendor_models_are_link_only():
    for t in SIM.glob("*/*/part.toml"):
        for vm in tomllib.loads(t.read_text())["sim"].get("vendor_models", []):
            assert vm["distribution"] == "link-only", t
            assert vm["url"].startswith("https://") and vm["terms_url"].startswith("https://"), t
            assert re.fullmatch(r"[0-9a-f]{64}", vm["sha256"]) and vm["size_bytes"] > 0, t


def test_no_vendor_files_committed():
    for f in SIM.rglob("*"):
        if f.is_file() and "__pycache__" not in f.parts and ".pytest_cache" not in f.parts:
            assert f.suffix in ALLOWED, f"{f}: only our .py / .toml / .md belong in sim/ (vendor models are link-only)"
