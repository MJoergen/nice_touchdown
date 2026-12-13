#!/usr/bin/env python3
"""mkpawns.py - draws the pawns as glyphs into a C header.

Usage: mkpawns.py OUTPUT.h

The pawns are glyphs of 3x3 characters of 16x32 pixels: White's as an
outline, Black's filled, the pawn of nice_chess's tools/mkpieces.py. The header is in git, so that
a build needs no Pillow; make pawns writes it again. Needs Pillow.
"""

from __future__ import annotations

import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

# The pawn of nice_chess's tools/mkpieces.py, in pixels of 48x96.
PAWN = [("rect", (5, 82, 43, 90)), ("rect", (9, 76, 39, 82)),
        ("poly", [(13, 76), (35, 76), (29, 52), (19, 52)]),
        ("ellipse", (12, 47, 36, 55)), ("ellipse", (14, 26, 34, 48))]
PW, PH, S, LINE, GAP = 48, 96, 8, 2, 2


def pawn_masks() -> tuple[Image.Image, Image.Image]:
    """The white pawn (outlines) and the black pawn (filled), 48x96."""
    def shape(kind, arg):
        im = Image.new("1", (PW * S, PH * S), 0)
        d = ImageDraw.Draw(im)
        if kind == "poly":
            d.polygon([(x * S, y * S) for x, y in arg], fill=1)
        elif kind == "ellipse":
            d.ellipse([v * S for v in arg], fill=1)
        else:
            d.rectangle([v * S for v in arg], fill=1)
        return im

    def erode(im, px):
        im = im.convert("L")
        for _ in range(px):
            im = im.filter(ImageFilter.MinFilter(3))
        return im.convert("1")

    def down(im):
        small = im.convert("L").resize((PW, PH), Image.Resampling.BOX)
        return small.point(lambda v: 255 if v >= 128 else 0).convert("1")

    lines = Image.new("1", (PW * S, PH * S), 0)
    gaps = Image.new("1", (PW * S, PH * S), 0)
    whole = Image.new("1", (PW * S, PH * S), 0)
    for kind, arg in PAWN:
        m = shape(kind, arg)
        whole = ImageChops.logical_or(whole, m)
        notm = ImageChops.invert(m)
        lines = ImageChops.logical_or(ImageChops.logical_and(lines, notm),
                                      ImageChops.logical_and(m, ImageChops.invert(erode(m, LINE * S))))
        gaps = ImageChops.logical_or(ImageChops.logical_and(gaps, notm),
                                     ImageChops.logical_and(m, ImageChops.invert(erode(m, GAP * S))))
    inside = erode(whole, (LINE + 1) * S)
    black = ImageChops.logical_and(whole, ImageChops.invert(ImageChops.logical_and(gaps, inside)))
    return down(lines), down(black)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    out = ["// The pawns as glyphs, from tools/mkpawns.py; do not edit.",
           "// White, then Black; the 9 cells of each row by row;",
           "// 32 rows of 16 pixels each, the leftmost in bit 15.",
           "static const uint16_t pawn_glyphs[2 * 9][32] = {"]
    for name, mask in zip("wb", pawn_masks()):
        for cy in range(3):
            for cx in range(3):
                rows = [sum(0x8000 >> x for x in range(16) if mask.getpixel((cx * 16 + x, cy * 32 + y)))
                        for y in range(32)]
                out.append(f"    // {name}P {3 * cy + cx}")
                out.append("    {" + ", ".join(f"0x{r:04x}" for r in rows) + "},")
    out.append("};")
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
