import pytest

from color_vision_palette_checker.checker import check, validate_palette
from color_vision_palette_checker.color import ColorError


def palette(tokens, pairs):
    return {"tokens": tokens, "pairs": pairs}


def test_distinct_pair_has_no_findings():
    assert check(palette({"blue": "#0072b2", "orange": "#e69f00"}, [["blue", "orange"]])) == []


def test_green_red_pair_is_flagged_under_deutan():
    findings = check(palette({"ok": "#1a7f37", "bad": "#c62828"}, [["ok", "bad"]]))
    assert any(f.simulation == "deutan" for f in findings)
    assert all(f.delta_e < 10 for f in findings)


def test_error_only_when_contrast_also_fails_three_to_one():
    findings = check(palette({"ok": "#1a7f37", "bad": "#c62828"}, [["ok", "bad"]]))
    deutan = next(f for f in findings if f.simulation == "deutan")
    assert (deutan.severity == "error") == (deutan.contrast < 3.0)


def test_alias_tokens_resolve_and_chains_detected():
    findings = check(palette({"a": "#ffffff", "b": "{a}"}, [["a", "b"]]))
    assert len(findings) == 4  # identical colors fail every simulation
    with pytest.raises(ColorError, match="cycle"):
        validate_palette(palette({"a": "{b}", "b": "{a}"}, [["a", "b"]]))


def test_long_alias_chain_resolves_without_recursion_error():
    # 1,500 links is past Python's default recursion limit of 1,000.
    tokens = {"a0": "#000000"} | {f"a{i}": f"{{a{i - 1}}}" for i in range(1, 1500)}
    findings = check(palette(tokens, [["a0", "a1499"]]))
    assert len(findings) == 4  # the chain ends at the same color


def test_alias_cycle_deeper_than_two_is_detected():
    with pytest.raises(ColorError, match="cycle"):
        validate_palette(palette({"x": "{a}", "a": "{b}", "b": "{c}", "c": "{a}"}, [["x", "a"]]))


def test_findings_follow_pair_order_past_ten_pairs():
    tokens = {f"t{i}": "#000000" for i in range(12)}
    findings = check(palette(tokens, [[f"t{i}", f"t{i}"] for i in range(12)]))
    paths = list(dict.fromkeys(f.path for f in findings))
    assert paths == [f"pairs[{i}]" for i in range(12)]


def test_warning_tier_fires_above_the_default_threshold():
    # Contrast 3.04:1 with ΔE 26.22: a warning needs a threshold of about 25 or more.
    p = palette({"a": "#000000", "b": "#5a5a5a"}, [["a", "b"]])
    assert check(p) == []
    findings = check(p, threshold=30.0)
    assert [f.severity for f in findings] == ["warning"] * 4
    assert {f.delta_e for f in findings} == {26.22}


def test_threshold_controls_flagging():
    p = palette({"ok": "#1a7f37", "bad": "#c62828"}, [["ok", "bad"]])
    assert check(p, threshold=1.0) == []


@pytest.mark.parametrize(
    "bad",
    [
        "not a dict",
        {"tokens": {}, "pairs": [["a", "b"]]},
        {"tokens": {"a": "#fff"}, "pairs": []},
        {"tokens": {"a": "#fff"}, "pairs": [["a", "missing"]]},
        {"tokens": {"a": "#fff"}, "pairs": [["a"]]},
        {"tokens": {"a": "#12"}, "pairs": [["a", "a"]]},
    ],
)
def test_invalid_palettes_are_rejected(bad):
    with pytest.raises(ColorError):
        check(bad)
