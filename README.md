# Film profiles

Film packs for Lysarkiv's film simulation. A pack holds film and paper
profiles, spectral tables and print filters, and you add it in the app.
None of this data is ours. It comes from the projects credited below, and
each pack keeps their licence files, a `CHANGELOG.txt` of every change and
a `SOURCES.toml` recording where each file came from.

## Packs

| Pack | What's in it | Size |
|---|---|---|
| `starter-1.1.0` | Portra 400, Gold 200 and Ektar 100 printed on Portra Endura; Provia 100F scanned; Double-X printed on 2302. Athanor 2027 table, with neutral print filters solved again for it. | 7.3 MB |
| `starter-1.0.0` | The same films with the Arctic table instead. Kept so looks made with it keep working. | 7.3 MB |
| `spektrafilm-1.0.0` | All 31 spektrafilm profiles, unchanged. Arctic and Mallett tables. | 17 MB |
| `negs-stocks-0.23.0-1df3b85-r2` | The 90 profiles Negs ships at commit `1df3b85` (after 0.23.0): spektrafilm's 31, and 59 that Negs converted from Fotufilm or made from datasheets. Athanor (the default), Arctic and Mallett tables. | 30 MB |

Athanor 2027 is the default table in the starter and Negs packs, because
its licence is clear (CC BY-SA 4.0). The spektrafilm pack mirrors
spektrafilm, so it keeps Arctic.

## Using a pack

1. Download a pack's zip from [Releases](../../releases), or clone this
   repository and use a folder in `packs/`.
2. In Lysarkiv's Settings, choose Add Film Pack… for a zip, or Add Pack
   Folder… for a folder. Lysarkiv checks every file before it installs
   the pack.

The pack's credits then show in Lysarkiv's About ▸ Credits.

## Credits

- **[spektrafilm](https://github.com/andreavolpato/spektrafilm)** by Andrea
  Volpato: the film model, 31 film and paper profiles, grain and coupler
  presets, neutral print filters and the Arctic 2026 table. CC BY-SA 4.0.
- **[Negs](https://github.com/noahhaasis/negs)** by Noah Haasis: 59 more
  profiles, converted from Fotufilm or prepared from manufacturers'
  datasheets with spektrafilm's profile-creation method. CC BY-SA 4.0.
- **[Fotufilm](https://fotufilm.com)** by MUAStudio Inc.: the film data
  behind Negs's conversions. CC BY-SA 4.0.
- **[Athanor 2027](https://github.com/alchemy-color/athanor)** by Paulo
  Cunha Martins - Alchemy Color: a spectral table. CC BY-SA 4.0.
- **Mallett 2019**: spektrafilm's tabulation of the spectral primary
  decomposition by Ian Mallett and Cem Yuksel (2019).
- **Enlarger filter curves**: the manufacturers' measured curves (Thorlabs,
  Schott, Canon), as collected by spektrafilm.

Film and paper names are their makers' trademarks, used only to say which
stock a profile simulates. No maker endorses this.

## Licence

The profiles, presets and neutral print filters are CC BY-SA 4.0, like the
data they come from, and so is the Athanor 2027 table. The licences of
the enlarger filter curves and of the Arctic and Mallett tables are not
confirmed yet: `SOURCES.toml` marks them `NOASSERTION` and makes no
licence claim for them. They are shared as spektrafilm shares them, and
Negs ships the same files. If you hold the rights to one of them and
would like it removed, write to `lysarkiv@tkjaer.anonaddy.com`.

The scripts in `tools/` are GPL-3.0-or-later, like Lysarkiv.

## Building the packs

You only need this to change a pack. It's tested on macOS (Apple silicon)
with [uv](https://docs.astral.sh/uv/) (`brew install uv`), which fetches
Python 3.13 if you don't have it.

Check every pack against its `SOURCES.toml` (no checkouts needed):

```sh
uv run tools/build_packs.py check
```

To rebuild, check out the upstream projects at the pinned commits:

| Upstream | Commit |
|---|---|
| spektrafilm, branch `experimental` | `28bf883e1672e884307edc75852549376e13644e` |
| Negs, `main` after tag `v0.23.0` | `1df3b859d331de5d9857b6674102c804321bd8b7` |
| Athanor | `64ce7c0313ecce074afcf529a268c5d8192e42fc` |

```sh
# 1. Solve the starter's neutral print filters for Athanor. spektrafilm
#    finds tables in its data folder, so copy Athanor's table there first.
#    The first run installs spektrafilm's dependencies and takes about a
#    minute. (Starter 1.0.0 was solved the same way with arctic2026beta04.)
cp ATHANOR/tables/athanor2027_reflectance_xy_tc.* \
  SPEKTRAFILM/src/spektrafilm/data/luts/spectral_upsampling/
uv run --group solve tools/solve_neutral_filters.py SPEKTRAFILM/src athanor2027 \
  packs/starter-1.1.0/filters/neutral_print_filters.json \
  kodak_portra_400:kodak_portra_endura kodak_gold_200:kodak_portra_endura \
  kodak_ektar_100:kodak_portra_endura kodak_doublex:kodak_portra_endura \
  kodak_portra_400:kodak_2302 kodak_gold_200:kodak_2302 \
  kodak_ektar_100:kodak_2302 kodak_doublex:kodak_2302

# 2. Copy the upstream files and write SOURCES.toml.
uv run tools/build_packs.py build --spektrafilm SPEKTRAFILM --negs NEGS --athanor ATHANOR

# 3. Make a release zip. The same files always give the same zip.
uv run tools/build_packs.py zip packs/starter-1.1.0 dist
```

`build` refuses checkouts at other commits. `pack.toml` and
`CHANGELOG.txt` are written by hand. Change a pack only by bumping its
version, and record the change in its `CHANGELOG.txt`: Lysarkiv installs
each version as its own folder and will not add a version it already has.
The Negs pack's version is Negs's version and commit; when only our own
files change, it gets `-r2`, `-r3` and so on. The pack format is
described in [docs/pack-format.md](docs/pack-format.md).
