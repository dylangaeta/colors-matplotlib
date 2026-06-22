#!/usr/bin/env python3
# Dylan Gaeta
# CIRES / NOAA Global Monitoring Laboratory
#
# Color tile reference cards for matplotlib named colors.
# Each tile is filled with the color; name and hex overlaid top-left.
# CSS4 (148): NCOLS chosen for ~16:9 laptop fit.
# XKCD (949): 13-column scrollable layout.
# Output: Figures/matplotlib_colors_CSS4.pdf, Figures/matplotlib_colors_XKCD.pdf

import os
import math
import colorsys
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

FIGDIR   = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Figures')

TILE_W   = 1.20   # inches
TILE_H   = 0.54   # inches
MARGIN   = 0.15   # outer margin inches
FONTSIZE_NAME = 6.0
FONTSIZE_HEX  = 5.5
TEXT_PAD = 0.06   # inset from tile edge

_FILTER_WORDS = {'ugly', 'puke', 'shit', 'poop', 'piss', 'snot', 'vomit', 'booger', 'poo'}


def _sort_key(hex_):
    r, g, b = mcolors.to_rgb(hex_)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.08:
        return (10, 0, l)
    return (round(h * 18) / 18, h, l)


def _text_color(hex_):
    r, g, b = mcolors.to_rgb(hex_)
    lum = 0.299*r + 0.587*g + 0.114*b
    return 'white' if lum < 0.55 else 'black'


def build_entries(color_dict):
    items = []
    for n, c in color_dict.items():
        if any(w in n.lower() for w in _FILTER_WORDS):
            continue
        items.append((n, mcolors.to_hex(c)))
    return sorted(items, key=lambda x: _sort_key(x[1]))


def _best_ncols_laptop(n, target_ratio=16/9):
    best_nc, best_err = 1, 1e9
    for nc in range(2, min(n, 40) + 1):
        nr    = math.ceil(n / nc)
        fig_w = nc * TILE_W + 2 * MARGIN
        fig_h = nr * TILE_H + 2 * MARGIN + 0.3
        err   = abs(fig_w / fig_h - target_ratio)
        if err < best_err:
            best_err, best_nc = err, nc
    return best_nc


def make_pdf(entries, title, outpath, ncols, col_major=False):
    n     = len(entries)
    nrows = math.ceil(n / ncols)
    fig_w = ncols * TILE_W + 2 * MARGIN
    fig_h = nrows * TILE_H + 2 * MARGIN + 0.3

    fig = plt.figure(figsize=(fig_w, fig_h))
    ax  = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, fig_w)
    ax.set_ylim(0, fig_h)
    ax.axis('off')

    ax.text(fig_w / 2, fig_h - MARGIN * 0.4,
            title, fontsize=10, fontweight='bold',
            ha='center', va='top', fontfamily='monospace')

    for idx, (name, hex_) in enumerate(entries):
        col = idx // nrows if col_major else idx % ncols
        row = idx  % nrows if col_major else idx // ncols
        x0  = MARGIN + col * TILE_W
        y0  = fig_h - MARGIN - 0.3 - (row + 1) * TILE_H

        ax.add_patch(plt.Rectangle(
            (x0, y0), TILE_W, TILE_H,
            facecolor=hex_, edgecolor='#888888', linewidth=0.3, zorder=1))

        tc = _text_color(hex_)
        ax.text(x0 + TEXT_PAD, y0 + TILE_H - TEXT_PAD,
                hex_, fontsize=FONTSIZE_HEX, va='top', ha='left',
                fontfamily='monospace', color=tc, zorder=2)
        ax.text(x0 + TEXT_PAD, y0 + TEXT_PAD,
                name, fontsize=FONTSIZE_NAME, va='bottom', ha='left',
                fontfamily='monospace', color=tc, zorder=2)

    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    fig.savefig(outpath, dpi=150, bbox_inches='tight', pad_inches=0.05)
    plt.close(fig)
    print(f'Saved: {outpath}  ({ncols} cols × {nrows} rows, {fig_w:.1f}×{fig_h:.1f} in)')


# HSL color wheel: primaries at 0°(red), 120°(green), 240°(blue);
# secondaries at 60°(yellow), 180°(cyan), 300°(magenta).
# Category boundaries fall at the midpoints between primaries/secondaries (every 30°).
# Overlap = 15° = half the 30° standard interval.
_OV = 10/360

# Core boundaries (no overlap) — warm/cool derived from these
_WARM_HI = 90/360   # yellows/greens:  midpoint between yellow(60°) and yellow-green(90°)
_COOL_HI = 330/360  # purples/reds:    midpoint between magenta(300°) and red(360°/0°)

XKCD_FAMILIES = [
    ('reds',    (_COOL_HI, 1.0, 0.0, 30/360)),           # 330–30°  (center: 0°/red)
    ('oranges', ( 30/360 - _OV,  60/360 + _OV)),         # 15–75°   (center: 30°/orange)
    ('yellows', ( 60/360 - _OV,  90/360 + _OV)),         # 45–105°  (center: 60°/yellow)
    ('greens',  ( 90/360 - _OV, 180/360 + _OV)),         # 75–195°  (center: 120°/green; includes cyan)
    ('blues',   (180/360 - _OV, 270/360 + _OV)),         # 165–285° (center: 240°/blue; includes cyan)
    ('purples', (270/360 - _OV, _COOL_HI)),              # 255–330° (center: 300°/magenta)
]


