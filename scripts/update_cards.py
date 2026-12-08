"""Render the README's stats, language and button SVGs from live GitHub data.

Usage: GITHUB_TOKEN=... python scripts/update_cards.py [--login NAME]
"""
import argparse
import json
import os
import random
import sys
import urllib.request
from datetime import date, timedelta
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

THEMES = {
    "dark": {
        "text": "#f0f6fc", "muted": "#8b949e", "subtle": "#c9d1d9", "panel": "#141a22",
        "border": "#30363d", "dim": ["#161b22", "#161b22", "#161b22", "#0e4429"],
        "lit": "#39d353", "greens": ["#39d353", "#2ea043", "#238636", "#196c2e", "#105a24"],
        "primary_bg": "#f2c48d", "primary_text": "#0d1117",
        "lang_tiles": ["#4ae168", "#26a641", "#116329", "#30363d"], "lang_empty": "#161b22",
    },
    "light": {
        "text": "#1f2328", "muted": "#59636e", "subtle": "#1f2328", "panel": "#f6f8fa",
        "border": "#d1d9e0", "dim": ["#ebedf0", "#ebedf0", "#ebedf0", "#cdeed5"],
        "lit": "#2da44e", "greens": ["#1a7f37", "#2da44e", "#4ac26b", "#6fdd8b", "#9be9a8"],
        "primary_bg": "#a3622a", "primary_text": "#ffffff",
        "lang_tiles": ["#116329", "#2da44e", "#8ddb9f", "#d0d7de"], "lang_empty": "#ebedf0",
    },
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
    pullRequests { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}
"""

# 3x5 pixel glyphs for the "305" drawn into the grid.
GLYPHS = {
    "3": ["111", "001", "111", "001", "111"],
    "0": ["111", "101", "101", "101", "111"],
    "5": ["111", "100", "111", "001", "111"],
}
GRID_COLS, GRID_ROWS, TILE, GAP = 15, 7, 20, 6


def fetch_user(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")
    user = payload["data"]["user"]
    if user is None:
        raise RuntimeError(f"GitHub user not found: {login}")
    return user


def current_streak(days, today):
    """Consecutive days with contributions, ending today (or yesterday if today is still empty)."""
    counts = {d["date"]: d["contributionCount"] for d in days}
    day = today if counts.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    streak = 0
    while counts.get(day.isoformat(), 0) > 0:
        streak += 1
        day -= timedelta(days=1)
    return streak


def top_languages(repos, limit=5):
    """[(name, percent)] by bytes across repos, percentages of the total, largest first."""
    totals = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]
    grand = sum(totals.values())
    if grand == 0:
        return []
    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
    return [(name, round(size * 100 / grand, 1)) for name, size in ranked]


def summarize(user, today):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [d for week in calendar["weeks"] for d in week["contributionDays"]]
    repos = user["repositories"]["nodes"]
    return {
        "contributions": calendar["totalContributions"],
        "streak": current_streak(days, today),
        "pull_requests": user["pullRequests"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "languages": top_languages(repos),
    }


def fmt(n):
    return f"{n:,}"


def lit_cells():
    starts = {2: "3", 6: "0", 10: "5"}
    cells = set()
    for x, digit in starts.items():
        for r, row in enumerate(GLYPHS[digit]):
            for c, bit in enumerate(row):
                if bit == "1":
                    cells.add((r + 1, x + c))
    return cells


def grid_svg(theme, top):
    t = THEMES[theme]
    rng = random.Random(305)
    lit = lit_cells()
    rects = []
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            x, y = 8 + c * (TILE + GAP), top + r * (TILE + GAP)
            k = rng.random()
            if (r, c) in lit:
                delay = c * 0.07 + r * 0.02
                rects.append(f'<rect class="lit" x="{x}" y="{y}" width="{TILE}" height="{TILE}" rx="4" '
                             f'style="animation-delay:{delay:.2f}s"/>')
            else:
                fill = t["dim"][int(k * 4)]
                rects.append(f'<rect class="tw" x="{x}" y="{y}" width="{TILE}" height="{TILE}" rx="4" fill="{fill}" '
                             f'style="animation-duration:{3 + k * 3:.1f}s;animation-delay:{k * 4:.1f}s"/>')
    return "\n".join(rects)


def kpi_tiles(theme, stats, top):
    t = THEMES[theme]
    items = [("CONTRIBUTIONS", stats["contributions"]), ("DAY STREAK", stats["streak"]),
             ("PULL REQUESTS", stats["pull_requests"]), ("STARS EARNED", stats["stars"])]
    out = []
    for i, (label, value) in enumerate(items):
        x, y = 8 + (i % 2) * 196, top + (i // 2) * 72
        out.append(
            f'<rect x="{x}" y="{y}" width="188" height="64" rx="10" fill="{t["panel"]}"/>'
            f'<text x="{x + 14}" y="{y + 32}" font-size="22" font-weight="700" fill="{t["text"]}">{fmt(value)}</text>'
            f'<text x="{x + 14}" y="{y + 50}" font-size="10.5" font-weight="600" letter-spacing="1.7" '
            f'fill="{t["muted"]}">{label}</text>'
        )
    return "\n".join(out)


def stats_svg(theme, stats):
    t = THEMES[theme]
    width, height = 400, 404
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT}" role="img" aria-label="Contribution grid spelling 305. {fmt(stats['contributions'])} contributions, {stats['streak']} day streak, {fmt(stats['pull_requests'])} pull requests, {fmt(stats['stars'])} stars.">
<style>
@keyframes lit{{0%,6%{{fill:{t['dim'][0]};transform:scale(1)}}12%{{fill:{t['lit']};transform:scale(1.12)}}16%,82%{{fill:{t['lit']};transform:scale(1)}}92%,100%{{fill:{t['dim'][0]};transform:scale(1)}}}}
@keyframes tw{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.lit{{fill:{t['lit']};transform-box:fill-box;transform-origin:center;animation:lit 6s ease-in-out infinite both}}
.tw{{animation:tw 4s ease-in-out infinite}}
@media (prefers-reduced-motion:reduce){{.lit,.tw{{animation:none}}}}
</style>
{grid_svg(theme, 52)}
{kpi_tiles(theme, stats, 244)}
</svg>
"""


LANG_TILES, LANG_TILE, LANG_GAP, LANG_TOP = 40, 16, 4, 3


def language_rows(languages, top=LANG_TOP):
    """The top languages plus an "Other" row for the rest, as [(name, percent)]."""
    shown = list(languages[:top])
    other = round(100 - sum(p for _, p in shown), 1)
    return shown + [("Other", other)] if shown and other > 0 else shown


def tile_counts(percents, total):
    """Split `total` tiles by percentage, rounding by largest remainder so they add up exactly."""
    if not percents:
        return []
    raw = [p * total / sum(percents) for p in percents]
    counts = [int(r) for r in raw]
    by_remainder = sorted(range(len(raw)), key=lambda i: raw[i] - counts[i], reverse=True)
    for i in by_remainder[:total - sum(counts)]:
        counts[i] += 1
    return counts


def languages_svg(theme, languages):
    """A row of tiles (one per 2.5%) like the 305 grid, with stat-style figures underneath."""
    t = THEMES[theme]
    rows = language_rows(languages)
    step = LANG_TILE + LANG_GAP
    width, height = LANG_TILES * step - LANG_GAP, 112
    empty = "".join(f'<rect x="{i * step}" y="30" width="{LANG_TILE}" height="{LANG_TILE}" rx="4" fill="{t["lang_empty"]}"/>'
                    for i in range(LANG_TILES))
    tiles, i = [], 0
    for k, count in enumerate(tile_counts([p for _, p in rows], LANG_TILES)):
        for _ in range(count):
            tiles.append(f'<rect class="c" x="{i * step}" y="30" width="{LANG_TILE}" height="{LANG_TILE}" rx="4" '
                         f'fill="{t["lang_tiles"][k]}" style="animation-delay:{.25 + i * .035:.3f}s"/>')
            i += 1
    legend = []
    col = width / max(len(rows), 1)
    for k, (name, pct) in enumerate(rows):
        x = round(k * col, 1)
        legend.append(
            f'<text x="{x}" y="86" font-size="22" font-weight="700" fill="{t["text"]}">{pct:g}%</text>'
            f'<rect x="{x}" y="96" width="9" height="9" rx="2.5" fill="{t["lang_tiles"][k]}"/>'
            f'<text x="{x + 15}" y="104.5" font-size="10.5" font-weight="600" letter-spacing="1.7" '
            f'fill="{t["muted"]}">{escape(name.upper())}</text>')
    summary = ", ".join(f"{n} {p:g}%" for n, p in rows)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT}" role="img" aria-label="Most used languages: {escape(summary)}">
