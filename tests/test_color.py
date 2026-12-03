import json
from pathlib import Path

import pytest

from color_vision_palette_checker.color import (
    ColorError,
    ciede2000,
    contrast_ratio,
    parse_color,
    simulate,
    to_lab,
)


def test_parse_accepts_hex_short_long_and_rgb_function():
    assert parse_color("#fff") == (1.0, 1.0, 1.0)
    assert parse_color("#000000") == (0.0, 0.0, 0.0)
    assert parse_color(" #ABCDEF ") == parse_color("#abcdef")
    assert parse_color("rgb(255, 0, 0)") == (1.0, 0.0, 0.0)


@pytest.mark.parametrize("value", ["fff", "000000", "rgb(\u0661\u0662, 0, 0)", "#fff\n#000", "#12345"])
def test_parse_rejects_hex_without_hash_and_non_ascii_digits(value):
    # The README accepts only #rgb, #rrggbb, and rgb(r, g, b) with ASCII digits.
    with pytest.raises(ColorError, match="unsupported color"):
        parse_color(value)


def test_parse_rejects_unknown_and_out_of_range():
    with pytest.raises(ColorError):
        parse_color("#12")
    with pytest.raises(ColorError):
        parse_color("rgb(300, 0, 0)")


def test_lab_reference_values_for_black_and_white():
    assert to_lab((0.0, 0.0, 0.0))[0] == pytest.approx(0.0, abs=1e-6)
    assert to_lab((1.0, 1.0, 1.0))[0] == pytest.approx(100.0, abs=0.01)


# Reference pairs from Sharma, Wu & Dalal (2005), CIEDE2000 test data.
@pytest.mark.parametrize(
    ("lab1", "lab2", "expected"),
    [
        ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
        ((50.0, -1.0, 2.0), (50.0, 0.0, 0.0), 2.3669),  # second vector: see validation.md
    ],
)
def test_ciede2000_matches_published_reference_pairs(lab1, lab2, expected):
    assert ciede2000(lab1, lab2) == pytest.approx(expected, abs=1e-3)


DATA = Path(__file__).parent / "data"


def _sharma_pairs():
    rows = []
    for line in (DATA / "ciede2000-sharma.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            v = [float(x) for x in line.split()]
            rows.append((tuple(v[0:3]), tuple(v[3:6]), v[6]))
    return rows


SHARMA = _sharma_pairs()


def test_sharma_table_is_complete():
    assert len(SHARMA) == 34


# The full published table (Sharma, Wu & Dalal 2005), in both argument orders. The published values
# have four decimals, so a correct implementation is within 5e-5 of each.
@pytest.mark.parametrize(("lab1", "lab2", "expected"), SHARMA, ids=[f"pair-{i}" for i in range(1, 35)])
def test_ciede2000_matches_the_full_sharma_table(lab1, lab2, expected):
    assert ciede2000(lab1, lab2) == pytest.approx(expected, abs=5e-5)
    assert ciede2000(lab2, lab1) == pytest.approx(expected, abs=5e-5)


MACHADO_REFERENCE = json.loads((DATA / "machado-reference.json").read_text(encoding="utf-8"))["expected"]


# Pure and secondary colors at full severity, against outputs from colorspacious, an independent
# implementation of the same Machado et al. (2009) model (see tests/data/machado-reference.json).
@pytest.mark.parametrize(
    ("kind", "color", "expected"),
    [(k, c, e) for k, colors in MACHADO_REFERENCE.items() for c, e in colors.items()],
)
def test_simulation_matches_reference_outputs_for_pure_colors(kind, color, expected):
    assert simulate(parse_color(color), kind) == pytest.approx(tuple(expected), abs=1e-6)


def test_ciede2000_is_zero_for_identical_colors_and_symmetric():
    lab = to_lab(parse_color("#1a7f37"))
    assert ciede2000(lab, lab) == pytest.approx(0.0, abs=1e-9)
    other = to_lab(parse_color("#c62828"))
    assert ciede2000(lab, other) == pytest.approx(ciede2000(other, lab), abs=1e-9)


@pytest.mark.parametrize("kind", ["protan", "deutan", "tritan"])
def test_neutral_gray_is_unchanged_by_simulation(kind):
    gray = (0.5, 0.5, 0.5)
    assert all(abs(a - b) < 1e-3 for a, b in zip(simulate(gray, kind), gray, strict=True))


def test_protan_moves_saturated_red_toward_brown_not_gray():
    red = parse_color("#ff0000")
    sim = simulate(red, "protan")
    assert sim != red
    assert sim[0] > sim[1]  # still reddish-brown, not neutral


def test_contrast_ratio_is_symmetric_and_bounded():
    black, white = (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
    assert contrast_ratio(black, white) == pytest.approx(21.0, abs=1e-6)
    assert contrast_ratio(white, black) == contrast_ratio(black, white)


def test_to_hex_rounds_and_clamps():
    from color_vision_palette_checker.report import to_hex

    assert to_hex((1.0, 0.0, 0.5)) == "#ff0080"
    assert to_hex((1.2, -0.1, 0.0)) == "#ff0000"
