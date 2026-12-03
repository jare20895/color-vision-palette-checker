# Issues

- [ ] Palettes must be JSON. The plan listed YAML input, which needs PyYAML; v0.1.0 drops that dependency and reads JSON only.
- [x] There was no HTML swatch sheet. Added as `--format html`.
- [ ] Contrast is computed between the two colors of a pair. A pair that is far apart in contrast but close in hue under simulation is judged by its contrast, which may not match the background a user sees.
- [x] The second CIEDE2000 reference vector (`(50, -1, 2)` against `(50, 0, 0)` giving 2.3669) was taken from memory. Checked on 2026-11-24 against the table downloaded from the authors' site: it is pairs 7 and 8, and all 34 published pairs now run as tests.
- [ ] The simulation matrices were transcribed from Machado et al. (2009) as commonly reproduced. On 2026-11-24 they were found identical to the severity-1.0 entries in colorspacious 1.1.2 (`MACHADO_ET_AL_MATRICES`), and simulated outputs match colorspacious to 1e-6. The authors' own page (inf.ufrgs.br) refused the connection from this environment, so the check against the primary source is still open.

## Found while checking the docs against the code (2026-11-24)

- [ ] **The warning tier is practically unreachable at the default threshold.** A warning needs ΔE2000 below the threshold with contrast of at least 3:1, but the smallest ΔE2000 found for any pair with 3:1 contrast is about 24.7, far above the default of 10. So at the default threshold every finding is an error, `--fail-on warning` behaves like `--fail-on error`. Reproduce (palette `{"tokens": {"a": "#242424", "b": "#6d6d6d"}, "pairs": [["a", "b"]]}`, contrast 3.0:1):

  ```text
  $ color-vision-palette-checker gray-pair.json --threshold 24 --format json --fail-on warning   # summary {'error': 0, 'warning': 0}, exit 0
  $ color-vision-palette-checker gray-pair.json --threshold 25 --format json --fail-on warning   # summary {'error': 0, 'warning': 4}, exit 1
  ```

  (Each of the four warnings is ΔE 24.66, contrast 3.0. Summaries read from the JSON report.) The tier is now documented as opt-in (it needs a threshold of about 25 or more) and a test produces warnings at `--threshold 30`. Still open: whether to change the default threshold or the second test so the tier means something at the default.

## Fixed before the first public release (2026-12-03)

Each fix has a regression test that fails on the previous code.

- [x] `--threshold` accepted `nan`, `inf`, 0, and negatives. `nan` flagged every pair and wrote `NaN` into the JSON report; 0 or below flagged nothing. It must now be a finite number above 0, or the tool exits 2 with a usage message.
- [x] An unwritable `--out` path crashed with a traceback and exit 1, the code for findings. It now prints `cannot write <path>: <reason>` and exits 2.
- [x] Findings were sorted by the text of their path, so with more than ten pairs `pairs[10]` came before `pairs[2]`. They now follow the order of `pairs` in the file.
- [x] An alias chain longer than about 1,000 links, or JSON nested very deeply, crashed with `RecursionError`. Aliases are now followed iteratively, and over-deep JSON exits 2 with `JSON is nested too deeply`.
- [x] Hex colors without the leading `#` (`fff`, `000000`) and `rgb()` with non-ASCII digits were accepted, although the README lists only `#rgb`, `#rrggbb`, and `rgb(r, g, b)`. They are now rejected with exit 2.
- [x] A `|` in a token name broke the Markdown findings table. It is now escaped.
- [x] On a console whose encoding cannot represent `Δ` (for example Windows cp1252), printing the report crashed with `UnicodeEncodeError`. Reports are now written to stdout as UTF-8.
