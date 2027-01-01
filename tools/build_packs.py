# SPDX-License-Identifier: GPL-3.0-or-later
"""Build, check and zip the film packs in packs/.

  python tools/build_packs.py build --spektrafilm DIR --negs DIR --athanor DIR
  python tools/build_packs.py check
  python tools/build_packs.py zip PACK_FOLDER OUT_DIR

build copies every upstream file from checkouts at the pinned commits below
(it refuses any other commit) and writes each pack's SOURCES.toml. Files made
in this repository (pack.toml, CHANGELOG.txt, re-solved filters) are left as
they are and only hashed.

check needs no checkouts. It reads every pack and fails if a file is missing
from SOURCES.toml, a hash differs, a Hanatos table is present, or pack.toml
is not format 1. A file whose licence is NOASSERTION (not confirmed) must
say why in licence_note.

zip writes PACK_FOLDER as OUT_DIR/<folder>.zip with fixed dates and file
order, so the same files always give the same zip, and prints its SHA-256.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKS = ROOT / "packs"
THIS_REPO = "https://github.com/lysarkiv/film-profiles"
CC = "CC-BY-SA-4.0"
# SPDX for "we make no claim": used where the licence is not yet confirmed.
UNCONFIRMED = "NOASSERTION"
CURVES_NOTE = ("Not confirmed. A manufacturer's measured curve, as collected in spektrafilm's data "
               "folder. SPEKTRAFILM_LICENSE.txt names only spektrafilm's profiles and their "
               "derivatives. Negs ships the same file.")
TABLE_NOTE = ("Not confirmed. The table has no licence line of its own. spektrafilm's README says "
              "its \"JSON profiles and LUTs\" are CC BY-SA 4.0, which may cover it. Negs ships the "
              "same file and credits it as CC BY-SA 4.0.")

UPSTREAM = {
    "spektrafilm": {
        "repository": "https://github.com/andreavolpato/spektrafilm",
        "commit": "28bf883e1672e884307edc75852549376e13644e",
        "data": "src/spektrafilm/data",
    },
    "negs": {
        "repository": "https://github.com/noahhaasis/negs",
        "commit": "1df3b859d331de5d9857b6674102c804321bd8b7",  # main after v0.23.0, with the credit fix
        "data": "data",
    },
    "athanor": {
        "repository": "https://github.com/alchemy-color/athanor",
        "commit": "64ce7c0313ecce074afcf529a268c5d8192e42fc",
        "data": "",
    },
}

VOLPATO = ["Andrea Volpato"]
VOLPATO_NEGS = ["Andrea Volpato", "Noah Haasis (Negs additions)"]
ATHANOR = ["Paulo Cunha Martins - Alchemy Color"]
OWN = ["Thomas Kjær Aabo"]

STARTER_PROFILES = [
    "kodak_portra_400", "kodak_gold_200", "kodak_ektar_100",
    "fujifilm_provia_100f", "kodak_doublex",
    "kodak_portra_endura", "kodak_2302",
]
ENLARGER = [
    ("filters/dichroics/thorlabs/filter_c.csv", "Thorlabs dichroic filter curves, as collected in spektrafilm. Optional: at 28bf883 the default enlarger uses analytic dichroics"),
    ("filters/dichroics/thorlabs/filter_m.csv", "Thorlabs dichroic filter curves, as collected in spektrafilm. Optional: at 28bf883 the default enlarger uses analytic dichroics"),
    ("filters/dichroics/thorlabs/filter_y.csv", "Thorlabs dichroic filter curves, as collected in spektrafilm. Optional: at 28bf883 the default enlarger uses analytic dichroics"),
    ("filters/heat_absorbing/schott/KG3.csv", "Schott KG3 heat-absorbing glass curve, as collected in spektrafilm"),
    ("filters/heat_absorbing/schott/info.txt", None),
    ("filters/lens_transmission/canon/canon_24_f28_is.csv", "Canon 24 mm f/2.8 IS lens transmission, as collected in spektrafilm"),
    ("filters/lens_transmission/canon/canon_24_f28_is_info.txt", None),
]
TABLE = "luts/spectral_upsampling/{}_reflectance_xy_tc.{}"
MALLETT_AUTHORS = ["Andrea Volpato (table)", "Ian Mallett and Cem Yuksel (method, 2019)"]


def copy(src, path, authors, upstream_path=None, note=None, licence=CC, licence_note=None):
    return {"kind": "copy", "src": src, "path": path, "upstream_path": upstream_path or path,
            "authors": authors, "note": note, "licence": licence, "licence_note": licence_note}


def unconfirmed(entry, why):
    entry.update(licence=UNCONFIRMED, licence_note=why)
    return entry


def made_here(path, authors, change=None, derived=None):
    return {"kind": "own", "path": path, "authors": authors, "change": change, "derived": derived}


def profile(src, name):
    return {"kind": "profile", "src": src, "path": f"profiles/{name}.json",
            "upstream_path": f"profiles/{name}.json"}


def spektrafilm_common(src, arctic=True):
    """Upstream files every pack built on spektrafilm 28bf883 carries."""
    files = [copy(src, "SPEKTRAFILM_LICENSE.txt", VOLPATO, upstream_path=(
        "license/SPEKTRAFILM_LICENSE.txt" if src == "spektrafilm" else "SPEKTRAFILM_LICENSE.txt"))]
    authors = VOLPATO if src == "spektrafilm" else VOLPATO_NEGS
    note = None if src == "spektrafilm" else "Negs's copy: upstream's entries unchanged, Negs entries added (see NEGS_CHANGELOG.txt)"
    files += [copy(src, "presets/couplers.toml", authors, note=note),
              copy(src, "presets/grain.toml", authors, note=note)]
    for path, note in ENLARGER:
        files.append(unconfirmed(copy(src, path, VOLPATO, note=note), CURVES_NOTE))
    if arctic:
        files += [unconfirmed(copy(src, TABLE.format("arctic2026beta04", ext), VOLPATO), TABLE_NOTE)
                  for ext in ("npy", "toml")]
    return files


def athanor_files(npy_src):
    """Athanor 2027 and its licence. The descriptor is always Negs's copy: Lysarkiv refuses
    two descriptors with different bytes for the same table, and the Negs pack ships that one."""
    npy = (copy("negs", TABLE.format("athanor2027", "npy"), ATHANOR,
                note="Same bytes as athanor commit 64ce7c0, tables/athanor2027_reflectance_xy_tc.npy")
           if npy_src == "negs" else
           copy("athanor", TABLE.format("athanor2027", "npy"), ATHANOR,
                upstream_path="tables/athanor2027_reflectance_xy_tc.npy"))
    return [
        npy,
        copy("negs", TABLE.format("athanor2027", "toml"), ATHANOR + ["Noah Haasis (comments)"],
             note="Athanor's descriptor with Negs's comments added"),
        copy("athanor", "ATHANOR_LICENSE-DATA.md", ATHANOR, upstream_path="LICENSE-DATA.md"),
    ]


def recipes(negs_profiles):
    starter = spektrafilm_common("spektrafilm")
    starter += [profile("spektrafilm", n) for n in STARTER_PROFILES]
    starter += [
        made_here("filters/neutral_print_filters.json", VOLPATO + OWN,
                  change="Re-solved for the Arctic 2026 (beta04) table with tools/solve_neutral_filters.py "
                         "(spektrafilm's solve_neutral_filter_shifts); only the starter pairs are kept",
                  derived=("spektrafilm", "filters/neutral_print_filters.json")),
        made_here("pack.toml", OWN), made_here("CHANGELOG.txt", OWN),
    ]

    # 1.1.0: Athanor 2027 instead of Arctic, filters solved again for it.
    starter_athanor = spektrafilm_common("spektrafilm", arctic=False) + athanor_files("athanor")
    starter_athanor += [profile("spektrafilm", n) for n in STARTER_PROFILES]
    starter_athanor += [
        made_here("filters/neutral_print_filters.json", VOLPATO + OWN,
                  change="Re-solved for the Athanor 2027 table with tools/solve_neutral_filters.py "
                         "(spektrafilm's solve_neutral_filter_shifts); only the starter pairs are kept",
                  derived=("spektrafilm", "filters/neutral_print_filters.json")),
        made_here("pack.toml", OWN), made_here("CHANGELOG.txt", OWN),
    ]

    full = spektrafilm_common("spektrafilm")
    full += [copy("spektrafilm", "filters/neutral_print_filters.json", VOLPATO)]
    full += [unconfirmed(copy("spektrafilm", TABLE.format("mallett2019", e), MALLETT_AUTHORS), TABLE_NOTE)
             for e in ("npy", "toml")]
    full += [profile("spektrafilm", n) for n in spektrafilm_profiles()]
    full += [made_here("pack.toml", OWN), made_here("CHANGELOG.txt", OWN)]

    negs = spektrafilm_common("negs")
    negs += [
        copy("negs", "filters/neutral_print_filters.json", VOLPATO_NEGS,
             note="Negs's copy: upstream's entries unchanged, Negs entries added (see NEGS_CHANGELOG.txt)"),
        copy("negs", "FOTUFILM_LICENSE.txt", ["MUAStudio Inc. (Fotufilm)"]),
        copy("negs", "NEGS_CHANGELOG.txt", ["Noah Haasis"], upstream_path="CHANGELOG.txt",
             note="Negs's record of its changes from spektrafilm and Fotufilm, unchanged"),
        made_here("pack.toml", OWN), made_here("CHANGELOG.txt", OWN),
    ]
    negs += athanor_files("negs")
    negs += [unconfirmed(copy("negs", TABLE.format("mallett2019", e), MALLETT_AUTHORS), TABLE_NOTE)
             for e in ("npy", "toml")]
    negs += [profile("negs", n) for n in negs_profiles]
    return {"starter-1.0.0": starter, "starter-1.1.0": starter_athanor,
            "spektrafilm-1.0.0": full, "negs-stocks-0.23.0-1df3b85-r2": negs}


_spektrafilm_dir = None


def spektrafilm_profiles():
    return sorted(p.stem for p in (_spektrafilm_dir / "profiles").glob("*.json"))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_head(repo):
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()


def profile_credit(path):
    meta = json.loads(Path(path).read_text())["metadata"]
    copyright_line = meta["copyright"]
    if "CC BY-SA 4.0" not in meta["license"]:
        sys.exit(f"{path}: licence is not CC BY-SA 4.0: {meta['license'][:80]}")
    if "MUAStudio" in copyright_line:
        authors = ["MUAStudio Inc. (Fotufilm)", "Noah Haasis (conversion for Negs)"]
    elif "Noah Haasis" in copyright_line:
        authors = ["Noah Haasis", "Andrea Volpato (method)"]
    elif "spektrafilm-rs contributors" in copyright_line:
        authors = ["spektrafilm-rs contributors"]
    elif "Andrea Volpato" in copyright_line:
        authors = VOLPATO
    else:
        sys.exit(f"{path}: unknown copyright line: {copyright_line}")
    return authors, copyright_line


def q(value):
    return json.dumps(value, ensure_ascii=False)


def write_sources(pack, entries):
    lines = [
        "# Where every file in this pack comes from. Written by tools/build_packs.py.",
        "# Files made in this repository have no commit: see the repository history.",
        "format = 1",
        "",
    ]
    for e in sorted(entries, key=lambda e: e["path"]):
        lines.append("[[file]]")
        lines.append(f"path = {q(e['path'])}")
        lines.append(f"sha256 = {q(sha256(pack / e['path']))}")
        if e["kind"] == "own":
            lines.append(f"repository = {q(THIS_REPO)}")
            if e["derived"]:
                src, upath = e["derived"]
                up = UPSTREAM[src]
                lines.append(f"derived_from = {q(up['repository'])}")
                lines.append(f"derived_from_commit = {q(up['commit'])}")
                lines.append(f"derived_from_path = {q(str(Path(up['data']) / upath))}")
        else:
            up = UPSTREAM[e["src"]]
            lines.append(f"repository = {q(up['repository'])}")
            lines.append(f"commit = {q(up['commit'])}")
            lines.append(f"source_path = {q(str(Path(up['data']) / e['upstream_path']))}")
        lines.append(f"authors = {q(e['authors'])}")
        lines.append(f"licence = {q(e.get('licence', CC))}")
        if e.get("licence_note"):
            lines.append(f"licence_note = {q(e['licence_note'])}")
        if e.get("copyright"):
            lines.append(f"copyright = {q(e['copyright'])}")
        lines.append(f"changed = {'true' if e['kind'] == 'own' and e['derived'] else 'false'}")
        if e.get("change"):
            lines.append(f"change = {q(e['change'])}")
        if e.get("note"):
            lines.append(f"note = {q(e['note'])}")
        lines.append("")
    (pack / "SOURCES.toml").write_text("\n".join(lines))


def build(args):
    global _spektrafilm_dir
    dirs = {"spektrafilm": args.spektrafilm, "negs": args.negs, "athanor": args.athanor}
    for name, repo in dirs.items():
        head = git_head(repo)
        if head != UPSTREAM[name]["commit"]:
            sys.exit(f"{name} checkout is at {head}, expected {UPSTREAM[name]['commit']}")
    data = {k: Path(v) / UPSTREAM[k]["data"] for k, v in dirs.items()}
    _spektrafilm_dir = data["spektrafilm"]
    negs_profiles = sorted(p.stem for p in (data["negs"] / "profiles").glob("*.json"))

    for folder, entries in recipes(negs_profiles).items():
        pack = PACKS / folder
        keep = {e["path"] for e in entries if e["kind"] == "own"}
        for f in sorted(pack.rglob("*")) if pack.exists() else []:
            rel = f.relative_to(pack).as_posix()
            if f.is_file() and rel not in keep and rel != "SOURCES.toml":
                f.unlink()
        for e in entries:
            dest = pack / e["path"]
            if e["kind"] == "own":
                if not dest.exists():
                    sys.exit(f"{folder}/{e['path']} is made in this repository but is missing")
                continue
            src = data[e["src"]] / e["upstream_path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            if e["kind"] == "profile":
                e["authors"], e["copyright"] = profile_credit(src)
        for d in sorted(pack.rglob("*"), reverse=True):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        write_sources(pack, entries)
        print(f"{folder}: {len(entries)} files")


def check(_args):
    failed = []
    for pack in sorted(p for p in PACKS.iterdir() if p.is_dir()):
        meta = tomllib.loads((pack / "pack.toml").read_text())
        if meta.get("format") != 1:
            failed.append(f"{pack.name}: pack.toml format is not 1")
        if pack.name != f"{meta['id']}-{meta['version']}":
            failed.append(f"{pack.name}: folder is not <id>-<version>")
        sources = tomllib.loads((pack / "SOURCES.toml").read_text())["file"]
        listed = {f["path"]: f for f in sources}
        present = {f.relative_to(pack).as_posix() for f in pack.rglob("*") if f.is_file()}
        present.discard("SOURCES.toml")
        for path in sorted(present - listed.keys()):
            failed.append(f"{pack.name}: {path} is not in SOURCES.toml")
        for path in sorted(listed.keys() - present):
            failed.append(f"{pack.name}: {path} is in SOURCES.toml but missing")
        for path in sorted(present & listed.keys()):
            if sha256(pack / path) != listed[path]["sha256"]:
                failed.append(f"{pack.name}: {path} does not match its SHA-256")
        for path, f in sorted(listed.items()):
            if f.get("licence") == UNCONFIRMED and not f.get("licence_note"):
                failed.append(f"{pack.name}: {path} has no confirmed licence and no licence_note")
        for path in sorted(present):
            if "hanatos" in path.lower():
                failed.append(f"{pack.name}: {path} is a Hanatos table, which has no stated licence")
        for required in ("pack.toml", "CHANGELOG.txt", "SPEKTRAFILM_LICENSE.txt",
                         "presets/couplers.toml", "presets/grain.toml",
                         "filters/neutral_print_filters.json"):
            if required not in present:
                failed.append(f"{pack.name}: {required} is missing")
        tables = {tomllib.loads((pack / p).read_text())["identifier"]
                  for p in present if p.startswith("luts/spectral_upsampling/") and p.endswith(".toml")}
        default = meta.get("tables", {}).get("default")
        if default and default not in tables:
            failed.append(f"{pack.name}: default table {default} is not in the pack")
        size = sum((pack / p).stat().st_size for p in present) + (pack / "SOURCES.toml").stat().st_size
        print(f"{pack.name}: {len(present) + 1} files, {size / 1e6:.1f} MB")
    for f in failed:
        print("FAIL", f)
    sys.exit(1 if failed else 0)


def make_zip(args):
    pack = Path(args.pack).resolve()
    out = Path(args.out) / f"{pack.name}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(p for p in pack.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(f"{pack.name}/{f.relative_to(pack).as_posix()}", (2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes(), compresslevel=9)
    print(f"{out}  {out.stat().st_size / 1e6:.1f} MB  sha256 {sha256(out)}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--spektrafilm", required=True)
    b.add_argument("--negs", required=True)
    b.add_argument("--athanor", required=True)
    b.set_defaults(func=build)
    sub.add_parser("check").set_defaults(func=check)
    z = sub.add_parser("zip")
    z.add_argument("pack")
    z.add_argument("out")
    z.set_defaults(func=make_zip)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
