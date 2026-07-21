#!/usr/bin/env python3
"""Phase 2: vectorize (potrace) and normalize each glyph to the 1000-unit em.

For each work/pbm/<L>.pbm:
  1. potrace -> SVG (filled silhouette, cubic curves).
  2. bake potrace's transform -> outline in pixel space (y-down).
  3. normalize: aspect-preserving scale to fit a target box, center it,
     and write glyphs/<L>.svg in a 0 0 1000 1000 viewBox (y-down, baseline at y=800).

The resulting .svg is VIEWABLE (standard y-down) and serves as the single source of
truth for Paper (Phase 3) and for the font (Phase 4, which applies the y flip).
"""
import os
import re
import subprocess
import xml.etree.ElementTree as ET

from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.misc.transform import Transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PBMDIR = os.path.join(ROOT, "work", "pbm")
RAW = os.path.join(ROOT, "work", "raw")
GLYPHS = os.path.join(ROOT, "glyphs")

# Em layout (viewBox 1000x1000, y-down):
BASELINE_Y = 800      # baseline in SVG coordinates (used by the Phase 4 flip)
VCENTER_Y = 470       # vertical center of the glyphs
HCENTER_X = 375       # horizontal center (advance = 750)
TARGET_W = 600        # max glyph width
TARGET_H = 640        # max glyph height

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWY"  # 24 known (no X and Z)

# Per-glyph scale multiplier (the "fit" normalization inflates thin/small strokes).
# N should sit a bit smaller than I; R (the ring) smaller than it was.
PER_GLYPH_SCALE = {"N": 0.66, "R": 0.62}


def run_potrace(pbm, out_svg):
    subprocess.run(
        ["potrace", "-s", "-o", out_svg,
         "--turdsize", "2", "--alphamax", "1.0", "--opttolerance", "0.2",
         pbm],
        check=True,
    )


def parse_transform(s):
    """Convert 'translate(tx,ty) scale(sx,sy)' into a fontTools Transform."""
    t = Transform()
    for name, args in re.findall(r"(translate|scale|matrix)\s*\(([^)]*)\)", s or ""):
        nums = [float(v) for v in re.split(r"[,\s]+", args.strip()) if v]
        if name == "translate":
            t = t.translate(nums[0], nums[1] if len(nums) > 1 else 0)
        elif name == "scale":
            t = t.scale(nums[0], nums[1] if len(nums) > 1 else nums[0])
        elif name == "matrix":
            t = t.transform(nums)
    return t


def load_pixel_outline(svg_path):
    """Return a RecordingPen with the outline in pixel space (y-down)."""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    ns = {"svg": "http://www.w3.org/2000/svg"}
    rec = RecordingPen()
    for g in root.iter("{http://www.w3.org/2000/svg}g"):
        gt = parse_transform(g.get("transform"))
        for p in g.iter("{http://www.w3.org/2000/svg}path"):
            d = p.get("d")
            if not d:
                continue
            parse_path(d, TransformPen(rec, gt))
    if not rec.value:  # potrace sometimes puts the path outside <g>
        for p in root.iter("{http://www.w3.org/2000/svg}path"):
            d = p.get("d")
            if d:
                parse_path(d, rec)
    return rec


def normalize(letter):
    raw_svg = os.path.join(RAW, f"{letter}.svg")
    run_potrace(os.path.join(PBMDIR, f"{letter}.pbm"), raw_svg)
    rec = load_pixel_outline(raw_svg)

    bp = BoundsPen(None)
    rec.replay(bp)
    xmin, ymin, xmax, ymax = bp.bounds
    gw, gh = xmax - xmin, ymax - ymin
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    s = min(TARGET_W / gw, TARGET_H / gh) * PER_GLYPH_SCALE.get(letter, 1.0)

    # pixel (y-down) -> SVG em (y-down): scale + center (no flip)
    t = Transform().translate(HCENTER_X, VCENTER_Y).scale(s, s).translate(-cx, -cy)
    out = RecordingPen()
    rec.replay(TransformPen(out, t))

    dpen = SVGPathPen(None)
    out.replay(dpen)
    d = dpen.getCommands()
    write_glyph_svg(letter, d)
    return gw * s, gh * s


def write_glyph_svg(letter, d):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" '
        'width="1000" height="1000">\n'
        f'  <!-- baseline y={BASELINE_Y}; advance=750; source of truth for glyph {letter} -->\n'
        f'  <path fill="#1b1620" fill-rule="evenodd" d="{d}"/>\n'
        "</svg>\n"
    )
    with open(os.path.join(GLYPHS, f"{letter}.svg"), "w") as f:
        f.write(svg)


def main():
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(GLYPHS, exist_ok=True)
    for L in LETTERS:
        w, h = normalize(L)
        print(f"{L}: {w:5.0f} x {h:5.0f}")
    print(f"OK: {len(LETTERS)} glyphs normalized -> glyphs/")


if __name__ == "__main__":
    main()
