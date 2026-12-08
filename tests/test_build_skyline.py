import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import build_skyline  # noqa: E402


def test_skyline_is_valid_svg_with_car_for_each_theme():
    for theme, t in build_skyline.THEMES.items():
        svg = build_skyline.skyline(theme)
        ET.fromstring(svg)
        assert svg.count('class="car"') == 1
        assert f'fill="{t["page"]}"' in svg  # car body hides the lines behind it
        assert "prefers-reduced-motion" in svg


def test_main_writes_both_themes(tmp_path, monkeypatch):
    monkeypatch.setattr(build_skyline, "ASSETS", tmp_path)
    build_skyline.main()
    assert {p.name for p in tmp_path.iterdir()} == {"skyline-dark.svg", "skyline-light.svg"}
