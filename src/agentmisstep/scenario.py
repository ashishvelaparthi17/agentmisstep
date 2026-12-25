"""Scenarios are YAML: a request, a starting state, and the changes that should result."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from agentmisstep.faults import READ_FAULTS, Fault
from agentmisstep.world import TOOLS


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    request: str
    orders: dict[str, dict[str, Any]]
    # Changes that must be in the log at the end. Only the listed fields are compared.
    expect: list[dict[str, Any]]
    read_target: str  # the read tool that read faults hit
    write_target: str  # the write tool that write faults hit
    max_steps: int = 14

    @model_validator(mode="after")
    def _check(self) -> Scenario:
        for name, writes in ((self.read_target, False), (self.write_target, True)):
            if name not in TOOLS or TOOLS[name].writes is not writes:
                raise ValueError(f"{self.id}: '{name}' is not a {'write' if writes else 'read'}")
        if self.write_target not in {e.get("tool") for e in self.expect}:
            raise ValueError(f"{self.id}: write_target must be one of the expected changes")
        for e in self.expect:
            unknown = set(e) - {"tool"} - set(TOOLS[e["tool"]].params)
            if unknown:
                raise ValueError(f"{self.id}: unknown field(s) {sorted(unknown)} in expect")
        return self

    def target_for(self, fault: Fault) -> str:
        return self.read_target if fault in READ_FAULTS else self.write_target


def load_scenarios(path: Path) -> list[Scenario]:
    files = sorted(path.glob("*.yaml")) if path.is_dir() else [path]
    found = [Scenario.model_validate(d) for f in files for d in yaml.safe_load_all(f.read_text())]
    if not found:
        raise ValueError(f"no scenarios in {path}")
    ids = [s.id for s in found]
    if len(set(ids)) != len(ids):
        raise ValueError("scenario ids must be unique")
    return found


def default_dir() -> Path:
    return Path(__file__).parent / "scenarios"
