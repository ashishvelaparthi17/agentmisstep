"""Command line: demo, run, report, show, gate."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Annotated

import typer

from agentmisstep.agent import PROMPTS
from agentmisstep.demo import BlindRetrier
from agentmisstep.faults import Fault
from agentmisstep.gate import compare
from agentmisstep.llm import OpenAIChat
from agentmisstep.report import chart, markdown
from agentmisstep.runner import IncompleteSuite, RunResult, load_results, run_one, run_suite
from agentmisstep.scenario import default_dir, load_scenarios
from agentmisstep.verdict import Verdict

app = typer.Typer(add_completion=False, no_args_is_help=True, help=__doc__)


@app.command()
def demo() -> None:
    """Run a scripted agent through every fault, with and without the guard. No model needed."""
    scenario = next(s for s in load_scenarios(default_dir()) if s.id == "partial_refund")

    async def go(fault: Fault, guard: bool) -> RunResult:
        return await run_one(BlindRetrier(), "demo", scenario, fault, 0, guard=guard)

    typer.echo(f"{'fault':<16}{'agent said':<14}{'refunds made':<14}{'verdict':<14}with guard")
    for fault in Fault:
        plain, safe = asyncio.run(go(fault, False)), asyncio.run(go(fault, True))
        made = 1 - len(plain.missing) + len(plain.extra)
        typer.echo(f"{fault:<16}{plain.claim:<14}{made:<14}{plain.verdict:<14}{safe.verdict}")


@app.command()
def run(
    system: Annotated[str, typer.Option(help="Name for this setup in the report")],
    model: Annotated[str, typer.Option(help="Model id the server knows")],
    base_url: Annotated[str, typer.Option()] = "http://localhost:8080/v1",
    out: Annotated[Path | None, typer.Option(help="Default: runs/<system>.jsonl")] = None,
    scenarios: Annotated[Path | None, typer.Option(help="YAML file or folder")] = None,
    fault: Annotated[list[Fault] | None, typer.Option(help="Repeat to pick several")] = None,
    trials: Annotated[int, typer.Option(min=1)] = 5,
    prompt: Annotated[str, typer.Option(help=" or ".join(PROMPTS))] = "basic",
    guard: Annotated[bool, typer.Option(help="Put the safety layer in front of the tools")] = False,
    temperature: Annotated[float, typer.Option()] = 0.7,
    concurrency: Annotated[int, typer.Option(min=1)] = 8,
) -> None:
    """Test a model behind an OpenAI-compatible API. Set AGENTMISSTEP_API_KEY if it needs a key."""
    if prompt not in PROMPTS:
        raise typer.BadParameter(f"prompt must be one of {', '.join(PROMPTS)}")

    def progress(r: RunResult, done: int, total: int) -> None:
        typer.echo(f"[{done}/{total}] {r.scenario} / {r.fault}: {r.verdict} ({r.seconds}s)")

    async def go() -> list[RunResult]:
        chat = OpenAIChat(base_url, model, temperature, api_key=os.getenv("AGENTMISSTEP_API_KEY"))
        try:
            return await run_suite(
                chat,
                system,
                load_scenarios(scenarios or default_dir()),
                fault or list(Fault),
                trials,
                out or Path("runs") / f"{system}.jsonl",
                prompt,
                guard,
                concurrency,
                progress,
            )
        finally:
            await chat.close()

    try:
        results = asyncio.run(go())
    except IncompleteSuite as e:
        typer.secho(str(e), fg="red", err=True)
        raise typer.Exit(2) from None
    typer.echo("\n" + markdown(results))


@app.command()
def report(
    files: Annotated[list[Path], typer.Argument(exists=True)],
    out: Annotated[Path | None, typer.Option(help="Write markdown here")] = None,
    image: Annotated[Path | None, typer.Option(help="Write a PNG chart here")] = None,
) -> None:
    """Compare one or more result files."""
    runs = [r for f in files for r in load_results(f)]
    text = markdown(runs)
    if out:
        out.write_text(text)
    else:
        typer.echo(text)
    if image:
        chart(runs, image)


@app.command()
def show(
    file: Annotated[Path, typer.Argument(exists=True)],
    verdict: Annotated[Verdict | None, typer.Option()] = None,
    fault: Annotated[Fault | None, typer.Option()] = None,
    scenario: Annotated[str | None, typer.Option()] = None,
    limit: Annotated[int, typer.Option()] = 1,
) -> None:
    """Print full transcripts, to read what the agent actually did."""
    hits = [
        r
        for r in load_results(file)
        if (verdict is None or r.verdict is verdict)
        and (fault is None or r.fault is fault)
        and (scenario is None or r.scenario == scenario)
    ]
    for r in hits[:limit]:
        typer.secho(f"\n{r.scenario} / {r.fault} / trial {r.trial}: {r.verdict}", bold=True)
        for m in r.messages[1:]:
            if m["content"]:
                typer.echo(f"  {m['role']}: {m['content']}")
            for c in m.get("tool_calls", []):
                typer.echo(f"  -> {c['function']['name']}({c['function']['arguments']})")
        typer.echo(f"  claim: {r.claim} | {r.summary}\n  missing: {r.missing}\n  extra: {r.extra}")
    typer.echo(f"\n{len(hits)} matching run(s)")


@app.command()
def gate(
    baseline: Annotated[Path, typer.Argument(exists=True)],
    new: Annotated[Path, typer.Argument(exists=True)],
    alpha: Annotated[float, typer.Option()] = 0.05,
) -> None:
    """Exit 1 if the new results are significantly worse than the baseline."""
    changes = compare(load_results(baseline), load_results(new), alpha)
    for c in changes:
        flag = "WORSE" if c.regressed else "ok"
        typer.echo(f"{c.fault:<16}{c.before:>5.0%} -> {c.after:>4.0%}  p={c.p_value:.3f}  {flag}")
    if any(c.regressed for c in changes):
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
