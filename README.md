# FaB Arcane

A typographic font of the *arcane language* sigils from **Flesh and Blood**.
Every Latin letter you type becomes the matching arcane sigil — a hand-drawn
substitution cipher.

**Live demo:** <https://matheuscassiano.github.io/fab-arcane-font/>

Reference: <https://legendarystories.net/languages/arcane.html>

## What's in the box

| File | Description |
|---|---|
| `dist/FaBArcane.otf` | OpenType font (CFF outlines, cubic) |
| `dist/FaBArcane.ttf` | TrueType font (`glyf` outlines, quadratic) |
| `index.html` | Specimen page (open in a browser) |
| `glyphs/*.svg` | **Source of truth** — 24 vector glyphs normalized (1000 em, baseline y=800) |
| `reference/` | Original reference image |
| `scripts/` | Reproducible pipeline (see below) |

> The `work/` folder (crops, bitmaps, raw potrace SVGs, contact sheet) holds regenerable
> intermediates and is not tracked in git — the scripts rebuild it from `reference/`.

## Coverage

- **24 glyphs**: A B C D E F G H I J K L M N O P Q R S T U V W Y.
- **Punctuation**: `.` `,` `-` hand-drawn in the same brush style (`scripts/punct.py`),
  inspired by the marks in the official art (the "Monarch" passage).
- **X and Z** have no official sigil in the reference (they appear as `?`) — they are left
  **without a glyph** in the font (they fall through to `.notdef`; the browser shows the
  Latin fallback letter).
- **Uppercase and lowercase** map to the same sigil — `Hello` and `HELLO` become the same
  runes.
- **Space** is preserved with the same advance.

## Pipeline (how it was built / how to rebuild)

Dependencies: `python3` + `fontTools`, `pillow` (`pip3 install fonttools pillow`) and
`potrace` (`brew install potrace`).

```bash
python3 scripts/slice.py       # 1. slice the 24 tiles from the reference -> work/pbm/*.pbm
python3 scripts/vectorize.py   # 2. potrace + normalize            -> glyphs/*.svg
python3 scripts/punct.py       # 2b. generate punctuation . , -     -> glyphs/{period,comma,hyphen}.svg
python3 scripts/build_font.py  # 3. build                          -> dist/FaBArcane.{otf,ttf}
open index.html                # 4. check in the browser
```

Per-glyph scale tweaks live in `PER_GLYPH_SCALE` (`vectorize.py`) — e.g. N and R are
reduced so they don't inflate beyond the intended size.

1. **`slice.py`** — detects the 4×7 grid by projecting the dark pixels and crops each
   tile. Binarizes with **Otsu**, treating the minority class as stroke (this resolves
   polarity automatically: light stroke on a dark tile *and* dark stroke on the light P
   tile). Per-tile tweaks live in `PER_TILE_THRESH` (blue Q, green J) and
   `PER_TILE_INSET` (neighbor bleed in J, R, T).
2. **`vectorize.py`** — `potrace` produces the filled silhouette; the script normalizes it
   to the 1000-unit em (aspect-preserving scale, centered) and writes
   `glyphs/<L>.svg` (y-down, baseline at y=800), viewable and editable.
3. **`build_font.py`** — applies the flip into font space (y-up) and assembles the OTF (CFF)
   and TTF (`Cu2QuPen`, `reverse_direction=True` for correct holes in O and R).

## Paper.design (glyph sheet)

An editable glyph sheet assembled in **Paper Desktop** (MCP at `http://127.0.0.1:29979/mcp`,
JSON-RPC+SSE — NOT the `pencil`/VS Code MCP). Each sigil is a real SVG/Path vector node.

<https://app.paper.design/file/01KY2WT0QBNZWNDVRAH6XR562V>

## Install the font

- **macOS**: double-click `dist/FaBArcane.otf` → *Install Font*.
- **Web**: use `@font-face` pointing to the `.otf`/`.ttf` (see `index.html`).

## License & disclaimer

The code and pipeline in this repository are released under the [MIT License](LICENSE).

This is an **unofficial fan project**. *Flesh and Blood* and the *arcane language* are
trademarks and © **Legend Story Studios**. This project is not affiliated with, endorsed
by, or sponsored by Legend Story Studios. It exists for educational and non-commercial
purposes.
