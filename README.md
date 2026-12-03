# color-vision-palette-checker

`color-vision-palette-checker` is a standard-library Python CLI that simulates protanopia, deuteranopia, and tritanopia on a design palette and flags color pairs that become hard to tell apart. For each declared pair it computes the CIEDE2000 difference under normal vision and under each simulation, and it marks a pair as an error when it is also below the WCAG 3:1 non-text contrast ratio.

## Safe Public Boundary

Local palette files only. This is an automated aid that complements, not replaces, manual and assistive-technology testing. Simulations use the Machado, Oliveira & Fernandes (2009) matrices at full severity, which model dichromacy; they do not model anomalous trichromacy or individual differences.

## Install

```bash
pip install .
# or, for development
pip install -e ".[dev]"
```

Requires Python 3.11+. No runtime dependencies (standard library only). The test suite has been run on Python 3.11.18, 3.12.3, and 3.13.18 on Linux.

## Palette Format

Palettes are JSON files (read as UTF-8). YAML is not read: a YAML file fails with exit 2 and a JSON parse error such as `Expecting value: line 1 column 1 (char 0)`.

```json
{
  "tokens": {
    "status.success": "#1a7f37",
    "status.error": "#c62828",
    "brand.accent": "{status.error}",
    "neutral.text": "rgb(33, 33, 33)"
  },
  "pairs": [
    ["status.success", "status.error"],
    ["brand.accent", "neutral.text"]
  ]
}
```

- `tokens`: names to colors. Colors are `#rgb`, `#rrggbb` (either letter case), or `rgb(r, g, b)` with integer components 0 to 255 written in ASCII digits; surrounding spaces are ignored. Nothing else is accepted: hex without the leading `#`, `#rrggbbaa`, `rgba()`, percentages, the space-separated `rgb(r g b)` form, `hsl()`, and color names all fail with exit 2. A value of `{other.token}` is an alias; alias cycles and unknown aliases are rejected.
- `pairs`: a non-empty list of two token names. Every name must exist in `tokens`.

## Usage

```bash
color-vision-palette-checker PALETTE [--format md|json|html] [--out FILE] [--threshold DELTA_E] [--fail-on error|warning|never]
```

```bash
color-vision-palette-checker examples/brand-palette.json
color-vision-palette-checker examples/brand-palette.json --format json --out report.json --fail-on warning
```

Run from source without installing:

```bash
PYTHONPATH=src python -m color_vision_palette_checker examples/distinct-palette.json
```

## Rules

| Rule | Severity | Flags |
| --- | --- | --- |
| `indistinguishable-pair` | error | A pair whose ΔE2000 is below the threshold under normal vision or a simulation **and** whose contrast ratio is below 3:1. |
| `indistinguishable-pair` | warning | The same ΔE check failing while contrast is at least 3:1. |

The default threshold is ΔE2000 10. Each finding names the pair, the simulation, the ΔE and contrast values, and the threshold used. Contrast is computed between the two simulated colors, not against a background. Only the declared pairs are checked; tokens that appear in no pair are shown in the HTML sheet but never produce a finding.

**Warnings practically never appear at the default threshold.** Two colors with at least 3:1 contrast differ so much in lightness that their ΔE2000 is far above 10. The smallest ΔE2000 found for any pair with at least 3:1 contrast was about 24.7 (an exhaustive search over grays gave 24.66 for `#242424` against `#6d6d6d`, contrast 3.0:1; 300,000 random pairs under all four kinds of vision gave nothing lower). So at the default threshold every finding is an error, and `--fail-on warning` behaves like `--fail-on error`. A warning needs a threshold of about 25 or more; for example `#000000` against `#5a5a5a` gives warnings at `--threshold 30` (ΔE 26.22, contrast 3.04:1); a test checks exactly that case.

`--threshold` must be a finite number above 0. `nan`, `inf`, 0, and negative values are rejected with a usage message and exit 2, so the JSON report is always strict JSON.

## Output

- `--format md` writes a summary and a findings table, or a sentence saying no pair failed. A `|` in a token name is escaped so the table keeps its columns.
- `--format json` writes `threshold_delta_e`, `summary`, and `findings` with rule, severity, pair path, simulation, ΔE, contrast, and message.
- `--format html` writes a self-contained swatch sheet: each declared pair and each token under normal vision, protanopia, deuteranopia, and tritanopia, with the hex value under each swatch and the ΔE2000 for each pair. Flagged pair cells are outlined (solid for errors, dashed for warnings). The page has no scripts and loads nothing. `examples/brand-swatches.html` is the sheet for the brand palette. The exit code follows `--fail-on` as for the other formats.

Findings are listed in the order of `pairs` in the file, then by vision (normal, protanopia, deuteranopia, tritanopia). Reports are written as UTF-8, to stdout or to `--out`, whatever the console encoding.

## Exit Codes

| Code | Meaning |
| --- | --- |
| 0 | No finding at or above `--fail-on` (default `error`). |
| 1 | At least one finding at or above `--fail-on`. |
| 2 | The palette could not be read, parsed, or validated; an argument was invalid (such as `--threshold nan`); or the report could not be written to `--out`. |

If `--out` names a file that cannot be written (for example, in a directory that does not exist), the tool prints `cannot write <path>: <reason>` on stderr and exits 2.

## Non-goals

- Anomalous trichromacy, severity below 1.0, or individual vision profiles.
- Background-aware contrast checks; only pairs are compared.
- Reading YAML palettes. The format is JSON in v0.1.0.

## Development

```bash
pip install -e ".[dev]"
pytest -q
ruff check src tests
```

`tests/data/ciede2000-sharma.txt` is the published CIEDE2000 test table (Sharma, Wu & Dalal 2005), and `tests/data/machado-reference.json` holds simulation outputs from colorspacious used as an independent cross-check. Neither is needed at run time.

See [validation.md](validation.md) for the executed evidence and [issues.md](issues.md) for known defects.