<style>
@keyframes pop{{0%{{opacity:0;transform:scale(.4)}}70%{{opacity:1;transform:scale(1.12)}}100%{{opacity:1;transform:scale(1)}}}}
.c{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .45s ease-out forwards}}
@media (prefers-reduced-motion:reduce){{.c{{animation:none;opacity:1}}}}
</style>
<text x="0" y="13" font-size="11" font-weight="600" letter-spacing="2.2" fill="{t['muted']}">MOST USED LANGUAGES</text>
{empty}
{chr(10).join(tiles)}
{chr(10).join(legend)}
</svg>
"""


ICONS = {
    "portfolio": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.5 3.8 5.5 3.8 9s-1.3 6.5-3.8 9c-2.5-2.5-3.8-5.5-3.8-9S9.5 5.5 12 3z"/>',
    "resume": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10v7M8 7v.01M12 17v-7M12 13c0-2 1.2-3 2.7-3S17 11 17 13v4"/>',
    "email": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
}
BUTTONS = [("portfolio", "Portfolio", False), ("resume", "Résumé", True),
           ("linkedin", "LinkedIn", False), ("email", "Email", False)]
# Rough per-character advance for 13px system UI text; good enough to size pills.
TEXT_PX = {"upper": 8.6, "lower": 7.1, "narrow": 3.6}


def text_width(label, bold=False):
    width = 0.0
    for ch in label:
        if ch in "iljI.":
            width += TEXT_PX["narrow"]
        elif ch.isupper():
            width += TEXT_PX["upper"]
        else:
            width += TEXT_PX["lower"]
    return width * (1.08 if bold else 1.0)


def button_svg(theme, key, label, primary):
    t = THEMES[theme]
    width, height = round(12 + 15 + 7 + text_width(label, primary) + 14), 34
    fill = t["primary_bg"] if primary else "none"
    stroke = t["primary_bg"] if primary else t["border"]
    color = t["primary_text"] if primary else t["subtle"]
    weight = "600" if primary else "500"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT}" role="img" aria-label="{escape(label)}">
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="{(height - 1) / 2}" fill="{fill}" stroke="{stroke}"/>
<g transform="translate(12 9.5) scale(0.625)" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</g>
<text x="34" y="21.5" font-size="13" font-weight="{weight}" fill="{color}">{escape(label)}</text>
</svg>
"""


def write_assets(stats, out_dir=ASSETS):
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (out_dir / f"stats-{theme}.svg").write_text(stats_svg(theme, stats), encoding="utf-8")
        (out_dir / f"languages-{theme}.svg").write_text(languages_svg(theme, stats["languages"]), encoding="utf-8")
        for key, label, primary in BUTTONS:
            (out_dir / f"btn-{key}-{theme}.svg").write_text(button_svg(theme, key, label, primary), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", default="bryanfernandez-eng")
    args = parser.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    stats = summarize(fetch_user(args.login, token), date.today())
    write_assets(stats)
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
