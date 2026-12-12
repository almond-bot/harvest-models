"""Small synthetic designs for the sim model tests: a KiCad netlist written from a table, plus sim/board.toml.

The same shape as circuit-synth's own boardsim tests: each part is (ref, value, address, pins, mpn), and
``pins`` maps a pin number to a net (the pin is then named by its number, as KiCad writes it for symbols whose
pins carry no name) or to (pin name, net).
"""

from __future__ import annotations

from pathlib import Path


def part(ref: str, value: str, address: str, pins: dict, mpn: str = "") -> dict:
    table = {str(num): ((str(num), p) if isinstance(p, str) else p) for num, p in pins.items()}
    return {"ref": ref, "value": value, "address": address, "pins": table, "mpn": mpn}


def netlist_text(parts: list[dict]) -> str:
    comps, nets = [], {}
    for p in parts:
        props = [f'(property (name "address") (value "{p["address"]}"))']
        if p["mpn"]:
            props.append(f'(property (name "Partnumber") (value "{p["mpn"]}"))')
        comps.append(f'(comp (ref "{p["ref"]}") (value "{p["value"]}") (footprint "") {" ".join(props)})')
        for number, (function, net) in p["pins"].items():
            nets.setdefault(net, []).append(
                f'(node (ref "{p["ref"]}") (pin "{number}") (pinfunction "{function}") (pintype "passive"))'
            )
    items = [f'(net (code "{i}") (name "{name}") {" ".join(nodes)})' for i, (name, nodes) in enumerate(nets.items(), 1)]
    return f'(export (version "E")\n (components\n  {chr(10).join(comps)})\n (nets\n  {chr(10).join(items)}))\n'


def inputs(**rails: tuple[float, float, float]) -> str:
    """board.toml [inputs] tables: name=(min, nom, max)."""
    out = []
    for name, (lo, nom, hi) in rails.items():
        key = name if name.isidentifier() else f'"{name}"'
        out.append(f'[inputs.{key}]\nmin = {lo}\nnom = {nom}\nmax = {hi}\nsource = "test"\n')
    return "\n".join(out)


def design(root: Path, parts: list[dict], toml: str = "") -> Path:
    """A design directory with a netlist and a sim/board.toml."""
    (root / "layouts" / "default").mkdir(parents=True, exist_ok=True)
    (root / "sim").mkdir(exist_ok=True)
    (root / "layouts" / "default" / "default.net").write_text(netlist_text(parts))
    (root / "sim" / "board.toml").write_text('title = "test"\nnetlist = "../layouts/default/default.net"\n' + toml)
    return root
