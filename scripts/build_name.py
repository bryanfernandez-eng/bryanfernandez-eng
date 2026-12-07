"""Build the animated handwritten name SVGs (assets/name-{dark,light}.svg).

The name is converted to outlines so it renders without the font installed.
Usage: python scripts/build_name.py path/to/Caveat[wght].ttf
"""
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
SIZE, LINE_GAP, DUR = 90, 78, 12
THEMES = {
    "dark": {"name": "#f2c48d", "label": "#8b949e", "pin": "#39d353"},
    "light": {"name": "#a3622a", "label": "#59636e", "pin": "#1a7f37"},
}


def load_font(path):
    font = TTFont(path)
    if "fvar" in font:
        font = instantiateVariableFont(font, {"wght": 700})
    return font


def word_path(font, word):
    """Return (svg path data in font units, advance width in font units)."""
    glyphs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    parts, x = [], 0
    for ch in word:
        name = cmap[ord(ch)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        if pen.getCommands():
            parts.append(f'<path transform="translate({x} 0)" d="{pen.getCommands()}"/>')
        x += hmtx[name][0]
    return "".join(parts), x


def line(font, word, baseline, begin_frac, clip_id):
    scale = SIZE / font["head"].unitsPerEm
    paths, advance = word_path(font, word)
    width = round(advance * scale) + 24
    start, done = begin_frac, begin_frac + 0.11
    return f"""<clipPath id="{clip_id}"><rect x="-12" y="{baseline - 110}" height="160" width="{width}">
<animate attributeName="width" dur="{DUR}s" repeatCount="indefinite" values="0;0;{width};{width};0" keyTimes="0;{start:.4f};{done:.4f};0.95;1" calcMode="spline" keySplines="0 0 1 1;.45 .05 .35 1;0 0 1 1;.4 0 1 1"/>
</rect></clipPath>
<g clip-path="url(#{clip_id})"><g transform="translate(0 {baseline}) scale({scale:.5f} {-scale:.5f})">{paths}</g></g>"""


def name_svg(font, theme):
    t = THEMES[theme]
    width, height = 420, 226
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Bryan Fernandez, Miami, Florida">
<g fill="none" stroke="{t['pin']}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" transform="translate(2 1) scale(0.6)"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></g>
<text x="22" y="12.5" font-family="{FONT}" font-size="11" font-weight="600" letter-spacing="2.2" fill="{t['label']}">MIAMI, FL</text>
<g transform="translate(6 40) rotate(-3)" fill="{t['name']}">
{line(font, "Bryan", 72, 0.0, "write1")}
{line(font, "Fernandez", 72 + LINE_GAP, 0.0625, "write2")}
<path d="M50 178 L290 178" stroke="{t['name']}" stroke-opacity=".45" stroke-width="2" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="0">
<animate attributeName="stroke-dashoffset" dur="{DUR}s" repeatCount="indefinite" values="1;1;0;0;1" keyTimes="0;0.125;0.2;0.95;1"/>
</path>
</g>
</svg>
"""


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    font = load_font(argv[1])
    ASSETS.mkdir(exist_ok=True)
    for theme in THEMES:
        (ASSETS / f"name-{theme}.svg").write_text(name_svg(font, theme), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
