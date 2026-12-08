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
SIZE, LINE_GAP, DUR = 90, 78, 12
THEMES = {
    # outer/inner: a wide soft halo plus a tight bright edge around the letters
    "dark": {"name": "#f2c48d", "outer": "#ff9f4a", "outer_op": 0.55, "inner": "#ffd59e", "inner_op": 0.55,
             "wide": 10, "tight": 2.4, "spark": "#ffe3b8"},
    "light": {"name": "#a3622a", "outer": "#f6b26b", "outer_op": 0.28, "inner": "#fbd9ae", "inner_op": 0.0,
              "wide": 9, "tight": 2.0, "spark": "#d08a3a"},
}
# (x, y, radius, animation delay in seconds)
SPARKLES = [(300, 50, 8, 0.0), (324, 74, 4, 1.3), (398, 110, 6, 2.4), (352, 212, 4, 0.8)]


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


def sparkle(x, y, r, delay, color):
    """A four-point star that twinkles in and out."""
    k = r * 0.12
    d = (f"M{x} {y - r}C{x + k} {y - k} {x + k} {y - k} {x + r} {y}"
         f"C{x + k} {y + k} {x + k} {y + k} {x} {y + r}"
         f"C{x - k} {y + k} {x - k} {y + k} {x - r} {y}"
         f"C{x - k} {y - k} {x - k} {y - k} {x} {y - r}Z")
    return f'<path class="spark" d="{d}" fill="{color}" style="animation-delay:{delay}s;transform-origin:{x}px {y}px"/>'


def glow_defs(t):
    return f"""<style>
@keyframes spark{{0%,100%{{opacity:0;transform:scale(.3) rotate(0deg)}}40%,60%{{opacity:1;transform:scale(1) rotate(45deg)}}}}
.spark{{transform-box:view-box;animation:spark 4.5s ease-in-out infinite both}}
@media (prefers-reduced-motion:reduce){{.spark{{animation:none;opacity:.9}}}}
</style>
<defs>
<filter id="nameGlow" filterUnits="userSpaceOnUse" x="-80" y="-120" width="600" height="420" color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="{t['wide']}" result="wide">
<animate attributeName="stdDeviation" values="{t['wide']};{t['wide'] * 1.5};{t['wide']}" dur="6s" repeatCount="indefinite"/></feGaussianBlur>
<feFlood flood-color="{t['outer']}" flood-opacity="{t['outer_op']}"/><feComposite in2="wide" operator="in" result="outer"/>
<feGaussianBlur in="SourceAlpha" stdDeviation="{t['tight']}" result="tight"/>
<feFlood flood-color="{t['inner']}" flood-opacity="{t['inner_op']}"/><feComposite in2="tight" operator="in" result="inner"/>
<feMerge><feMergeNode in="outer"/><feMergeNode in="inner"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="sparkGlow" x="-100%" y="-100%" width="300%" height="300%">
<feGaussianBlur stdDeviation="2.2" result="b"/>
<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
</defs>"""


def name_svg(font, theme):
    t = THEMES[theme]
    # The view starts at y=8 so the name block's middle lines up with the 305 grid beside it.
    width, height, top = 420, 214, 8
    sparks = "".join(sparkle(x, y, r, d, t["spark"]) for x, y, r, d in SPARKLES)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 {top} {width} {height}" role="img" aria-label="Bryan Fernandez">
{glow_defs(t)}
<g transform="translate(6 40) rotate(-3)" fill="{t['name']}" filter="url(#nameGlow)">
{line(font, "Bryan", 72, 0.0, "write1")}
{line(font, "Fernandez", 72 + LINE_GAP, 0.0625, "write2")}
<path d="M50 178 L290 178" stroke="{t['name']}" stroke-opacity=".45" stroke-width="2" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="0">
<animate attributeName="stroke-dashoffset" dur="{DUR}s" repeatCount="indefinite" values="1;1;0;0;1" keyTimes="0;0.125;0.2;0.95;1"/>
</path>
</g>
<g filter="url(#sparkGlow)">{sparks}</g>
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
