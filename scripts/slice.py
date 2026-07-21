#!/usr/bin/env python3
"""Phase 1: slice the 24 known glyphs out of the reference image.

Detects the tile grid (4 rows x 7 column groups) by projecting the dark pixels.
Since most tiles are dark, the column/row bands stay well defined even for the
light/colored tiles (blue Q, green J, lavender P), whose position comes from the
grid geometry.

Outputs:
  work/crops/<LETTER>.png  - tile crop
  work/pbm/<LETTER>.pbm    - bitmap (black stroke on white) for potrace
  work/montage.png         - montage for visual inspection
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "reference", "arcane-ref.png")
CROPS = os.path.join(ROOT, "work", "crops")
PBMDIR = os.path.join(ROOT, "work", "pbm")

# Reading order: 7 column groups, each group goes down 4 rows (A B C D, ...).
# None = "?" cell with no glyph (X and Z, plus the two empty cells of group 7).
GRID = [
    ["A", "E", "I", "M", "Q", "U", "Y"],   # row 1
    ["B", "F", "J", "N", "R", "V", None],  # row 2  (Z = ?)
    ["C", "G", "K", "O", "S", "W", None],  # row 3
    ["D", "H", "L", "P", "T", None, None], # row 4  (X = ?)
]

# Per-tile threshold tuned where the default doesn't work (light/colored tiles).
# Value = brightness below which it is NOT stroke; above = stroke. Default None => auto (Otsu-ish).
PER_TILE_THRESH = {"Q": 110, "J": 150}

# Fractional insets (left, top, right, bottom) overriding the default 0.14 margin.
# J bleeds from a neighboring glyph in the top-left corner -> asymmetric crop.
DEFAULT_INSET = (0.14, 0.14, 0.14, 0.14)
PER_TILE_INSET = {
    "J": (0.34, 0.28, 0.14, 0.22),  # bleed in top-left + stray dot at the bottom
    "R": (0.32, 0.14, 0.14, 0.14),  # vertical bar (neighbor) on the left edge
    "T": (0.14, 0.14, 0.24, 0.14),  # vertical bar on the right edge
    "N": (0.24, 0.14, 0.18, 0.14),  # vertical bar (neighbor) on the left edge
}


def brightness(px):
    r, g, b = px[0], px[1], px[2]
    return 0.299 * r + 0.587 * g + 0.114 * b


def find_bands(counts, min_frac=0.15):
    """Return a list of (start, end) for the bands where counts exceed the threshold."""
    peak = max(counts)
    thr = peak * min_frac
    bands = []
    in_band = False
    start = 0
    for i, c in enumerate(counts):
        if c >= thr and not in_band:
            in_band, start = True, i
        elif c < thr and in_band:
            in_band = False
            bands.append((start, i))
    if in_band:
        bands.append((start, len(counts)))
    # discard very thin bands (noise/labels)
    return [b for b in bands if (b[1] - b[0]) > 8]


def main():
    os.makedirs(CROPS, exist_ok=True)
    os.makedirs(PBMDIR, exist_ok=True)
    img = Image.open(REF).convert("RGB")
    W, H = img.size
    px = img.load()

    # "dark" mask (tiles) -> projections
    DARK = 105
    col_counts = [0] * W
    row_counts = [0] * H
    for y in range(H):
        for x in range(W):
            if brightness(px[x, y]) < DARK:
                col_counts[x] += 1
                row_counts[y] += 1

    col_bands = find_bands(col_counts)
    row_bands = find_bands(row_counts)
    print(f"columns detected: {len(col_bands)} -> {col_bands}")
    print(f"rows detected:    {len(row_bands)} -> {row_bands}")
    assert len(col_bands) == 7, f"expected 7 columns, found {len(col_bands)}"
    assert len(row_bands) == 4, f"expected 4 rows, found {len(row_bands)}"

    montage_cells = []
    for r, row in enumerate(GRID):
        y0, y1 = row_bands[r]
        for c, letter in enumerate(row):
            if letter is None:
                continue
            x0, x1 = col_bands[c]
            # inner margin to remove the tile border (asymmetric if needed)
            il, it, ir, ib = PER_TILE_INSET.get(letter, DEFAULT_INSET)
            bw, bh = x1 - x0, y1 - y0
            box = (x0 + int(bw * il), y0 + int(bh * it),
                   x1 - int(bw * ir), y1 - int(bh * ib))
            tile = img.crop(box)
            tile.save(os.path.join(CROPS, f"{letter}.png"))
            pbm = binarize(tile, PER_TILE_THRESH.get(letter))
            pbm.save(os.path.join(PBMDIR, f"{letter}.pbm"))
            montage_cells.append((letter, tile.copy(), pbm.copy()))

    build_montage(montage_cells)
    print(f"OK: {len(montage_cells)} glyphs sliced")


def otsu_threshold(hist, total):
    """Classic Otsu threshold from a 256-level histogram."""
    sum_all = sum(i * hist[i] for i in range(256))
    sum_b = 0.0
    w_b = 0
    best_var = -1.0
    best_t = 127
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_all - sum_b) / w_f
        var = w_b * w_f * (m_b - m_f) ** 2
        if var > best_var:
            best_var, best_t = var, t
    return best_t


def binarize(tile, forced_thr=None):
    """Return a 1-bit image: stroke (black) on background (white), ready for potrace.

    Uses Otsu to split two brightness classes and treats the MINORITY class as the
    stroke (the stroke is always thin). This resolves polarity automatically:
    light stroke on a dark tile (majority) and dark stroke on the light tile (P).
    """
    g = tile.convert("L")
    px = g.load()
    w, h = g.size
    hist = [0] * 256
    for y in range(h):
        for x in range(w):
            hist[px[x, y]] += 1
    total = w * h
    thr = forced_thr if forced_thr is not None else otsu_threshold(hist, total)
    n_bright = sum(hist[t] for t in range(thr + 1, 256))
    stroke_is_bright = n_bright <= (total - n_bright)  # minority = stroke
    out = Image.new("1", (w, h), 1)  # 1 = white (background)
    op = out.load()
    for y in range(h):
        for x in range(w):
            bright = px[x, y] > thr
            if bright == stroke_is_bright:
                op[x, y] = 0  # 0 = black (stroke)
    return out


def build_montage(cells):
    cell_w = max(t.width for _, t, _ in cells)
    cell_h = max(t.height for _, t, _ in cells)
    cols = 6
    rows = (len(cells) + cols - 1) // cols
    pad = 10
    lane = cell_h * 2 + pad * 3  # tile + pbm stacked
    m = Image.new("RGB", (cols * (cell_w + pad) + pad, rows * lane), (240, 240, 240))
    for i, (letter, tile, pbm) in enumerate(cells):
        cx = (i % cols) * (cell_w + pad) + pad
        cy = (i // cols) * lane + pad
        m.paste(tile, (cx, cy))
        m.paste(pbm.convert("RGB"), (cx, cy + cell_h + pad))
    m.save(os.path.join(ROOT, "work", "montage.png"))


if __name__ == "__main__":
    main()
