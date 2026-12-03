# Validation

Run from the project folder on Linux with Python 3.12. Tests and lint ran in a virtualenv with `pip install -e ".[dev]"`. CLI checks ran from a separate fresh virtualenv with a non-editable `pip install .`.

## Commands Run

```bash
pytest -q
ruff check src tests
ruff format --check src tests

color-vision-palette-checker examples/brand-palette.json --format md          # exit code checked
color-vision-palette-checker examples/distinct-palette.json                   # exit code checked
color-vision-palette-checker examples/brand-palette.json --fail-on never
color-vision-palette-checker examples/brand-palette.json --threshold 1        # exit code checked
color-vision-palette-checker examples/invalid-palette.json                    # exit code checked
color-vision-palette-checker --version
```

## Input Used

- `examples/brand-palette.json`: green (`#1a7f37`) and red (`#c62828`) status colors, a brand blue, an alias, and an RGB neutral. Pairs: status colors, brand against success, and text against background.
- `examples/distinct-palette.json`: the Okabe–Ito blue and orange and black and white. Expected to pass.
- `examples/invalid-palette.json`: an invalid hex value, a cyclic alias, and a pair naming an unknown token.

## Output Produced

### Tests and lint

- `pytest -q`: `28 passed in 0.03s` _(Note: first round only. The suite is now 114 tests; see "Pre-release fixes" at the end.)_
- `ruff check src tests`: `All checks passed!`
- `ruff format --check src tests`: formatted before the final check.

### Brand palette

| Severity | Pair | Vision | ΔE2000 | Contrast | Message |
| --- | --- | --- | --- | --- | --- |
| error | `pairs[0]` | deutan | 7.55 | 1.13:1 | status.success and status.error differ by ΔE 7.55 under deutan (threshold 10.0); contrast 1.13:1, below 3.0:1 |

The brand-blue pair and the text pair were not flagged. Green and red become nearly indistinguishable under deuteranopia, and that is the reported error. Normal vision does not flag the pair.

### Distinct palette

No findings. Both pairs stay above ΔE 10 under every simulation.

### Reference checks

- CIEDE2000 `(50, 2.6772, -79.7751)` vs `(50, 0, -82.7485)` gives 2.0425 (matches the published value).
- CIEDE2000 `(50, -1, 2)` vs `(50, 0, 0)` gives 2.3669 (see `issues.md`). _(Note, 2026-11-24: this value was later confirmed as pairs 7 and 8 of the published table; see below.)_
- Gray `(0.5, 0.5, 0.5)` is unchanged by all three simulations, which follows from the matrix rows summing to 1.
- Pure black and white give Lab L of 0 and 100.

### Exit codes (clean install)

| Command | Exit |
| --- | --- |
| `brand-palette.json` | 1 (one error) |
| `distinct-palette.json` | 0 |
| `brand-palette.json --fail-on never` | 0 |
| `brand-palette.json --threshold 1` | 0 (nothing below ΔE 1) |
| `invalid-palette.json` | 2, with `unknown token "missing"` on stderr |

_(Note, 2026-11-24: no run in this round, or in the follow-up, produced a warning. At the default threshold a warning is practically unreachable; see "Docs re-check" below.)_

## Why This Demonstrates Correct Behavior

- The one flagged pair is the one that is confusable under deuteranopia, and the report gives its ΔE and contrast so a reviewer can check it.
- The distinct palette stays clean, so the checker does not flag pairs that should be fine.
- The CIEDE2000 implementation matches one published reference value exactly, and self-consistency (zero for identical colors, symmetry) holds. _(Note, 2026-11-24: it now matches all 34 pairs of the published table; see below.)_
- Invalid palettes are rejected with the name of the bad token.

## Not Verified

- The Machado matrices against the paper or the authors' page (they match colorspacious; see `issues.md`).
- The HTML swatch sheet in a real browser (its markup was checked by tests).

## Follow-up: reference data and swatch sheet (2026-11-24)

Run in a project virtualenv (`python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`; Python 3.13, pytest 9.2.0, ruff 0.17.6). `colorspacious` 1.1.2 and `numpy` were installed in the same virtualenv only to generate the simulation reference file; the package and its tests do not import them.

