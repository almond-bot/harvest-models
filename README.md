# harvest-models

A catalog of 3D models for [Harvest](https://github.com/almond-bot/harvest) designs: Stereolabs
cameras, compute and accessories; DAMIAO and MyActuator robot actuators; and standard metric
fasteners. It is **link-only**: it holds metadata, previews and download links, not the vendors'
files.

- **Vendor models** (Stereolabs, DAMIAO, MyActuator) are listed with the vendor's own download
  URL, the file's sha256 and size. Harvest downloads a file from that URL the first time you use
  the part, checks the hash, and caches it on your machine (`~/.harvest/library/cache/`). Nothing
  here is a copy of a vendor file.
- **Fasteners** (socket, button and flat head screws, set screws, nuts, nylon lock nuts,
  coupling nuts, washers) are generated from the ISO/DIN standards' dimension tables by Harvest's
  fastener generator (build123d). Their STEP files are committed. Belmetric product pages are
  listed as places to buy them, with Belmetric's SKU, material and finish.
- **Simulation models** (`sim/`) are part models of ICs, diodes and relays for circuit-synth's board
  simulator (`cs sim`): pin data, configuration checks and, for power, protection and switching
  parts, behavioural SPICE. They are
  our transcriptions of the manufacturers' data sheets and our code. Vendor SPICE / IBIS models are
  only linked, with their hash.

<!-- stats:start -->

Generated 2026-12-12: **269 parts**: 111 vendor parts linked (1001 MB of vendor STEP, downloaded on use, not stored here) and 158 generated standard fasteners (7.0 MB of STEP, committed).

| source | parts | vendor files (linked) | categories |
|---|---:|---:|---|
| damiao | 31 | 336 MB | actuators 28, modules 2, sensors 1 |
| fasteners (generated) | 158 | none (generated) | button-head-screws 37, coupling-nuts 3, flat-head-screws 32, nuts 13, set-screws 30, socket-head-cap-screws 37, washers 6 |
| myactuator | 38 | 308 MB | actuators 38 |
| stereolabs | 42 | 356 MB | cables 6, capture-cards 4, compute 5, mono-cameras 12, mounts 1, stereo-cameras 14 |

**20 simulation models** (`sim/`, ours, for circuit-synth's `cs sim`; 6 vendor SPICE / IBIS / SIMPLIS models linked, not stored here).

| manufacturer | models | fidelity |
|---|---:|---|
| Abracon | 1 | ABM8-272-T3 (pin data) |
| Diodes Incorporated | 1 | SMBJ33CA-13-F (data sheet fit) |
| Littelfuse | 3 | SMBJ26A (data sheet fit), SMBJ33CA (data sheet fit), SMCJ30A (data sheet fit) |
| Omron | 1 | G2RL-2 DC24 (behavioural) |
| Panasonic | 1 | AQY212GS (behavioural) |
| Raspberry Pi | 1 | RP2354 (pin data) |
| Texas Instruments | 7 | DRV8245-Q1 (pin data), ISO1044 (pin data), LM74502-Q1 (behavioural), LMR50410-Q1 (averaged), LMR51430 (averaged), TLV755P (pin data), UCC33420-Q1 (pin data) |
| Toshiba | 1 | TLP172AM (behavioural) |
| Vishay | 1 | B340A (data sheet fit) |
| WIZnet | 1 | W5500 (pin data) |
| onsemi | 2 | 1N4148WS (data sheet fit), BAT54S (data sheet fit) |

<!-- stats:end -->

## Using it with Harvest

```sh
harvest library catalog add https://github.com/almond-bot/harvest-models.git   # or a local clone / folder
harvest library search "zed x mini"                 # vendor parts: "downloads on first use (12.3 MB from cdn.sanity.io)"
harvest library search "iso 4762 m3" --category fastener
harvest library use harvest-models:stereolabs/stereo-cameras/zed-x-mini-wide-lens   # downloads, verifies, copies into parts/
harvest library fetch --all --vendor stereolabs     # download ahead of time (e.g. before going offline)
```

Harvest's Library tab shows the same parts with a download badge, a Download button with
progress, and the standard of each generated fastener ("ISO 4762 · generated").

When a download fails: a changed file is refused ("the vendor changed this file"; accept it
with `harvest library fetch <part> --accept-changed`, which pins the new hash in your library);
a blocked or dead link explains where to get the file by hand, and
`harvest library fetch <part> --file <path>` checks and caches what you downloaded.

## Simulation models

`sim/<manufacturer>/<part-family>/` holds models of ICs, diodes and relays for the board simulator of
[circuit-synth](https://github.com/almond-bot-research/circuit-synth) (`cs sim check`, `cs sim analog`).
circuit-synth has models of many parts built in; these cover ICs it does not, written the same way.

| file | contents |
|---|---|
| `pins.py` | `DOC` (data sheet number and revision) and `PINS`: per pin its kind, operating range and absolute maximum, logic levels (numbers or expressions of the part's supply pins), decoupling, internal pulls, and a note citing the table or section each number comes from. `NOTES` lists what else the data sheet says and what it leaves out: a limit the data sheet does not give is never guessed, the note says so |
| `model.py` | a registered `PartModel`: name, MPN patterns, summary, the pins, `Param.of(min, typ, max, source)` parameters, and a `Fidelity` saying what it captures and omits. Where the data sheet supports it: the rails the part makes, facts computed from the netlist (dividers, straps, components) and checks against the data sheet; a SPICE model for some power parts |
| `part.toml` | `[part]` id, name, manufacturer, `mpn` patterns, `mpns_for` (part numbers it was tested on), category; `[sim]` kind (`boardsim`), fidelity, data sheet URL, number and revision, and `[[sim.vendor_models]]`; `[license]` |

**Fidelity** (also printed by `cs sim models`): `pin data` (pins, rails and configuration checks, no
SPICE), `behavioural` (a SPICE model of the part's comparators, timers, switches and drives, each
threshold and delay a corner parameter from the data sheet), `averaged` (circuit-synth's averaged
converter model with the part's own parameters), `data sheet fit` (a diode: a SPICE diode fitted through
the data sheet's forward-voltage points, capacitance and breakdown, with circuit-synth's diode checks
of reverse or stand-off voltage, forward drop and leakage).

**Licence.** `pins.py` and `model.py` are ours (MIT): facts transcribed from the public data sheets
and the code around them. The data sheets are not copied here. Vendor simulation models (TI PSpice,
IBIS, SIMPLIS) are listed under `[[sim.vendor_models]]` with their URL, sha256, size and the vendor's
terms, `distribution = "link-only"`; they are never committed, and the circuit-synth models do not
use them.

**Use.** Point circuit-synth at the folder (circuit-synth's own models win when both match a part):

```sh
CS_SIM_MODEL_PATH=/path/to/harvest-models/sim cs sim check designs/my_board
cs sim models                                      # lists them with their fidelity
```

With Harvest: `harvest sim run` and the Simulate panel pass these models to `cs sim` themselves.
`harvest library sim-models` lists the models of every enabled catalog, your library's
`sim/` and the project's `sim_models/`; `--paths` prints those folders for `CS_SIM_MODEL_PATH`
(`harvest.library.sim_models.sim_model_paths()` in Python); library search marks parts that have a
model (`harvest library search --sim`, a "sim model" badge in the Library tab). A part without a model is not checked by the simulator;
write one in this format (copy a folder of the same kind of part) and open a pull request.

Checking them (circuit-synth's environment, the Almond fork with `CS_SIM_MODEL_PATH`):

```sh
uv run --project <circuit-synth> python scripts/check_sim_models.py [--designs ~/circuits-py/designs]
```

loads every model with circuit-synth's `load_path`, checks each `part.toml` against its model and
its MPN patterns against `mpns_for`, runs each model on a block of a real design (sim/tests/blocks.py)
and the SPICE models under ngspice, and with `--designs` runs `cs sim check` on copies of the designs
that have a `sim/board.toml`.

## Terms

The vendors publish these models as free design downloads; none of them attaches a CAD licence
that allows redistribution, and the store terms (Stereolabs, aifitlab) forbid reproducing site
content without permission. This catalog therefore does not redistribute anything: it records
where each vendor publishes its file and what that file's hash is, and Harvest fetches it from
the vendor for the user, the same as downloading it from the vendor's page. Every `part.toml`
keeps the vendor's terms URL, the relevant clause and `distribution = "link-only"` under
`[license]`.

| vendor | files come from | terms |
|---|---|---|
| Stereolabs | `cdn.sanity.io` links published on [stereolabs.com/3dmodels](https://www.stereolabs.com/en-us/3dmodels) and the docs' specification pages | [store terms](https://store.stereolabs.com/policies/terms-of-service) |
| DAMIAO | `cdn.shopify.com` links on [aifitlab.com](https://aifitlab.com/collections/damiao) product pages; four models from DAMIAO's public [Gitee repositories](https://gitee.com/kit-miao/damiao) | [aifitlab terms](https://aifitlab.com/policies/terms-of-service); Gitee: no licence file |
| MyActuator | `cdn.shopify.com` links on [aifitlab.com](https://aifitlab.com/collections/myactuator) product pages | [aifitlab terms](https://aifitlab.com/policies/terms-of-service) |
| Fasteners | generated from ISO 4762, ISO 7380-1, DIN 7991, ISO 4026, ISO 4029, DIN 934, DIN 985, DIN 6334 and ISO 7089 dimensions | free to use and share; Belmetric's CAD files are not used, only its product pages are linked |

## Layout

```
<vendor>/<category>/<part-slug>/        stereolabs/, damiao/, myactuator/
    part.toml                           metadata + [model] url, sha256, size_bytes (no model file)
    .harvest/preview.png                256 px isometric render (Harvest's renderer)
fasteners/<category>/<standard-size>/   generated, e.g. fasteners/socket-head-cap-screws/iso-4762-m3x10/
    <slug>.step                         the generated model (threads cosmetic: shank / bore at the nominal diameter)
    part.toml                           [model] generator + params, [purchase] options (Belmetric SKUs)
    .harvest/preview.png
index.json                              every part (search index), aliases for moved parts, and sim_models
link-check.json                         the last scripts/check-links.py run
sim/<manufacturer>/<part-family>/       simulation models for circuit-synth (see "Simulation models")
    pins.py  model.py  part.toml
sim/tests/                              their tests (scripts/check_sim_models.py)
unavailable.json                        what could not be collected, per source, and why
scripts/                                collect, fasteners, thumbs, verify, check-links, check_sim_models
downloads/                              (git-ignored) vendor files fetched by collect.py, to hash and render them
```

### part.toml

The Harvest part schema (Harvest `docs/parts.md`, "Remote and generated models"):

| table | contents |
|---|---|
| `[part]` | name, vendor, mpn, manufacturer, description, category (Harvest's: camera, actuator, fastener, ...), subcategory (this catalog's folder), product_url, source |
| `[model]` link-only | `file` (the vendor's file name), `url` (the vendor's download link), `sha256`, `size_bytes`; `archive_member` (+ `archive_sha256`) when the link is a zip; variants as `extra_files`, `extra_urls`, `extra_sha256`, `extra_size_bytes`, `extra_archive_members`; from the last render: units, bodies, bbox_mm, size_mm, thumbnail |
| `[model]` generated | `file`, `generator = "fastener"`, `generator_version`, `params = { standard, size, pitch, length, threads }`, sha256, bbox_mm, size_mm, thumbnail |
| `[purchase]` | `options = [{ vendor, sku, url, material, finish, datasheet, drawing }]` (fasteners) |
| `[datasheet]` | url, docs (links only) |
| `[license]` | license, attribution, model_url, terms_url, terms_quote, redistribution (the vendor's stance), distribution (`link-only`), assessment |
| `[catalog]` | source_url, source_page, distributor, downloaded, checked, tags; `replaces` (fasteners: the Belmetric part paths they replace, also in index.json `aliases`) |
| `[specs]` | key specs: dimensions and mass (cameras/compute); torque, voltage, ratio, speed, current, mass (actuators); standard, size, pitch, length and head/nut dimensions (fasteners) |

Fastener frame: Z is the screw axis; socket and button heads sit on z = 0 with the shank down to
z = -length; countersunk and set screws have their top at z = 0; nuts and washers sit on z = 0.

## Refreshing

```sh
python3 scripts/collect.py                    # vendor links: re-discover, download new/changed files into downloads/, write part.toml
python3 scripts/collect.py --recheck          # re-download and compare hashes (updates the pins)
python3 scripts/thumbs.py                     # previews for vendor parts (needs uv + a Harvest checkout)
uv run --project <harvest>/engine python scripts/fasteners.py [--force]   # generated fasteners + previews
python3 scripts/check-links.py [--pages]      # one GET (first 1 KB) per link: ok / changed / blocked / dead
python3 scripts/verify.py [--generated]       # metadata, pins, downloads/ hashes, tracked files, sim/ metadata
uv run --project <circuit-synth> python scripts/check_sim_models.py   # sim models against circuit-synth
```

Politeness: one request at a time, at least 1.5 s between requests per host (5 s for aifitlab,
10 s for Belmetric, its robots.txt Crawl-delay), a descriptive User-Agent, nothing behind a login,
lead form, captcha or bot check. Stereolabs models offered only through a form are listed in
`unavailable.json`.
