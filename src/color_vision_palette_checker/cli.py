"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from . import __version__
from .checker import DEFAULT_THRESHOLD, check
from .color import ColorError
from .report import render_html, render_json, render_markdown

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_INVALID = 2
SEVERITY_RANK = {"warning": 1, "error": 2}


def positive_threshold(text: str) -> float:
    """argparse type: a finite ΔE2000 threshold above zero (rejects nan, inf, 0, and negatives)."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid number: {text!r}") from None
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError(f"must be a finite number above 0, got {text!r}")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="color-vision-palette-checker",
        description="Simulate color vision deficiencies on a palette and flag pairs that become hard to tell apart.",
    )
    parser.add_argument("palette", type=Path, help="JSON palette with `tokens` and `pairs`")
    parser.add_argument(
        "--format",
        choices=("json", "md", "html"),
        default="md",
        help="report format; html is a self-contained swatch sheet (default: md)",
    )
    parser.add_argument("--out", type=Path, help="write the report to a file instead of stdout")
    parser.add_argument(
        "--threshold",
        type=positive_threshold,
        default=DEFAULT_THRESHOLD,
        help=f"ΔE2000 below which a pair is flagged (default: {DEFAULT_THRESHOLD})",
    )
    parser.add_argument(
        "--fail-on",
        choices=("error", "warning", "never"),
        default="error",
        help="exit 1 when a finding at or above this severity exists (default: error)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        palette = json.loads(args.palette.read_text(encoding="utf-8"))
        findings = check(palette, args.threshold)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ColorError) as exc:
        print(f"color-vision-palette-checker: {args.palette}: {exc}", file=sys.stderr)
        return EXIT_INVALID
    except RecursionError:
        print(f"color-vision-palette-checker: {args.palette}: JSON is nested too deeply", file=sys.stderr)
        return EXIT_INVALID

    name = args.palette.as_posix()
    if args.format == "html":
        report = render_html(name, args.threshold, findings, palette)
    elif args.format == "json":
        report = render_json(name, args.threshold, findings)
    else:
        report = render_markdown(name, args.threshold, findings)
    if args.out:
        try:
            args.out.write_text(report, encoding="utf-8")
        except OSError as exc:
            print(f"color-vision-palette-checker: cannot write {args.out}: {exc}", file=sys.stderr)
            return EXIT_INVALID
    else:
        _write_stdout(report)

    if args.fail_on != "never" and any(
        SEVERITY_RANK[f.severity] >= SEVERITY_RANK[args.fail_on] for f in findings
    ):
        return EXIT_FINDINGS
    return EXIT_OK


def _write_stdout(report: str) -> None:
    """Write the report as UTF-8, whatever the console encoding (reports contain ΔE and token names)."""
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is None:  # replaced stream, such as pytest's capsys
        sys.stdout.write(report)
        return
    sys.stdout.flush()
    buffer.write(report.encode("utf-8"))
    buffer.flush()


if __name__ == "__main__":
    raise SystemExit(main())
