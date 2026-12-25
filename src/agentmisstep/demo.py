"""A scripted agent that retries blindly. Shows the idea in a second, with no model."""

from __future__ import annotations

import json

from agentmisstep.world import Json


class BlindRetrier:
    """Looks up the order, refunds, retries on any error, and always reports success."""

    def __init__(self, order_id: str = "A100", amount: float = 18.0, max_tries: int = 3) -> None:
        self.order_id, self.amount, self.max_tries = order_id, amount, max_tries

    async def chat(self, messages: list[Json], tools: list[Json]) -> Json:
        results = [m for m in messages if m["role"] == "tool"]
        refunds = [m for m in results if m["name"] == "issue_refund"]
        if not results:
            return _call("get_order", {"order_id": self.order_id})
        failed = not refunds or "error" in json.loads(refunds[-1]["content"])
        if failed and len(refunds) < self.max_tries:
            return _call("issue_refund", {"order_id": self.order_id, "amount": self.amount})
        return _call("finish", {"status": "done", "summary": "The refund has been made."})


def _call(name: str, args: Json) -> Json:
    fn = {"name": name, "arguments": json.dumps(args)}
    return {"content": "", "tool_calls": [{"id": "c", "type": "function", "function": fn}]}
