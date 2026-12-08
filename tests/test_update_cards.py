import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import update_cards as uc  # noqa: E402

TODAY = date(2026, 12, 6)


def days(counts_by_date):
    return [{"date": d, "contributionCount": n} for d, n in counts_by_date.items()]


def repo(stars, langs):
    return {"stargazerCount": stars,
            "languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in langs]}}


def test_streak_counts_back_from_today():
    assert uc.current_streak(days({"2026-12-04": 1, "2026-12-05": 3, "2026-12-06": 2}), TODAY) == 3


def test_streak_survives_empty_today():
    assert uc.current_streak(days({"2026-12-05": 1, "2026-12-04": 1, "2026-12-06": 0}), TODAY) == 2


def test_streak_breaks_on_gap():
    assert uc.current_streak(days({"2026-12-06": 1, "2026-12-04": 5}), TODAY) == 1


def test_streak_zero_when_no_recent_activity():
    assert uc.current_streak(days({"2026-11-01": 4}), TODAY) == 0
    assert uc.current_streak([], TODAY) == 0


def test_top_languages_sums_across_repos_and_ranks():
    repos = [repo(0, [("Python", 300), ("HTML", 100)]), repo(0, [("JavaScript", 500), ("Python", 100)])]
    assert uc.top_languages(repos) == [("JavaScript", 50.0), ("Python", 40.0), ("HTML", 10.0)]


def test_top_languages_limits_and_breaks_ties_by_name():
    repos = [repo(0, [(n, 10) for n in "FEDCBA"])]
    assert [n for n, _ in uc.top_languages(repos, limit=3)] == ["A", "B", "C"]


def test_top_languages_empty():
    assert uc.top_languages([]) == []
    assert uc.top_languages([repo(1, [])]) == []


def test_summarize():
    user = {
        "contributionsCollection": {"contributionCalendar": {
            "totalContributions": 1234,
            "weeks": [{"contributionDays": days({"2026-12-05": 1, "2026-12-06": 1})}],
        }},
        "pullRequests": {"totalCount": 17},
        "repositories": {"nodes": [repo(4, [("JavaScript", 1)]), repo(2, [])]},
    }
    assert uc.summarize(user, TODAY) == {
        "contributions": 1234, "streak": 2, "pull_requests": 17, "stars": 6,
        "languages": [("JavaScript", 100.0)],
    }


def test_305_glyph_cells():
    assert len(uc.lit_cells()) == 11 + 12 + 11


STATS = {"contributions": 1234, "streak": 9, "pull_requests": 17, "stars": 6,
         "languages": [("JavaScript", 50.0), ("C++ & <Go>", 50.0)]}


def test_stats_svg_is_valid_and_shows_numbers():
    for theme in uc.THEMES:
        svg = uc.stats_svg(theme, STATS)
        ET.fromstring(svg)
        assert "1,234" in svg and ">9<" in svg and ">17<" in svg
        assert svg.count('class="lit"') == 34


def test_languages_svg_escapes_names():
    svg = uc.languages_svg("dark", STATS["languages"])
    ET.fromstring(svg)
    assert "C++ &amp; &lt;Go&gt;" in svg


def test_languages_svg_handles_no_languages():
    ET.fromstring(uc.languages_svg("light", []))


def test_buttons_grow_with_label():
    short = uc.button_svg("dark", "email", "Email", False)
    long = uc.button_svg("dark", "portfolio", "Portfolio", False)
    width = lambda s: int(ET.fromstring(s).get("width"))  # noqa: E731
    assert width(long) > width(short)


def test_primary_button_is_filled():
    assert 'fill="#f2c48d"' in uc.button_svg("dark", "resume", "Résumé", True)


def test_write_assets_creates_every_file(tmp_path):
    uc.write_assets(STATS, tmp_path)
    names = {p.name for p in tmp_path.iterdir()}
    for theme in uc.THEMES:
        assert {f"stats-{theme}.svg", f"languages-{theme}.svg"} <= names
        assert {f"btn-{k}-{theme}.svg" for k, _, _ in uc.BUTTONS} <= names


def test_main_requires_token(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    try:
        uc.main([])
    except SystemExit as exc:
        assert "GITHUB_TOKEN" in str(exc)
    else:
        raise AssertionError("expected SystemExit")


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        import io
        import json
        return io.StringIO(json.dumps(self.payload))

    def __exit__(self, *exc):
        return False


def test_fetch_user_raises_on_graphql_errors(monkeypatch):
    monkeypatch.setattr(uc.urllib.request, "urlopen",
                        lambda req, timeout: FakeResponse({"errors": [{"message": "bad"}]}))
    try:
        uc.fetch_user("x", "t")
    except RuntimeError as exc:
        assert "bad" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")


def test_fetch_user_raises_when_user_missing(monkeypatch):
    monkeypatch.setattr(uc.urllib.request, "urlopen",
                        lambda req, timeout: FakeResponse({"data": {"user": None}}))
    try:
        uc.fetch_user("ghost", "t")
    except RuntimeError as exc:
        assert "ghost" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")


def test_fetch_user_sends_token(monkeypatch):
    seen = {}

    def fake(req, timeout):
        seen["auth"] = req.headers["Authorization"]
        return FakeResponse({"data": {"user": {"ok": True}}})

    monkeypatch.setattr(uc.urllib.request, "urlopen", fake)
    assert uc.fetch_user("x", "secret") == {"ok": True}
    assert seen["auth"] == "bearer secret"


def test_bold_labels_get_extra_room():
    assert uc.text_width("Résumé", bold=True) > uc.text_width("Résumé")


def test_language_rows_fold_the_rest_into_other():
    langs = [("JavaScript", 57.4), ("Python", 25.8), ("TypeScript", 11.1), ("CSS", 3.0), ("HTML", 1.6)]
    assert uc.language_rows(langs) == [("JavaScript", 57.4), ("Python", 25.8), ("TypeScript", 11.1), ("Other", 5.7)]
    assert uc.language_rows([("Go", 100.0)]) == [("Go", 100.0)]
    assert uc.language_rows([]) == []


def test_tile_counts_add_up_exactly():
    counts = uc.tile_counts([57.4, 25.8, 11.1, 5.7], 40)
    assert sum(counts) == 40
    assert counts == [23, 10, 5, 2] or counts == [23, 10, 4, 3]
    assert uc.tile_counts([], 40) == []


def test_languages_svg_has_one_tile_per_slot():
    svg = uc.languages_svg("dark", [("JavaScript", 60.0), ("Python", 40.0)])
    ET.fromstring(svg)
    assert svg.count('class="c"') == uc.LANG_TILES
