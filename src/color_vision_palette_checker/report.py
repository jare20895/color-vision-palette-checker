"""JSON and Markdown rendering. Deterministic ordering for CI diffs."""

from __future__ import annotations

import html
import json
from typing import Any

from . import __version__
from .checker import Finding, palette_colors
from .color import RGB, SIMULATIONS, ciede2000, simulate, to_lab

SAFE_BOUNDARY = (
    "Local palette files only; an automated aid that complements, not replaces, manual and "
    "assistive-technology testing. Simulations use Machado et al. (2009) at full severity."
)


def render_json(name: str, threshold: float, findings: list[Finding]) -> str:
    payload = {
        "tool": "color-vision-palette-checker",
        "version": __version__,
        "safe_boundary": SAFE_BOUNDARY,
        "palette": name,
        "threshold_delta_e": threshold,
        "summary": {
            "error": sum(f.severity == "error" for f in findings),
            "warning": sum(f.severity == "warning" for f in findings),
        },
        "findings": [
            {
                "rule": f.rule,
                "severity": f.severity,
                "path": f.path,
                "simulation": f.simulation,
                "delta_e": f.delta_e,
                "contrast": f.contrast,
                "message": f.message,
            }
            for f in findings
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def render_markdown(name: str, threshold: float, findings: list[Finding]) -> str:
    lines = [
        f"# Color Vision Palette Report: {name}",
        "",
        f"- Threshold: ΔE2000 below {threshold}",
        f"- Errors: {sum(f.severity == 'error' for f in findings)}",
        f"- Warnings: {sum(f.severity == 'warning' for f in findings)}",
        "",
    ]
    if findings:
        lines += [
            "| Severity | Pair | Vision | ΔE2000 | Contrast | Message |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        lines += [
            f"| {f.severity} | `{f.path}` | {f.simulation} | {f.delta_e} | {f.contrast}:1 | {_cell(f.message)} |"
            for f in findings
        ]
    else:
        lines.append("No findings: every declared pair stays distinguishable under every simulation.")
    lines += ["", f"_{SAFE_BOUNDARY}_", ""]
    return "\n".join(lines)


def _cell(text: str) -> str:
    """Escape characters that would end a Markdown table cell or row."""
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ")


VISION_LABELS = {
    "none": "Normal vision",
    "protan": "Protanopia",
    "deutan": "Deuteranopia",
    "tritan": "Tritanopia",
}


def to_hex(rgb: RGB) -> str:
    return "#" + "".join(f"{round(min(max(c, 0.0), 1.0) * 255):02x}" for c in rgb)


def _swatch(rgb: RGB) -> str:
    hexcode = to_hex(rgb)
    return (
        f'<span class="swatch" style="background:{hexcode}" role="img" aria-label="{hexcode}"></span>'
        f"<code>{hexcode}</code>"
    )


def render_html(name: str, threshold: float, findings: list[Finding], palette: dict[str, Any]) -> str:
    """A self-contained swatch sheet: each token and each declared pair under every simulation.

    No scripts and no external assets, so the file can be attached to a review or opened offline.
    """
    e = html.escape
    colors = palette_colors(palette)
    head = "".join(f"<th>{VISION_LABELS[s]}</th>" for s in SIMULATIONS)
    token_rows = "\n".join(
        f'<tr><th scope="row"><code>{e(token)}</code></th>'
        + "".join(f"<td>{_swatch(simulate(rgb, s))}</td>" for s in SIMULATIONS)
        + "</tr>"
        for token, rgb in colors.items()
    )
    flagged = {(f.path, f.simulation): f for f in findings}
    pair_rows = []
    for index, (a, b) in enumerate(palette["pairs"]):
        cells = []
        for s in SIMULATIONS:
            sa, sb = simulate(colors[a], s), simulate(colors[b], s)
            de = ciede2000(to_lab(sa), to_lab(sb))
            finding = flagged.get((f"pairs[{index}]", s))
            status = finding.severity if finding else "ok"
            cells.append(
                f'<td class="{status}"><div class="pair">{_swatch(sa)}{_swatch(sb)}</div>'
                f"ΔE {de:.2f}{f' ({status})' if finding else ''}</td>"
            )
        pair_rows.append(
            f'<tr><th scope="row"><code>{e(a)}</code> vs <code>{e(b)}</code></th>{"".join(cells)}</tr>'
        )
    errors = sum(f.severity == "error" for f in findings)
    warnings = sum(f.severity == "warning" for f in findings)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Swatch sheet: {e(name)}</title>
<style>
:root {{ color-scheme: light dark; --fg: #1d1d1f; --bg: #ffffff; --line: #d0d0d5; --err: #b3261e; --warn: #8a5300; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fg: #ececf0; --bg: #17171a; --line: #3a3a40; --err: #f07a70; --warn: #e0a040; }} }}
body {{ font: 15px/1.5 system-ui, sans-serif; color: var(--fg); background: var(--bg); margin: 0 auto; max-width: 1100px; padding: 16px; }}
.scroll {{ overflow-x: auto; }}
table {{ border-collapse: collapse; margin-bottom: 24px; }}
th, td {{ border: 1px solid var(--line); padding: 6px 8px; text-align: left; vertical-align: top; }}
.swatch {{ display: inline-block; width: 28px; height: 28px; border: 1px solid var(--line); border-radius: 4px; vertical-align: middle; margin-right: 4px; }}
.pair {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 4px; }}
td.error {{ outline: 3px solid var(--err); outline-offset: -3px; color: var(--err); }}
td.warning {{ outline: 3px dashed var(--warn); outline-offset: -3px; color: var(--warn); }}
</style>
</head>
<body>
<h1>Swatch sheet: {e(name)}</h1>
<p>Threshold: ΔE2000 below {threshold}. Errors: {errors}. Warnings: {warnings}.
Flagged cells are outlined (solid for errors, dashed for warnings).</p>
<h2>Declared pairs</h2>
<div class="scroll"><table>
<thead><tr><th>Pair</th>{head}</tr></thead>
<tbody>
{chr(10).join(pair_rows)}
</tbody>
</table></div>
<h2>Tokens</h2>
<div class="scroll"><table>
<thead><tr><th>Token</th>{head}</tr></thead>
<tbody>
{token_rows}
</tbody>
</table></div>
<p><em>{e(SAFE_BOUNDARY)}</em></p>
</body>
</html>
"""