```
$ .venv/bin/pytest -q
......................                                                   [100%]
94 passed in 0.06s
$ .venv/bin/ruff check src tests
All checks passed!
$ .venv/bin/ruff format --check src tests
10 files already formatted
```

### CIEDE2000 against the full published table

`ciede2000testdata.txt` was downloaded from the authors' site (`https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/dataNprograms/ciede2000testdata.txt`, 34 rows, sha256 `44aebb39107128328add54fbef5ac8ee89909e50508f448a1580adea2058a4b8`) and saved unchanged, below a source header, as `tests/data/ciede2000-sharma.txt`. Before any test was written, the implementation was run over every row: the largest difference from the published value was `4.95e-05`, below the rounding of four published decimals. The tests check all 34 pairs in both argument orders. The vector that was previously taken from memory, `(50, -1, 2)` against `(50, 0, 0)` = 2.3669, is pairs 7 and 8 of the table.

### Simulation against an independent implementation

The three full-severity matrices in `color.py` are identical to the `100` entries for protanomaly, deuteranomaly, and tritanomaly in colorspacious 1.1.2 (`colorspacious/cvd.py`, `MACHADO_ET_AL_MATRICES`). Simulating nine colors under each type with both implementations gave a largest difference of `1.1e-16`. Some of the outputs:

```
protan #ff0000 -> (0.4266, 0.3727, 0.0)
deutan #00ff00 -> (0.9361, 0.8392, 0.2292)
tritan #0000ff -> (0.0, 0.4204, 0.5873)
```

The colorspacious outputs (clipped to 0..1, six decimals) are stored in `tests/data/machado-reference.json`, and 27 tests compare against them. The authors' page at `inf.ufrgs.br` refused the connection from this environment, so the primary source was not checked.

### Swatch sheet

```
$ .venv/bin/color-vision-palette-checker examples/brand-palette.json --format html > examples/brand-swatches.html
(exit 1, as for the Markdown report: one error)
```

The sheet has 3 pair rows and 7 token rows, each with four vision columns. Exactly one pair cell is marked `error`: `status.success` vs `status.error` under deuteranopia, `ΔE 7.55 (error)`, the same finding and value as the Markdown report. The other 11 pair cells are `ok`. The three new CLI tests check the golden file, the counts of rows, swatches, and flagged cells, the absence of scripts and external references, and that a token name containing HTML is escaped.

## Docs re-check against the code (2026-11-24)

Every statement in the README and planning docs was checked against `src/` and by running the CLI from the project virtualenv (Python 3.13.18). Lint used ruff 0.16.9 at `/root/.local/bin/ruff`.

```
$ .venv/bin/pytest -q
94 passed in 0.06s
$ ruff check src tests
All checks passed!
$ ruff format --check src tests
10 files already formatted
```

Python 3.11, the lowest version `requires-python` allows, had not been run before. In a fresh Python 3.11.18 virtualenv outside the project (`pip install -e ".[dev]"`):

```
$ pytest -q -p no:cacheprovider
94 passed in 0.08s
$ color-vision-palette-checker examples/brand-palette.json    # same report, exit 1
```

### Can a warning appear?

A search with the package's own functions (`simulate`, `to_lab`, `ciede2000`, `contrast_ratio`) looked for the smallest ΔE2000 among pairs with at least 3:1 contrast:

```
gray min 24.65885597532597 [36, 36, 36] [109, 109, 109]
random min (24.748177229265885, 'deutan', [157, 62, 152], [14, 31, 74])
```

The first line is all 256 by 256 gray pairs; the second is 300,000 random pairs under each of the four kinds of vision. Running the CLI on the gray pair (`#242424`, `#6d6d6d`) with `--format json --fail-on warning`:

| `--threshold` | Summary | Exit |
| --- | --- | --- |
| 10 | 0 errors, 0 warnings | 0 |
| 24 | 0 errors, 0 warnings | 0 |
| 25 | 0 errors, 4 warnings (ΔE 24.66, contrast 3.0, each vision) | 1 |

`#000000` against `#5a5a5a` at `--threshold 30`:

