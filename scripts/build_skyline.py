"""Build the Miami skyline strip (assets/skyline-{dark,light}.svg).

A one-line skyline with palms, a setting sun and water that draws itself in once,
then a small car drives through on a loop. Static art: run it by hand after edits.
Usage: python scripts/build_skyline.py
"""
import random
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    # page = GitHub's page colour, so the car hides the lines behind it
    "dark": {"tan": "#f2c48d", "line": "#39d353", "line_op": 0.42, "win": "#f2c48d", "page": "#0d1117", "tail": "#ff6b81"},
    "light": {"tan": "#a3622a", "line": "#1a7f37", "line_op": 0.40, "win": "#a3622a", "page": "#ffffff", "tail": "#e5484d"},
}


def skyline(theme):
    """A single-line Miami skyline with palms and water, drawn left to right once."""
    t = THEMES[theme]
    W, H, G = 880, 96, 74  # G = ground line
    rng = random.Random(305)
    # (x, width, height, top style)
    towers = [
        (250, 22, 30, "flat"), (276, 30, 44, "step"), (310, 18, 36, "flat"), (332, 26, 58, "spire"),
        (362, 34, 50, "flat"), (400, 24, 66, "crown"), (428, 30, 46, "curve"), (462, 20, 38, "flat"),
        (486, 28, 54, "step"), (518, 22, 34, "flat"), (544, 32, 42, "slant"), (580, 18, 28, "flat"),
    ]
    d = [f"M0 {G}H250"]
    windows = []
    for x, w, h, top in towers:
        y = G - h
        if top == "flat":
            d.append(f"V{y}H{x + w}V{G}")
        elif top == "step":
            d.append(f"V{y + 8}H{x + 5}V{y}H{x + w - 5}V{y + 8}H{x + w}V{G}")
        elif top == "spire":
            d.append(f"V{y}H{x + w / 2 - 2}V{y - 14}H{x + w / 2 + 2}V{y}H{x + w}V{G}")
        elif top == "crown":  # Miami Tower style stepped crown
            d.append(f"V{y + 12}H{x + 3}V{y + 6}H{x + 7}V{y}H{x + w - 7}V{y + 6}H{x + w - 3}V{y + 12}H{x + w}V{G}")
        elif top == "curve":
            d.append(f"V{y + 8}Q{x + w / 2} {y - 8} {x + w} {y + 8}V{G}")
        elif top == "slant":
            d.append(f"V{y + 10}L{x + w} {y}V{G}")
        for _ in range(2):
            wx = x + 4 + rng.random() * (w - 10)
            wy = y + 14 + rng.random() * (h - 26)
            windows.append((round(wx, 1), round(wy, 1), round(rng.random() * 5, 1)))
    d.append(f"H{W}")
    city = "".join(d)

    def palm(x, h, lean):
        top_x, top_y = x + lean, G - h
        trunk = f"M{x} {G}Q{x + lean * .2} {G - h * .55} {top_x} {top_y}"
        fronds = "".join(
            f"M{top_x} {top_y}q{dx * .5} {dy - 6} {dx} {dy}" for dx, dy in
            [(-20, 6), (-14, 13), (20, 5), (15, 13), (-5, -9), (8, -8)]
        )
        return trunk + fronds

    palms = palm(150, 40, 6) + palm(176, 30, -4) + palm(680, 38, -6) + palm(708, 28, 5)
    waves = "".join(f"M{x} {G + 10}q7 -4 14 0t14 0" for x in range(110, 780, 46))
    sun_x = 620
    sun = f"M{sun_x - 24} {G}A24 24 0 0 1 {sun_x + 24} {G}"
    win_rects = "".join(
        f'<rect class="win" x="{x}" y="{y}" width="3" height="3" fill="{t["win"]}" style="animation-delay:{dl}s"/>'
        for x, y, dl in windows
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Miami skyline with palm trees">
<style>
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes win{{0%,100%{{opacity:.15}}50%{{opacity:.9}}}}
.d{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 3.2s cubic-bezier(.45,.05,.35,1) .2s forwards}}
.d2{{animation-delay:1.4s;animation-duration:2s}}
.win{{opacity:.15;animation:win 5s ease-in-out infinite}}
@keyframes drive{{from{{transform:translateX(-80px)}}to{{transform:translateX(960px)}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-.6px)}}}}
.car{{animation:drive 12s linear 2.6s infinite backwards}}
.body{{animation:bob .45s ease-in-out infinite}}
.spokes{{transform-box:fill-box;transform-origin:center;animation:spin .5s linear infinite}}
@media (prefers-reduced-motion:reduce){{.d{{animation:none;stroke-dashoffset:0}}.win{{animation:none;opacity:.6}}.car{{animation:none;transform:translateX(770px)}}.body,.spokes{{animation:none}}}}
</style>
<defs><linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".1" stop-color="#fff"/><stop offset=".9" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask></defs>
<g mask="url(#m)" fill="none" stroke="{t['line']}" stroke-opacity="{t['line_op']}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
<path class="d" pathLength="1" d="{city}"/>
<path class="d d2" pathLength="1" d="{palms}"/>
<path class="d d2" pathLength="1" d="{sun}" stroke="{t['tan']}" stroke-opacity=".55"/>
<path class="d d2" pathLength="1" d="{waves}" stroke-opacity="{t['line_op'] * .6:.2f}"/>
</g>
{win_rects}
<defs><linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{t['tan']}" stop-opacity=".55"/><stop offset="1" stop-color="{t['tan']}" stop-opacity="0"/></linearGradient></defs>
<g mask="url(#m)"><g class="car"><g transform="translate(0 {G})">
<path d="M45 -8.5L78 -14V-2.5Z" fill="url(#beam)"/>
<g class="body">
<path d="M0 -5V-9Q0 -11 4 -11L13 -12L19 -17H29L35 -12L40 -11.5Q44.5 -11 44.5 -8V-5H38.2A4.2 4.2 0 0 0 29.8 -5H14.2A4.2 4.2 0 0 0 5.8 -5Z" fill="{t['page']}" stroke="{t['tan']}" stroke-opacity=".85" stroke-width="1.3" stroke-linejoin="round"/>
<path d="M20 -15.6H28.2L32.6 -12H16.4Z" fill="{t['tan']}" fill-opacity=".18" stroke="{t['tan']}" stroke-opacity=".6" stroke-width=".9" stroke-linejoin="round"/>
<circle cx="43.2" cy="-8.6" r="1.3" fill="{t['tan']}"/>
<rect x=".6" y="-9.6" width="1.6" height="2.2" rx=".5" fill="{t['tail']}"/>
</g>
<g fill="{t['page']}" stroke="{t['tan']}" stroke-opacity=".85" stroke-width="1.2">
<circle cx="10" cy="-3.6" r="3.3"/><circle cx="34" cy="-3.6" r="3.3"/></g>
<path class="spokes" d="M7.6 -3.6H12.4M10 -6V-1.2" stroke="{t['tan']}" stroke-opacity=".7" stroke-width=".8"/>
<path class="spokes" d="M31.6 -3.6H36.4M34 -6V-1.2" stroke="{t['tan']}" stroke-opacity=".7" stroke-width=".8"/>
</g></g></g>
</svg>
"""


def main():
    for theme in THEMES:
        (ASSETS / f"skyline-{theme}.svg").write_text(skyline(theme), encoding="utf-8")


if __name__ == "__main__":
    main()
