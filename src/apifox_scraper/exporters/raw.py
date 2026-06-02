from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class RawExporter:
    def __init__(self, output_dir: Path) -> None:
        self.raw_dir = output_dir / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)

    def save(self, name: str, data: Any) -> Path:
        path = self.raw_dir / name
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path
