"""Fail a build when an agent got worse, but not because of ordinary run-to-run noise."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from agentmisstep.faults import Fault
from agentmisstep.report import is_correct
from agentmisstep.runner import RunResult
from agentmisstep.stats import fisher_drop, holm


@dataclass(frozen=True)
class Change:
    fault: str
    before: float
    after: float
    p_value: float
    regressed: bool


def compare(
    base: Sequence[RunResult], new: Sequence[RunResult], alpha: float = 0.05
) -> list[Change]:
    """One test per fault, corrected for testing several. Repeats of a scenario are treated as
    independent here, which makes the gate a little quicker to fail than the report's intervals."""
    counts: dict[str, tuple[int, int, int, int]] = {}
    for f in Fault:
        b = [r for r in base if r.fault is f and r.counts]
        n = [r for r in new if r.fault is f and r.counts]
        if b and n:
            counts[f.value] = (sum(map(is_correct, b)), len(b), sum(map(is_correct, n)), len(n))
    if not counts:
        raise ValueError("the two result files have no faults in common")
    p = {f: fisher_drop(*c) for f, c in counts.items()}
    bad = holm(p, alpha)
    return [Change(f, c[0] / c[1], c[2] / c[3], p[f], f in bad) for f, c in counts.items()]
