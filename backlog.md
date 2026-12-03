# Backlog

- [x] Self-contained HTML swatch sheet showing original and simulated palettes side by side (`--format html`).
- [ ] YAML palette input, if PyYAML is accepted as a dependency.
- [ ] Background-aware contrast: check each token against a declared background token.
- [x] Verify the CIEDE2000 test vectors against their primary source (full Sharma et al. table).
- [ ] Verify the Machado matrices against the authors' page or paper (they match colorspacious; the primary page was unreachable here).
- [ ] Partial-severity simulation for users who need less extreme models.
- [ ] Make the warning tier reachable at the default or drop it: review the default ΔE2000 threshold or the 3:1 contrast test (see issues.md). A test that produces a warning at `--threshold 30` exists.
- [x] Reject a `--threshold` that is not a finite positive number, and report an unwritable `--out` path with exit 2.
- [ ] Demo from the project plan: run on a chart palette and show which series merge under deuteranopia, and the swatch sheet before and after swapping one color (only the brand palette is in `examples/`).
