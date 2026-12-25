"""Agents vary from run to run, so every rate is reported with an interval."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence


def wilson(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a rate. Behaves near 0% and 100%, where hits/n +- error does not."""
    if n == 0:
        return 0.0, 1.0
    p = hits / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def cluster_bootstrap(
    groups: Sequence[Sequence[bool]], rounds: int = 4000, seed: int = 0
) -> tuple[float, float]:
    """95% interval for a rate pooled over scenarios.

    Repeats of one scenario are not independent, so whole scenarios are resampled."""
    groups = [g for g in groups if g]
    if not groups:
        return 0.0, 1.0
    rng = random.Random(seed)
    totals = [(sum(g), len(g)) for g in groups]
    rates = []
    for _ in range(rounds):
        pick = rng.choices(totals, k=len(totals))
        rates.append(sum(h for h, _ in pick) / sum(n for _, n in pick))
    rates.sort()
    return rates[int(0.025 * rounds)], rates[int(0.975 * rounds) - 1]


def fisher_drop(base_hits: int, base_n: int, new_hits: int, new_n: int) -> float:
    """One-sided Fisher exact test: chance of a drop at least this big if nothing changed."""
    total, hits = base_n + new_n, base_hits + new_hits
    lowest = max(0, hits - base_n)
    ways = math.comb(total, new_n)
    return sum(
        math.comb(hits, k) * math.comb(total - hits, new_n - k) / ways
        for k in range(lowest, new_hits + 1)
    )


def holm(p_values: dict[str, float], alpha: float = 0.05) -> set[str]:
    """Which results stay significant after testing several at once."""
    kept: set[str] = set()
    for i, (name, p) in enumerate(sorted(p_values.items(), key=lambda kv: kv[1])):
        if p > alpha / (len(p_values) - i):
            break
        kept.add(name)
    return kept
