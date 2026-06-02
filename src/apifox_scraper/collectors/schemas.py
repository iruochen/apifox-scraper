from __future__ import annotations

from typing import Any

from apifox_scraper.client import ApifoxClient


class SchemaCollector:
    def __init__(self, client: ApifoxClient) -> None:
        self.client = client

    def collect(self) -> dict[str, Any]:
        q = self.client.branch_query()
        return self.client.get_json(f"data-schemas?{q}")
