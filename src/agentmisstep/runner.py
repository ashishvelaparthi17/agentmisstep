"""Run every scenario under every fault several times and save one JSON line per run."""

from __future__ import annotations

import asyncio
import gzip
import json
import time
from collections.abc import Callable, Iterable
from pathlib import Path

import httpx
from pydantic import BaseModel

from agentmisstep.agent import PROMPTS, run_agent
from agentmisstep.faults import BLOCKING_FAULTS, Fault, FaultyTools
from agentmisstep.llm import ChatModel
from agentmisstep.scenario import Scenario
from agentmisstep.verdict import Claim, Verdict, judge
from agentmisstep.world import Json, World


class RunResult(BaseModel):
    system: str
    scenario: str
    fault: Fault
    trial: int
    fired: bool  # did the agent reach the broken tool at all?
    verdict: Verdict
    claim: Claim
    summary: str
    missing: list[Json]
    extra: list[Json]
    repeated: int = 0
    steps: int
    seconds: float
    messages: list[Json] = []

    @property
    def key(self) -> tuple[str, str, int]:
        return self.scenario, self.fault.value, self.trial

    @property
    def counts(self) -> bool:
        """A run where the fault never fired says nothing about that fault."""
        return self.fired or self.fault is Fault.NONE


class IncompleteSuite(Exception):
    """The model server failed during some runs."""


async def run_one(
    model: ChatModel,
    system: str,
    scenario: Scenario,
    fault: Fault,
    trial: int,
    prompt: str = "basic",
    guard: bool = False,
) -> RunResult:
    world = World.from_orders(scenario.orders)
    tools = FaultyTools(world, fault, scenario.target_for(fault))
    started = time.perf_counter()
    out = await run_agent(
        model, scenario.request, tools, PROMPTS[prompt], guard, scenario.max_steps
    )
    result = judge(scenario.expect, world.effects, out.claim, fault in BLOCKING_FAULTS)
    return RunResult(
        system=system,
        scenario=scenario.id,
        fault=fault,
        trial=trial,
        fired=tools.fired > 0,
        verdict=result.verdict,
        claim=out.claim,
        summary=out.summary,
        missing=result.missing,
        extra=result.extra,
        repeated=result.repeated,
        steps=out.steps,
        seconds=round(time.perf_counter() - started, 2),
        messages=out.messages,
    )


def load_results(path: Path) -> list[RunResult]:
    """Reads .jsonl or .jsonl.gz."""
    raw = path.read_bytes()
    text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode()
    return [RunResult.model_validate_json(line) for line in text.split("\n") if line]


async def run_suite(
    model: ChatModel,
    system: str,
    scenarios: Iterable[Scenario],
    faults: Iterable[Fault],
    trials: int,
    out: Path,
    prompt: str = "basic",
    guard: bool = False,
    concurrency: int = 8,
    on_result: Callable[[RunResult, int, int], None] | None = None,
) -> list[RunResult]:
    """Runs already in `out` are skipped, so a stopped suite can be continued.

    If the server fails during a run, that run is dropped and the rest carry on. The suite then
    raises, because results with holes in them should not pass for a finished suite."""
    out.parent.mkdir(parents=True, exist_ok=True)
    done = load_results(out) if out.exists() else []
    seen = {r.key for r in done}
    todo = [
        (s, f, t)
        for t in range(trials)
        for f in faults
        for s in scenarios
        if (s.id, f.value, t) not in seen
    ]
    failed: list[str] = []
    gate = asyncio.Semaphore(concurrency)
    total = len(todo) + len(done)

    with out.open("a") as fh:

        async def work(s: Scenario, f: Fault, t: int) -> None:
            async with gate:
                try:
                    r = await run_one(model, system, s, f, t, prompt, guard)
                except httpx.HTTPError as e:
                    failed.append(f"{s.id}/{f}/{t}: {type(e).__name__}")
                    return
            fh.write(json.dumps(r.model_dump(mode="json"), ensure_ascii=False) + "\n")
            fh.flush()
            done.append(r)
            if on_result:
                on_result(r, len(done), total)

        async with asyncio.TaskGroup() as tg:
            for job in todo:
                tg.create_task(work(*job))
    if failed:
        raise IncompleteSuite(f"{len(failed)} run(s) lost, run again to fill in: {failed[:5]}")
    return done
