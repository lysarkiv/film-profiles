# Film pack format, version 1

This is the format Lysarkiv reads when you add a film pack.

A pack is a folder, or a `.zip` holding exactly one such folder. The
folder is named `<id>-<version>`.

```
starter-1.1.0/
  pack.toml                           about the pack (below)
  SOURCES.toml                        where every file comes from, with its SHA-256
  CHANGELOG.txt                       every change from upstream
  SPEKTRAFILM_LICENSE.txt             upstream licence files, unchanged
  ATHANOR_LICENSE-DATA.md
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
example `FOTUFILM_LICENSE.txt` or
`ATHANOR_LICENSE-DATA.md`) sit next to `SPEKTRAFILM_LICENSE.txt`.

**`pack.toml`:**

```toml
format = 1                         # this format; a reader refuses other numbers
id = "starter"                     # lower case letters, digits and "-"
version = "1.1.0"
name = "Starter films"             # shown in Settings
description = "..."
model = "spektrafilm-28bf883"      # model and data layout the files were written for
licence = "CC-BY-SA-4.0"           # SPDX, for the profiles; each file's own licence is in SOURCES.toml
credits = ["spektrafilm by Andrea Volpato, ... Licensed CC BY-SA 4.0. Modified by ..."]

[tables]
default = "athanor2027"            # optional; a table identifier in this pack

[filters]
illuminant = "TH-KG3"              # enlarger lamp the neutral filters are for
neutral_solved_for = "athanor2027"   # table the neutral filters were solved with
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

## Spectral tables and neutral filters

The starter and Negs packs use **Athanor 2027** by default. Its licence
is clear (CC BY-SA 4.0), while Arctic 2026 (beta04) has no licence line of
its own. Athanor uses the same file format as Arctic. Lysarkiv treats two
tables with the same `.npy` as one table, and refuses them if their
`.toml` files differ, so every pack ships the same Athanor descriptor
(Negs's copy, with comments).

There is **no Hanatos 2025 table** in any pack: it has no stated licence.
spektrafilm's and Negs's neutral print filters were tuned with it, so the
two larger packs say `neutral_solved_for = "hanatos2025"`; with the tables
they do carry, mid-grey prints slightly tinted until the app solves the
filters again (about 0.1 s per film and paper pair).
