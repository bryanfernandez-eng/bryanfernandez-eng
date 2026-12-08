import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

FONT = os.environ.get("CAVEAT_TTF")
pytestmark = pytest.mark.skipif(not FONT, reason="set CAVEAT_TTF to the Caveat font file")


@pytest.fixture(scope="module")
def font():
    import build_name
    return build_name.load_font(FONT)


def test_word_path_has_outlines_and_advance(font):
    import build_name
    paths, advance = build_name.word_path(font, "Bryan")
    assert paths.count("<path") == 5
    assert advance > 0


def test_name_svg_is_valid_with_two_animated_lines(font):
    import build_name
    for theme in build_name.THEMES:
        svg = build_name.name_svg(font, theme)
        root = ET.fromstring(svg)
        ns = "{http://www.w3.org/2000/svg}"
        assert len(root.findall(f".//{ns}clipPath")) == 2
        # two handwriting reveals, the underline draw and the glow's breathing
        assert len(root.findall(f".//{ns}animate")) == 4
        assert build_name.THEMES[theme]["name"] in svg


def test_name_svg_glows_and_sparkles_without_location_label(font):
    import build_name
    svg = build_name.name_svg(font, "dark")
    assert 'filter="url(#nameGlow)"' in svg
    assert svg.count('class="spark"') == len(build_name.SPARKLES)
    assert "MIAMI" not in svg and "<text" not in svg
