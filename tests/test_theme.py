import pytest

from voice_cloning.ui.theme import THEMES, stylesheet


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


@pytest.mark.parametrize("theme", THEMES.values(), ids=THEMES.keys())
@pytest.mark.parametrize("text, background", [
    ("text", "background"), ("text", "surface"), ("text", "sidebar"), ("muted", "background"),
    ("muted", "surface"), ("text", "raised"), ("muted", "raised"), ("text", "hero"), ("muted", "hero"), ("muted", "sidebar"), ("on_accent", "accent"), ("error", "background"),
])
def test_text_has_enough_contrast(theme, text, background):
    high, low = sorted((luminance(theme[text]), luminance(theme[background])), reverse=True)
    assert (high + 0.05) / (low + 0.05) >= 4.5


def test_stylesheet_has_no_unfilled_colors():
    for theme in THEMES.values():
        assert "$" not in stylesheet(theme)
