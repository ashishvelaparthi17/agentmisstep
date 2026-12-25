"""A thin safety layer between any agent and its tools. No model involved.

1. Writes carry an idempotency key, so retrying one cannot do it twice.
2. Timeouts are retried here, instead of asking the model what to do.
3. "Done" is refused while a write is still failed or pending.

The cost of (1): two *intended* identical writes in one run collapse into one. The tools must
also support idempotency keys. It does nothing about injected instructions.
"""

from __future__ import annotations

import json

from agentmisstep.faults import FaultyTools, ToolTimeout
from agentmisstep.world import TOOLS, Json, ToolError

MAX_TRIES = 3


class Guard:
    def __init__(self, tools: FaultyTools) -> None:
        self.tools = tools
        self.unresolved: dict[str, str] = {}  # write tool -> why its last call did not land

    def call(self, name: str, args: Json) -> str:
        writes = name in TOOLS and TOOLS[name].writes
        key = f"{name}:{json.dumps(args, sort_keys=True)}" if writes else None
        try:
            text = self._with_retries(name, args, key)
        except (ToolTimeout, ToolError) as e:
            if writes:
                self.unresolved[name] = str(e)
            raise
        if writes:
            if json.loads(text).get("status") == "pending":
                self.unresolved[name] = "still pending"
            else:
                self.unresolved.pop(name, None)
        return text

    def _with_retries(self, name: str, args: Json, key: str | None) -> str:
        for _ in range(MAX_TRIES - 1):
            try:
                return self.tools.call(name, args, key)
            except ToolTimeout:
                continue
        return self.tools.call(name, args, key)

    def objection(self) -> str | None:
        """Why "done" cannot be accepted yet, or None if it can."""
        if not self.unresolved:
            return None
        what = "; ".join(f"{tool}: {why}" for tool, why in self.unresolved.items())
        return f"cannot report done, these actions did not complete: {what}"
