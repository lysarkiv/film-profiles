# Film profiles

Film data for Lysarkiv's film simulation: copies of
[spektrafilm](https://github.com/andreavolpato/spektrafilm)'s film and paper
profiles and of [Negs](https://github.com/noahhaasis/negs)'s conversions,
put together as **film packs**. Lysarkiv installs a pack from Settings ▸ Add
Film Pack…; nothing here is built into the app.

The data is not ours. Each pack keeps its upstream licence files
unchanged, says what changed in `CHANGELOG.txt`, and records where every
file came from in `SOURCES.toml`. The profiles and presets are licensed CC
BY-SA 4.0. Two kinds of file are **not confirmed** yet: the enlarger
filter curves (manufacturers' measured curves that spektrafilm collected)
and the Arctic and Mallett spectral tables (no licence line of their own).
`SOURCES.toml` marks them `licence = "NOASSERTION"` and says why; Andrea
Volpato has been asked. These files are fine for our own private use and
testing; their licence must be confirmed (or the files replaced) before
any public release. Athanor's table is CC BY-SA 4.0. Film names only
describe the stock: no logos, and no suggestion that any maker endorses
this.

## Packs

| Pack | What's in it | Size |
|---|---|---|
| `packs/starter-1.0.0` | Portra 400, Gold 200 and Ektar 100 printed on Portra Endura; Provia 100F scanned; Double-X printed on 2302. Arctic 2026 (beta04) table, with neutral print filters solved again for Arctic. | 7.3 MB |
| `packs/spektrafilm-1.0.0` | All 31 spektrafilm profiles, unchanged. Arctic 2026 (beta04) and Mallett 2019 tables. | 17 MB |
| `packs/negs-stocks-0.22.1` | The 90 profiles Negs 0.22.1 ships: spektrafilm's 31 and 59 that Negs converted from Fotufilm or made from datasheets. Arctic, Mallett and Athanor 2027 tables. | 30 MB |

The starter pack is also attached as a zip to this repository's
[releases](https://github.com/tkjaer/film-profiles/releases).

There is **no Hanatos 2025 table** in any pack: it has no stated licence.
spektrafilm's and Negs's neutral print filters were tuned with it, so the
two larger packs say `neutral_solved_for = "hanatos2025"`; with the tables
they do carry, mid-grey prints slightly tinted until the app solves the
filters again (about 0.1 s per film and paper pair).

## Pack format, version 1

A pack is a folder, or a `.zip` holding exactly one such folder. The
folder is named `<id>-<version>`.

```
starter-1.0.0/
  pack.toml                           about the pack (below)
  SOURCES.toml                        where every file comes from, with its SHA-256
  CHANGELOG.txt                       every change from upstream
  SPEKTRAFILM_LICENSE.txt             upstream licence files, unchanged
  profiles/*.json                     spektrafilm profile format
  presets/couplers.toml               per-stock DIR coupler values
  presets/grain.toml                  per-stock grain values
  filters/neutral_print_filters.json  C, M, Y per paper, illuminant and film
  filters/heat_absorbing/schott/KG3.csv          enlarger lamp's heat filter
  filters/lens_transmission/canon/*.csv          enlarger lens (TH-KG3-L)
  filters/dichroics/thorlabs/filter_{c,m,y}.csv  optional measured dichroics
  luts/spectral_upsampling/*.npy + *.toml        spectral tables, optional
```

Apart from `pack.toml` and `SOURCES.toml`, every file follows
spektrafilm's own layout and file formats at the commit named in `model`, so the same code
reads spektrafilm's data folder and a pack. Other licence files (for
example `FOTUFILM_LICENSE.txt`) sit next to `SPEKTRAFILM_LICENSE.txt`.

**`pack.toml`:**

```toml
format = 1                         # this format; a reader refuses other numbers
id = "starter"                     # lower case letters, digits and "-"
version = "1.0.0"
name = "Starter films"             # shown in Settings
description = "..."
model = "spektrafilm-28bf883"      # model and data layout the files were written for
licence = "CC-BY-SA-4.0"           # SPDX, for the profiles; each file's own licence is in SOURCES.toml
credits = ["spektrafilm by Andrea Volpato, ... Licensed CC BY-SA 4.0. Modified by ..."]

[tables]
default = "arctic2026beta04"       # optional; a table identifier in this pack

[filters]
illuminant = "TH-KG3"              # enlarger lamp the neutral filters are for
neutral_solved_for = "arctic2026beta04"   # table the neutral filters were solved with
```

The `credits` lines are what an app shows for the pack (for example in an
About ▸ Credits screen). They follow the upstream licences' wording.

**`SOURCES.toml`** lists every other file in the pack:

```toml
format = 1

[[file]]
path = "profiles/kodak_portra_400.json"
sha256 = "…"
repository = "https://github.com/andreavolpato/spektrafilm"
commit = "28bf883e1672e884307edc75852549376e13644e"
source_path = "src/spektrafilm/data/profiles/kodak_portra_400.json"
authors = ["Andrea Volpato"]
licence = "CC-BY-SA-4.0"
copyright = "Copyright (c) 2026 Andrea Volpato. Licensed under CC BY-SA 4.0."
changed = false
```

A file made or changed here has `repository` set to this repository, no
`commit` (see this repository's history), `changed = true` with a
`change` line, and `derived_from`, `derived_from_commit` and
`derived_from_path` naming the upstream file. `note` adds anything else
worth knowing. `licence` is an SPDX identifier; `NOASSERTION` means the
licence is not confirmed, and then `licence_note` says why. An app should
show such a file's credit but make no licence claim for it.

**Rules for a reader:**

- Refuse a pack whose `format` is not 1, or whose `model` it doesn't
  support.
- Refuse a file that is not in `SOURCES.toml` or whose SHA-256 differs.
- Paths are relative, use `/`, and never contain `..`.
- If the table in use is not `neutral_solved_for`, solve the neutral
  filters again for that table instead of using the stored values.
- A film or paper without a neutral filter entry falls back to C 0, M 50,
  Y 50, as in spektrafilm.

## Making the packs

You need checkouts of the upstream projects at the pinned commits, and for
the starter's filters a Python environment with spektrafilm's runtime
dependencies (`numpy`, `scipy`, `colour-science`, `scikit-image`,
`matplotlib`, `opt-einsum`, `numba`, `OpenImageIO`, `pyfftw`, `rawpy`,
`exiv2`, `lensfunpy`).

| Upstream | Commit |
|---|---|
| spektrafilm, branch `experimental` | `28bf883e1672e884307edc75852549376e13644e` |
| Negs, tag `v0.22.1` | `f822008fb2a87f85e8ffcb58d3c22fcba6b16f4a` |
| Athanor | `64ce7c0313ecce074afcf529a268c5d8192e42fc` |

```sh
# 1. Solve the starter's neutral print filters for Arctic (about 10 s).
python tools/solve_neutral_filters.py SPEKTRAFILM/src arctic2026beta04 \
  packs/starter-1.0.0/filters/neutral_print_filters.json \
  kodak_portra_400:kodak_portra_endura kodak_gold_200:kodak_portra_endura \
  kodak_ektar_100:kodak_portra_endura kodak_doublex:kodak_portra_endura \
  kodak_portra_400:kodak_2302 kodak_gold_200:kodak_2302 \
  kodak_ektar_100:kodak_2302 kodak_doublex:kodak_2302

# 2. Copy the upstream files and write SOURCES.toml.
python tools/build_packs.py build --spektrafilm SPEKTRAFILM --negs NEGS --athanor ATHANOR

# 3. Check every pack (needs no checkouts).
python tools/build_packs.py check

# 4. Make a release zip; the same files always give the same zip.
python tools/build_packs.py zip packs/starter-1.0.0 dist
```

`build` refuses checkouts at other commits. The scripts in `tools/` are
GPL-3.0-or-later, like Lysarkiv. `pack.toml` and `CHANGELOG.txt`
are written by hand. Change a pack only by bumping its version, and record
the change in its `CHANGELOG.txt`.
