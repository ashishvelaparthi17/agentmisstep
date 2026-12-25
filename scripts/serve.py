"""Serve a free open model on Apple Silicon: python scripts/serve.py --model ... --port 8081

Same as `mlx_lm.server`, with one fix. When a model writes a tool call without "arguments",
mlx_lm 0.32 raises KeyError and drops the connection. A client then retries, which quietly gives
the model another try at a mistake it already made. Here the bad call is passed on instead.
"""

from typing import Any

from mlx_lm import server

_original = server.ToolCallFormatter._format


def _format(self: Any, call: dict[str, Any]) -> Any:
    call.setdefault("name", "")
    call.setdefault("arguments", {})
    return _original(self, call)


server.ToolCallFormatter._format = _format

if __name__ == "__main__":
    server.main()
