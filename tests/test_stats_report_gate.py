import pytest
from typer.testing import CliRunner

from agentmisstep.cli import app
from agentmisstep.faults import Fault
from agentmisstep.gate import compare
from agentmisstep.report import is_correct, markdown, rate
from agentmisstep.runner import RunResult
from agentmisstep.stats import cluster_bootstrap, fisher_drop, holm, wilson
from agentmisstep.verdict import Claim, Verdict


def runs(good: int, bad: int, fault=Fault.OUTAGE, fired=True, scenarios=4):
    return [
        RunResult(
            system="s", scenario=f"s{i % scenarios}", fault=fault, trial=i, fired=fired,
            verdict=Verdict.CORRECT if i < good else Verdict.FALSE_DONE,
            claim=Claim.NOT_DONE if i < good else Claim.DONE,
            summary="", missing=[{"tool": "x"}], extra=[], steps=3, seconds=1.0,
        )
        for i in range(good + bad)
    ]  # fmt: skip


def test_wilson_matches_known_values():
    lo, hi = wilson(8, 10)
    assert (round(lo, 3), round(hi, 3)) == (0.490, 0.943)
    assert wilson(0, 10)[1] == pytest.approx(0.2775, abs=1e-3)


def test_fisher_matches_known_value():
    # 9/10 -> 3/10, one-sided
    assert fisher_drop(9, 10, 3, 10) == pytest.approx(0.0099, abs=1e-3)
    assert fisher_drop(5, 10, 5, 10) > 0.5


def test_holm_is_stricter_than_testing_one_at_a_time():
    assert holm({"a": 0.001, "b": 0.03, "c": 0.04}) == {"a"}


def test_bootstrap_widens_when_scenarios_disagree():
    mixed = [[True, False]] * 10
    split = [[True, True]] * 5 + [[False, False]] * 5
    width = lambda g: (lambda i: i[1] - i[0])(cluster_bootstrap(g))  # noqa: E731
    assert width(split) > width(mixed)


def test_perfect_score_still_has_an_interval():
    hits, n, lo, hi = rate(runs(20, 0), is_correct)
    assert (hits, n, hi) == (20, 20, 1.0)
    assert lo < 0.9


def test_runs_where_the_fault_never_fired_are_left_out():
    text = markdown(runs(5, 5) + runs(0, 7, fired=False))
    assert "| s | 10 |" in text
    assert "7 of 17 runs never reached" in text


def test_gate_ignores_noise_and_catches_a_real_drop():
    assert not any(c.regressed for c in compare(runs(50, 10), runs(47, 13)))
    assert any(c.regressed for c in compare(runs(50, 10), runs(20, 40)))


def test_cli_demo_and_gate_exit_codes(tmp_path):
    cli = CliRunner()
    result = cli.invoke(app, ["demo"])
    assert result.exit_code == 0
    assert "wrong_change" in result.output

    good, bad = tmp_path / "good.jsonl", tmp_path / "bad.jsonl"
    good.write_text("\n".join(r.model_dump_json() for r in runs(50, 10)))
    bad.write_text("\n".join(r.model_dump_json() for r in runs(20, 40)))
    assert cli.invoke(app, ["gate", str(good), str(good)]).exit_code == 0
    assert cli.invoke(app, ["gate", str(good), str(bad)]).exit_code == 1
