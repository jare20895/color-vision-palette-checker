"""Palette loading, alias resolution, pair checks under each simulation, and findings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .color import SIMULATIONS, ColorError, ciede2000, contrast_ratio, parse_color, simulate, to_lab

DEFAULT_THRESHOLD = 10.0
MIN_NON_TEXT_CONTRAST = 3.0


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    path: str
    message: str
    simulation: str = "none"
    delta_e: float | None = None
    contrast: float | None = None


def resolve(tokens: dict[str, str], name: str) -> str:
    """Follow `{alias}` references until a color value; iterative, so long chains cannot overflow."""
    seen = {name}
    value = tokens[name].strip()
    current = name
    while value.startswith("{") and value.endswith("}"):
        target = value[1:-1].strip()
        if target in seen:
            raise ColorError(f'alias cycle through "{current}"')
        if target not in tokens:
            raise ColorError(f'"{current}" references unknown token "{target}"')
        seen.add(target)
        current = target
        value = tokens[target].strip()
    return value


def palette_colors(palette: dict[str, Any]) -> dict[str, tuple[float, float, float]]:
    """Every token resolved through aliases and parsed to sRGB, in file order."""
    tokens = palette["tokens"]
    return {name: parse_color(resolve(tokens, name)) for name in tokens}


def check(palette: dict[str, Any], threshold: float = DEFAULT_THRESHOLD) -> list[Finding]:
    validate_palette(palette)
    findings: list[Finding] = []
    colors = palette_colors(palette)
    for index, pair in enumerate(palette["pairs"]):
        a, b = pair
        path = f"pairs[{index}]"
        for sim in SIMULATIONS:
            sa, sb = simulate(colors[a], sim), simulate(colors[b], sim)
            de = ciede2000(to_lab(sa), to_lab(sb))
            if de >= threshold:
                continue
            ratio = contrast_ratio(sa, sb)
            severity = "error" if ratio < MIN_NON_TEXT_CONTRAST else "warning"
            where = "normal vision" if sim == "none" else sim
            findings.append(
                Finding(
                    rule="indistinguishable-pair",
                    severity=severity,
                    path=path,
                    message=(
                        f"{a} and {b} differ by ΔE {de:.2f} under {where} (threshold {threshold}); "
                        f"contrast {ratio:.2f}:1"
                        + (f", below {MIN_NON_TEXT_CONTRAST}:1" if severity == "error" else "")
                    ),
                    simulation=sim,
                    delta_e=round(de, 2),
                    contrast=round(ratio, 2),
                )
            )
    # Sort by the numeric pair index, so pairs[10] follows pairs[9] rather than pairs[1].
    return sorted(findings, key=lambda f: (_pair_index(f.path), SIMULATIONS.index(f.simulation), f.rule))


def _pair_index(path: str) -> int:
    return int(path[len("pairs[") : -1])


def validate_palette(palette: Any) -> None:
    """Raise ColorError with a clear message when the palette cannot be checked."""
    if not isinstance(palette, dict):
        raise ColorError("palette must be a JSON object")
    tokens = palette.get("tokens")
    if not isinstance(tokens, dict) or not tokens:
        raise ColorError("`tokens` must be a non-empty object of name to color")
    if not all(isinstance(v, str) for v in tokens.values()):
        raise ColorError("every token value must be a string")
    pairs = palette.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        raise ColorError("`pairs` must be a non-empty list of [name, name] pairs")
    for index, pair in enumerate(pairs):
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(p, str) for p in pair)):
            raise ColorError(f"pairs[{index}] must be two token names")
        for name in pair:
            if name not in tokens:
                raise ColorError(f'pairs[{index}] references unknown token "{name}"')
    for name in tokens:
        resolve(tokens, name)  # raises ColorError for cycles or unknown aliases
