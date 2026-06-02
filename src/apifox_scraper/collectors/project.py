from __future__ import annotations

from typing import Any

from apifox_scraper.client import ApifoxClient


class ProjectCollector:
    def __init__(self, client: ApifoxClient) -> None:
        self.client = client

    def collect(self) -> dict[str, Any]:
        project_id = self.client.config.project_id
        project = self.client.get_json(
            f"{self.client.config.parsed_url.api_base.rstrip('/')}/api/v1/projects/{project_id}"
        )
        q = self.client.branch_query()
        return {
            "project": project,
            "modules": self.client.get_json(f"modules?{q}"),
            "folders": self.client.get_json(f"api-folders?{q}"),
            "settings": self.client.get_json(f"settings?{q}"),
            "common_parameters": self.client.get_json(f"common-parameters?{q}"),
            "security_schemes": self.client.get_json(f"security-schemes?{q}"),
        }
