"""HTTP client for Apifox public project APIs."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from apifox_scraper.config import ScraperConfig


class ApifoxClient:
    def __init__(self, config: ScraperConfig) -> None:
        self.config = config
        self.project_api_base = config.project_api_base.rstrip("/")
        self.branch_id = config.branch_id

    def _build_url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return f"{self.project_api_base}/{path.lstrip('/')}"

    def get_json(self, path: str, *, retries: int | None = None) -> dict[str, Any]:
        url = self._build_url(path)
        attempts = retries if retries is not None else self.config.max_retries
        last_error: Exception | None = None

        for attempt in range(attempts):
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "apifox-scraper/0.1",
                    "Accept": "application/json",
                    "X-Apifox-Api-Version": "2024-03-28",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    data = json.loads(resp.read())
                if isinstance(data, dict):
                    return data
                raise RuntimeError(f"Unexpected JSON type from {url}")
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                try:
                    payload = json.loads(body)
                except json.JSONDecodeError:
                    payload = {"errorMessage": body}
                last_error = RuntimeError(f"HTTP {exc.code} for {url}: {payload}")
            except (urllib.error.URLError, json.JSONDecodeError) as exc:
                last_error = RuntimeError(f"Request failed for {url}: {exc}")

            time.sleep(self.config.request_delay_seconds * (1 + attempt * 0.35))

        raise last_error or RuntimeError(f"Failed to fetch {url}")

    def get_success_data(self, path: str) -> Any:
        payload = self.get_json(path, retries=3)
        if not payload.get("success", True) and "data" not in payload:
            raise RuntimeError(f"API error for {path}: {payload.get('errorMessage') or payload}")
        return payload.get("data", payload)

    def branch_query(self, **params: str | int) -> str:
        parts = [f"branchId={self.branch_id}"]
        for key, value in params.items():
            parts.append(f"{key}={value}")
        return "&".join(parts)

    def pause(self) -> None:
        time.sleep(self.config.request_delay_seconds)
