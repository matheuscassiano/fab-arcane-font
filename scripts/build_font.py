#!/usr/bin/env python3
"""Phase 4: build the FaB Arcane font from glyphs/*.svg.

- Reads each glyphs/<L>.svg (y-down, baseline at y=800) and applies the flip into
  font space (y-up, baseline at 0): x_font = x_svg, y_font = 800 - y_svg.
- Emits OTF (cubic CFF outlines) and TTF (quadratics via Cu2QuPen).
- Maps A-Z and a-z to the same glyph; X and Z have no cmap entry (.notdef).
- space is preserved with the same advance.
"""
import os
import re

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path
from fontTools.misc.transform import Transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLYPHS = os.path.join(ROOT, "glyphs")
DIST = os.path.join(ROOT, "dist")

UPM = 1000
BASELINE_Y = 800          # baseline in SVG coords (see vectorize.py)
ADVANCE = 750
ASCENT, DESCENT = 800, -200
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWY"   # 24 known (no X, Z)
# Punctuation: (glyph name, codepoint, advance). Advances smaller than the letters.
PUNCT = [("period", 0x2E, 340), ("comma", 0x2C, 340), ("hyphen", 0x2D, 440)]

FAMILY = "FaB Arcane"
VERSION = "1.000"
FLIP = Transform(1, 0, 0, -1, 0, BASELINE_Y)  # SVG y-down -> font y-up


def read_path(letter):
    svg = open(os.path.join(GLYPHS, f"{letter}.svg")).read()
    return re.search(r'\sd="([^"]*)"', svg).group(1)


def notdef_box(pen):
    """Simple rectangle for .notdef (shown when typing X or Z)."""
    for (x, y) in [(80, 0), (80, 640), (ADVANCE - 80, 640), (ADVANCE - 80, 0)]:
        (pen.moveTo if x == 80 and y == 0 else pen.lineTo)((x, y))
    pen.closePath()


def build_charstrings():
    """CFF outlines (cubic) for the OTF."""
    css, metrics = {}, {}
    # .notdef
    p = T2CharStringPen(ADVANCE, None)
    notdef_box(p)
    css[".notdef"] = p.getCharString()
    metrics[".notdef"] = (ADVANCE, 80)
    # space
    p = T2CharStringPen(ADVANCE, None)
    css["space"] = p.getCharString()
    metrics["space"] = (ADVANCE, 0)
    # letters
    for L in LETTERS:
        d = read_path(L)
        p = T2CharStringPen(ADVANCE, None)
        parse_path(d, TransformPen(p, FLIP))
        css[L] = p.getCharString()
        bp = BoundsPen(None)
        parse_path(d, TransformPen(bp, FLIP))
        lsb = int(bp.bounds[0]) if bp.bounds else 0
        metrics[L] = (ADVANCE, lsb)
    # punctuation (own advance)
    for name, _cp, adv in PUNCT:
        d = read_path(name)
        p = T2CharStringPen(adv, None)
        parse_path(d, TransformPen(p, FLIP))
        css[name] = p.getCharString()
        bp = BoundsPen(None)
        parse_path(d, TransformPen(bp, FLIP))
        metrics[name] = (adv, int(bp.bounds[0]) if bp.bounds else 0)
    return css, metrics


def build_glyf(reverse):
    """TrueType outlines (quadratic) for the TTF."""
    glyfs, metrics = {}, {}
    p = TTGlyphPen(None)
    notdef_box(p)
    glyfs[".notdef"] = p.glyph()
    metrics[".notdef"] = (ADVANCE, 80)
    glyfs["space"] = TTGlyphPen(None).glyph()
    metrics["space"] = (ADVANCE, 0)
    for L in LETTERS:
        p = TTGlyphPen(None)
        q = Cu2QuPen(p, 1.0, reverse_direction=reverse)
        parse_path(read_path(L), TransformPen(q, FLIP))
        g = p.glyph()
        glyfs[L] = g
        metrics[L] = (ADVANCE, 0)
    for name, _cp, adv in PUNCT:
        p = TTGlyphPen(None)
        q = Cu2QuPen(p, 1.0, reverse_direction=reverse)
        parse_path(read_path(name), TransformPen(q, FLIP))
        glyfs[name] = p.glyph()
        metrics[name] = (adv, 0)
    return glyfs, metrics


def glyph_order():
    return [".notdef", "space"] + list(LETTERS) + [n for n, _c, _a in PUNCT]


def cmap_dict():
    cmap = {0x20: "space"}
    for L in LETTERS:
        cmap[ord(L)] = L                 # uppercase
        cmap[ord(L.lower())] = L         # lowercase -> same glyph
    for name, cp, _adv in PUNCT:
        cmap[cp] = name
    return cmap


def name_strings():
    return {
        "familyName": FAMILY,
        "styleName": "Regular",
        "uniqueFontIdentifier": f"{FAMILY} {VERSION}",
        "fullName": FAMILY,
        "psName": FAMILY.replace(" ", ""),
        "version": f"Version {VERSION}",
        "copyright": "FaB Arcane font - arcane language sigils (Flesh and Blood).",
        "designer": "Generated via potrace + fontTools; refined in Paper.",
    }


def common_tables(fb, metrics):
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT)
    fb.setupNameTable(name_strings())
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=90,
                usWinAscent=ASCENT, usWinDescent=-DESCENT)
    fb.setupPost()


def build_otf():
    css, metrics = build_charstrings()
    fb = FontBuilder(UPM, isTTF=False)
    fb.setupGlyphOrder(glyph_order())
    fb.setupCharacterMap(cmap_dict())
    fb.setupCFF(name_strings()["psName"], {"FullName": FAMILY}, css, {})
    common_tables(fb, metrics)
    out = os.path.join(DIST, "FaBArcane.otf")
    fb.save(out)
    return out


def build_ttf(reverse=True):
    glyfs, metrics = build_glyf(reverse)
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order())
    fb.setupCharacterMap(cmap_dict())
    fb.setupGlyf(glyfs)
    common_tables(fb, metrics)
    out = os.path.join(DIST, "FaBArcane.ttf")
    fb.save(out)
    return out


def main():
    os.makedirs(DIST, exist_ok=True)
    print("OTF:", build_otf())
    print("TTF:", build_ttf())


if __name__ == "__main__":
    main()
