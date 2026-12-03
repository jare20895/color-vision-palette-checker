import io
import json
import sys

import pytest

from color_vision_palette_checker.cli import main


def test_brand_palette_fails_with_deutan_error(examples, capsys):
    assert main([str(examples / "brand-palette.json"), "--format", "json"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["summary"]["error"] == 1
    assert report["findings"][0]["simulation"] == "deutan"


def test_distinct_palette_is_clean(examples, capsys):
    assert main([str(examples / "distinct-palette.json")]) == 0
    assert "No findings" in capsys.readouterr().out


def test_fail_on_never_exits_zero(examples, capsys):
    assert main([str(examples / "brand-palette.json"), "--fail-on", "never"]) == 0


def test_invalid_palette_exits_two(examples, capsys):
    assert main([str(examples / "invalid-palette.json")]) == 2
    assert "unknown token" in capsys.readouterr().err


def test_threshold_flag_changes_outcome(examples, capsys):
    assert main([str(examples / "brand-palette.json"), "--threshold", "1", "--format", "json"]) == 0


def test_output_is_deterministic(examples, tmp_path):
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    main(
        [str(examples / "brand-palette.json"), "--format", "json", "--out", str(first), "--fail-on", "never"]
    )
    main(
        [str(examples / "brand-palette.json"), "--format", "json", "--out", str(second), "--fail-on", "never"]
    )
    assert first.read_text() == second.read_text()


def test_html_swatch_sheet_matches_golden(examples, monkeypatch, capsys):
    monkeypatch.chdir(examples.parent)
    assert main(["examples/brand-palette.json", "--format", "html"]) == 1
    out = capsys.readouterr().out
    assert out == (examples / "brand-swatches.html").read_text(encoding="utf-8")


def test_html_swatch_sheet_marks_the_flagged_cell_and_has_no_external_assets(examples, capsys):
    main([str(examples / "brand-palette.json"), "--format", "html"])
    out = capsys.readouterr().out
    assert out.startswith("<!doctype html>")
    assert out.count('<td class="error">') == 1
    assert "ΔE 7.55 (error)" in out
    assert "<script" not in out and "http" not in out
    # Seven tokens and three pairs, each under four visions.
    assert out.count("<tr><th scope=") == 10
    assert out.count('class="swatch"') == 7 * 4 + 3 * 4 * 2


def test_html_swatch_sheet_escapes_token_names(tmp_path, capsys):
    palette = tmp_path / "p.json"
    palette.write_text(
        json.dumps({"tokens": {"<b>a</b>": "#000000", "b": "#ffffff"}, "pairs": [["<b>a</b>", "b"]]}),
        encoding="utf-8",
    )
    assert main([str(palette), "--format", "html"]) == 0
    out = capsys.readouterr().out
    assert "<b>a</b>" not in out
    assert "&lt;b&gt;a&lt;/b&gt;" in out


@pytest.mark.parametrize("value", ["nan", "inf", "-inf", "0", "-5", "ten"])
def test_threshold_must_be_finite_and_positive(examples, value, capsys):
    with pytest.raises(SystemExit) as exc:
        main([str(examples / "distinct-palette.json"), "--threshold", value])
    assert exc.value.code == 2
    assert "--threshold" in capsys.readouterr().err


def test_json_report_is_strict_json(examples, capsys):
    main([str(examples / "brand-palette.json"), "--format", "json", "--threshold", "25.5"])
    out = capsys.readouterr().out
    json.loads(out, parse_constant=lambda name: pytest.fail(f"non-standard JSON constant {name}"))


def test_unwritable_out_path_exits_two_with_message(examples, tmp_path, capsys):
    target = tmp_path / "missing-dir" / "r.md"
    assert main([str(examples / "brand-palette.json"), "--out", str(target)]) == 2
    err = capsys.readouterr().err
    assert "cannot write" in err and "Traceback" not in err
    assert not target.exists()


def test_deeply_nested_json_exits_two(tmp_path, capsys):
    palette = tmp_path / "deep.json"
    palette.write_text("[" * 100_000, encoding="utf-8")
    assert main([str(palette)]) == 2
    assert "nested too deeply" in capsys.readouterr().err


def test_markdown_escapes_pipes_in_token_names(tmp_path, capsys):
    palette = tmp_path / "p.json"
    palette.write_text(
        json.dumps({"tokens": {"a|b": "#ffffff", "c": "#fffffe"}, "pairs": [["a|b", "c"]]}),
        encoding="utf-8",
    )
    assert main([str(palette)]) == 1
    rows = [line for line in capsys.readouterr().out.splitlines() if line.startswith("| error")]
    assert len(rows) == 4
    # Six cells per row: the escaped pipe does not start a seventh.
    assert all(row.replace("\\|", "").count("|") == 7 for row in rows)
    assert "a\\|b" in rows[0]


def test_report_is_written_as_utf8_whatever_the_console_encoding(examples, monkeypatch):
    raw = io.BytesIO()
    console = io.TextIOWrapper(raw, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)
    assert main([str(examples / "brand-palette.json")]) == 1
    console.flush()
    assert "ΔE2000" in raw.getvalue().decode("utf-8")