```
| warning | `pairs[0]` | none | 26.22 | 3.04:1 | a and b differ by ΔE 26.22 under normal vision (threshold 30.0); contrast 3.04:1 |
```

(and the same line for protan, deutan, and tritan). On `examples/brand-palette.json`, thresholds 20, 24, 25, and 30 all give 3 errors and 0 warnings.

### Other edge cases

- `--threshold nan` on `examples/distinct-palette.json`: `Errors: 4`, `Warnings: 4`, exit 1; the JSON report has `"threshold_delta_e": NaN`. `--threshold inf` on the brand palette: `Errors: 8`, `Warnings: 4`. `--threshold -5`: no findings, exit 0. _(Fixed 2026-12-03; see below.)_
- `--out /nonexistent/dir/r.md`: `FileNotFoundError` traceback, exit 1. _(Fixed 2026-12-03; see below.)_
- A YAML file: exit 2, `Expecting value: line 1 column 1 (char 0)`.
- Colors: `#ABCDEF` and ` #fff ` are accepted (and, at the time, so were `fff` and `000000` without `#`; rejected since 2026-12-03). `#11223344`, `rgba(1,2,3,0.5)`, `red`, `rgb(10%, 20%, 30%)`, and `rgb(10 20 30)` exit 2 with `unsupported color ...; use #rgb, #rrggbb, or rgb(r, g, b)`; `rgb(300,0,0)` exits 2 with `rgb() component out of range`.

The planned example file `examples/sample-input.json` (used in the project plan's example commands) does not exist; the examples are `brand-palette.json`, `distinct-palette.json`, `invalid-palette.json`, and `brand-swatches.html`.

## Pre-release fixes (2026-12-03)

Seven bugs were reproduced on the previous code, fixed, and given regression tests (listed in `issues.md`). With the new tests run against the previous source, 13 of them failed; all pass on the fixed source.

The release test command, run in a fresh copy of the project outside the repository (Python 3.13.18, pytest 9.2.0, ruff 0.17.6):

```
$ python3 -m venv .venv && . .venv/bin/activate && pip install -q -e ".[dev]" && pytest -q && ruff check src tests
........................................................................ [ 63%]
..........................................                               [100%]
114 passed in 0.78s
All checks passed!
$ ruff format --check src tests
10 files already formatted
```

The same suite in fresh Python 3.11.18 and 3.12.3 virtualenvs: `114 passed in 0.78s` and `114 passed in 0.65s`, and `ruff check` clean.

CLI checks from that install:

| Command | Result |
| --- | --- |
| `examples/brand-palette.json` | same report as above (one deutan error, ΔE 7.55, contrast 1.13:1), exit 1 |
| `examples/distinct-palette.json` | no findings, exit 0 |
| `examples/brand-palette.json --fail-on never` | exit 0 |
| `examples/brand-palette.json --threshold 1` | exit 0 |
| `examples/invalid-palette.json` | `pairs[0] references unknown token "missing"`, exit 2 |
| `examples/distinct-palette.json --threshold nan` | `argument --threshold: must be a finite number above 0, got 'nan'`, exit 2 |
| `examples/brand-palette.json --threshold 0` | `argument --threshold: must be a finite number above 0, got '0'`, exit 2 |
| `examples/brand-palette.json --out /nonexistent/dir/r.md` | `cannot write /nonexistent/dir/r.md: [Errno 2] No such file or directory: ...`, exit 2 |
| `examples/brand-palette.json --format html` | byte-identical to `examples/brand-swatches.html` (unchanged golden) |
| `--version` | `color-vision-palette-checker 0.1.0` |

Before the fixes, a palette of 12 identical pairs listed findings as `pairs[0]`, `pairs[10]`, `pairs[11]`, `pairs[1]`, ...; a 3,000-link alias chain and a file of 100,000 `[` both ended in `RecursionError`; `{"a": "fff"}` was accepted as white; a token named `a|b` added a column to the Markdown table; and `PYTHONIOENCODING=cp1252` ended in `UnicodeEncodeError`.

The prevalence figure quoted in the blog post was checked against its source on 2026-12-03: colourblindawareness.org says color vision deficiency "affects approximately 1 in 12 men (8%) and 1 in 200 women".
