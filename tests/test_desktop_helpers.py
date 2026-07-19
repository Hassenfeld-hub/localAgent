from app.desktop_theme import THEME


def test_theme_tokens_match_design():
    assert THEME["bg"] == "#151A17"
    assert THEME["amber"] == "#E0A458"
    assert THEME["paper"] == "#ECE6D6"
    assert THEME["sage"] == "#7FA67A"
    assert THEME["rust"] == "#B5573A"