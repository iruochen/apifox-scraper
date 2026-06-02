from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_mcp_oas(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    with p.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or "openapi" not in data:
        raise ValueError(f"Not a valid OpenAPI JSON file: {p}")
    return data


def has_external_refs(doc: dict[str, Any]) -> bool:
    stack: list[Any] = [doc]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            ref = cur.get("$ref")
            if isinstance(ref, str) and ref.startswith("/"):
                return True
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return False