def _in_family(h, bounds):
    if len(bounds) == 4:  # wrapped range (reds)
        lo1, hi1, lo2, hi2 = bounds
        return h >= lo1 or h < hi2
    lo, hi = bounds
    return lo <= h < hi


def make_family_pdfs(xkcd_entries):
    included_hexes = set()

    for family, bounds in XKCD_FAMILIES:
        entries_full = []
        for name, hex_ in xkcd_entries:
            r, g, b = mcolors.to_rgb(hex_)
            h, lv, s = colorsys.rgb_to_hls(r, g, b)
            if s < 0.15:
                continue
            nl = name.lower()
            if any(w in nl for w in ('gray', 'grey', 'brown', 'tan', 'beige',
                                     'khaki', 'mud', 'clay', 'dirt', 'sand',
                                     'drab', 'earth', 'stone', 'dust')):
                continue
            if _in_family(h, bounds):
                entries_full.append((name, hex_, h, lv, s))
                included_hexes.add(hex_)

        # for wrapped hue range (reds), remap h >= _COOL_HI to negative so
        # hot pinks (330°+) sort before pure reds (0°) before orange-reds (30°)
        wrapped = len(bounds) == 4
        def _hue_sort(e):
            h = e[2]
            return (h - 1.0) if (wrapped and h >= _COOL_HI) else h
        vivid = sorted(entries_full, key=_hue_sort)

        NCOLS_FAM = 9
        total = len(vivid)
        nrows = math.ceil(total / NCOLS_FAM)
        ordered = []
        for i in range(NCOLS_FAM):
            chunk = vivid[i * nrows : (i + 1) * nrows]
            ordered.extend(sorted(chunk, key=lambda x: -x[3]))

        entries = [(n, hx) for n, hx, *_ in ordered]
        if not entries:
            continue
        make_pdf(entries,
                 f'XKCD {family.capitalize()} ({len(entries)})',
                 os.path.join(FIGDIR, f'matplotlib_colors_XKCD_{family}.pdf'),
                 ncols=9, col_major=True)

    # warm/cool use the exact same core splits as the families (no overlap)
    for group, hue_test in [
        ('warm', lambda h: h >= _COOL_HI or h < _WARM_HI),
        ('cool', lambda h: _WARM_HI <= h < _COOL_HI),
    ]:
        grp_full = [(n, hx, h, lv, s)
                    for n, hx in xkcd_entries
                    for h, lv, s in [colorsys.rgb_to_hls(*mcolors.to_rgb(hx))]
                    if s >= 0.15
                    and not any(w in n.lower() for w in ('gray', 'grey', 'brown', 'tan',
                                                          'beige', 'khaki', 'mud', 'clay',
                                                          'dirt', 'sand', 'drab', 'earth',
                                                          'stone', 'dust'))
                    and hue_test(h)]
        grp_full.sort(key=lambda x: x[2])
        NCOLS_FAM = 9
        nrows = math.ceil(len(grp_full) / NCOLS_FAM)
        ordered = []
        for i in range(NCOLS_FAM):
            chunk = grp_full[i * nrows : (i + 1) * nrows]
            ordered.extend(sorted(chunk, key=lambda x: -x[3]))
        grp_entries = [(n, hx) for n, hx, *_ in ordered]
        make_pdf(grp_entries,
                 f'XKCD {group.capitalize()} ({len(grp_entries)})',
                 os.path.join(FIGDIR, f'matplotlib_colors_XKCD_{group}.pdf'),
                 ncols=9, col_major=True)

    # others: any entry not included in any family, sorted by hue then light→dark
    others_full = []
    for name, hex_ in xkcd_entries:
        if hex_ in included_hexes:
            continue
        h, lv, s = colorsys.rgb_to_hls(*mcolors.to_rgb(hex_))
        others_full.append((name, hex_, h, lv, s))
    others_full.sort(key=lambda x: (x[2], -x[3]))
    others = [(n, hx) for n, hx, *_ in others_full]
    if others:
        make_pdf(others,
                 f'XKCD Others ({len(others)})',
                 os.path.join(FIGDIR, 'matplotlib_colors_XKCD_others.pdf'),
                 ncols=9, col_major=True)


if __name__ == '__main__':
    css4_entries = build_entries(mcolors.CSS4_COLORS)
    nc = _best_ncols_laptop(len(css4_entries)) - 1
    make_pdf(css4_entries,
             f'Matplotlib CSS4 Named Colors ({len(css4_entries)})',
             os.path.join(FIGDIR, 'matplotlib_colors_CSS4.pdf'),
             ncols=nc, col_major=True)

    xkcd_entries = build_entries({n.replace('xkcd:', ''): v
                                   for n, v in mcolors.XKCD_COLORS.items()})
    make_pdf(xkcd_entries,
             f'Matplotlib XKCD Named Colors ({len(xkcd_entries)})',
             os.path.join(FIGDIR, 'matplotlib_colors_XKCD.pdf'),
             ncols=13)

    make_pdf(xkcd_entries,
             f'Matplotlib XKCD Named Colors ({len(xkcd_entries)})',
             os.path.join(FIGDIR, 'matplotlib_colors_XKCD2.pdf'),
             ncols=13, col_major=True)

    make_family_pdfs(xkcd_entries)
