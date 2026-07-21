#!/usr/bin/env python3
"""Generate punctuation glyphs (. , -) in the brush style of the runes.

Hand-drawn in the same em space (viewBox 0 0 1000 1000, y-down, baseline y=800),
inspired by the marks in the official art (monarch image): period = short teardrop on
the baseline, comma = a hook descending below the baseline, hyphen = short horizontal
bar at mid-height.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLYPHS = os.path.join(ROOT, "glyphs")

# name -> path 'd' (filled, fill-rule evenodd). Ink centered ~ advance/2.
PATHS = {
    # period: small slightly-slanted teardrop, just above the baseline (~x175)
    "period": (
        "M155,726 C182,714 208,724 214,748 C220,772 206,796 180,802 "
        "C154,808 130,796 126,772 C122,748 132,736 155,726 Z"
    ),
    # comma: head at the top (~y715) tapering to the tail below the baseline (~y880)
    "comma": (
        "M150,712 C182,706 206,724 202,754 C199,780 184,802 160,822 "
        "C142,848 130,866 120,884 C132,846 156,812 160,784 "
        "C164,758 150,740 150,712 Z"
    ),
    # hyphen: short horizontal bar, mid-height (~y468), tips slightly tapered
    "hyphen": (
        "M104,470 C104,452 130,444 162,446 L286,449 C318,451 336,459 336,472 "
        "C336,485 318,491 286,491 L162,494 C130,494 104,488 104,470 Z"
    ),
}


def write(name, d):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" '
        'width="1000" height="1000">\n'
        f'  <!-- baseline y=800; punctuation {name} hand-drawn in the rune style -->\n'
        f'  <path fill="#1b1620" fill-rule="evenodd" d="{d}"/>\n'
        "</svg>\n"
    )
    open(os.path.join(GLYPHS, f"{name}.svg"), "w").write(svg)


def main():
    for name, d in PATHS.items():
        write(name, d)
        print("wrote", name)


if __name__ == "__main__":
    main()
