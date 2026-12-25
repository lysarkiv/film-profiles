# SPDX-License-Identifier: GPL-3.0-or-later
"""Re-solve neutral print filters for a spectral table, with Python spektrafilm.

spektrafilm's neutral_print_filters.json was tuned with the Hanatos 2025
table. With another table, mid-grey no longer prints exactly neutral. This
one-off runs spektrafilm's own solver (solve_neutral_filter_shifts) for each
film and paper pair and writes new C, M, Y values (stored value + shift).
Shifts under 0.005 are rounding noise (B&W papers), so those pairs keep the
stored values unchanged.

Usage:
  python tools/solve_neutral_filters.py SPEKTRAFILM_SRC TABLE OUT.json FILM:PAPER ...

SPEKTRAFILM_SRC is the `src` folder of a spektrafilm checkout at the pinned
commit (experimental 28bf883). The log printed here is kept beside the pack
in CHANGELOG.txt.
"""
import copy
import json
import sys

import numpy as np


def main():
    src, table, out_path, *pairs = sys.argv[1:]
    sys.path.insert(0, src)
    import colour
    from spektrafilm import Simulator, digest_params, init_params
    from spektrafilm.runtime.print_balance import solve_neutral_filter_shifts
    from spektrafilm.utils.io import read_neutral_print_filters

    stored = read_neutral_print_filters()
    illuminant = "TH-KG3"

    def build(film, paper):
        p = init_params(film_profile=film, print_profile=paper)
        p.io.input_color_space = "sRGB"
        p.io.input_cctf_decoding = False
        p.io.output_color_space = "sRGB"
        p.io.output_cctf_encoding = False
        p.camera.auto_exposure = False
        p.camera.exposure_compensation_ev = 0.0
        p.settings.rgb_to_raw_method = table
        p.settings.use_enlarger_lut = False
        p.settings.use_scanner_lut = False
        p.debug.deactivate_spatial_effects = True
        p.debug.deactivate_stochastic_effects = True
        assert p.enlarger.illuminant == illuminant
        return p

    def grey_lab(params):
        rgb = Simulator(digest_params(copy.deepcopy(params))).process(np.full((2, 2, 3), 0.184))
        xyz = colour.RGB_to_XYZ(rgb.reshape(-1, 3)[:, :3].mean(0), colour.RGB_COLOURSPACES["sRGB"])
        return colour.XYZ_to_Lab(xyz / xyz[1] * 0.184 * 1.0)

    result = {}
    for pair in pairs:
        film, paper = pair.split(":")
        c0, m0, y0 = stored[paper][illuminant][film]
        p = build(film, paper)
        before = grey_lab(p)
        m, y = solve_neutral_filter_shifts(p)
        q = copy.deepcopy(p)
        q.enlarger.m_filter_shift = m
        q.enlarger.y_filter_shift = y
        after = grey_lab(q)
        # A B&W paper has no colour to balance; the solver then moves by
        # rounding noise only, so keep the stored values exactly.
        if abs(m) < 0.005 and abs(y) < 0.005:
            new = [c0, m0, y0]
        else:
            new = [round(c0, 4), round(m0 + m, 4), round(y0 + y, 4)]
        result.setdefault(paper, {}).setdefault(illuminant, {})[film] = new
        print(
            f"{film} on {paper}: stored C{c0:g} M{m0:g} Y{y0:g}; "
            f"shift M {m:+.2f} Y {y:+.2f}; new C{new[0]:g} M{new[1]:g} Y{new[2]:g}; "
            f"mid-grey a*,b* {before[1]:+.2f},{before[2]:+.2f} -> {after[1]:+.2f},{after[2]:+.2f}"
        )

    with open(out_path, "w") as f:
        json.dump(result, f, indent=4)
        f.write("\n")


if __name__ == "__main__":
    main()
