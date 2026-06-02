"""Collect all HTTP APIs from a public Apifox project."""

from __future__ import annotations

import re
from typing import Any

from apifox_scraper.client import ApifoxClient


class ApiCollector:
    def __init__(self, client: ApifoxClient) -> None:
        self.client = client

    def _fetch_page(self, page: int, per_page: int) -> dict[str, Any]:
        q = self.client.branch_query(page=page, perPage=per_page)
        return self.client.get_json(f"http-apis?{q}", retries=1)

    def _ingest_batch(self, store: dict[int, dict[str, Any]], batch: list[dict[str, Any]]) -> int:
        before = len(store)
        for api in batch:
            store[int(api["id"])] = api
        return len(store) - before

    def _paginate(self, store: dict[int, dict[str, Any]]) -> int:
        added_total = 0
        for per_page in self.client.config.per_page_options:
            try:
                meta = self._fetch_page(1, per_page).get("meta") or {}
            except RuntimeError:
                continue
            total_pages = int(meta.get("totalPages") or 0)
            if not total_pages:
                continue

            for page in range(1, total_pages + 1):
                for alt in self.client.config.per_page_options:
                    try:
                        data = self._fetch_page(page, alt)
                        if data.get("success"):
                            added = self._ingest_batch(store, data.get("data") or [])
                            if added:
                                added_total += added
                            break
                    except RuntimeError:
                        continue
                self.client.pause()
        return added_total

    def _fetch_by_ids(self, store: dict[int, dict[str, Any]], ids: list[int]) -> None:
        batch_size = self.client.config.ids_batch_size
        for start in range(0, len(ids), batch_size):
            batch = ids[start : start + batch_size]
            q = self.client.branch_query(ids=",".join(str(i) for i in batch))
            try:
                data = self.client.get_json(f"http-apis?{q}")
                if data.get("success"):
                    self._ingest_batch(store, data.get("data") or [])
                    continue
            except RuntimeError:
                pass

            for api_id in batch:
                q_one = self.client.branch_query(ids=str(api_id))
                try:
                    data = self.client.get_json(f"http-apis?{q_one}", retries=6)
                    if data.get("success"):
                        self._ingest_batch(store, data.get("data") or [])
                except RuntimeError:
                    pass
                self.client.pause()

    def _list_ids_via_small_pages(self) -> set[int]:
        listed: set[int] = set()
        for page in range(1, 80):
            data = None
            for per_page in (10, 20, 50):
                try:
                    data = self._fetch_page(page, per_page)
                    if data.get("success") and data.get("data"):
                        break
                except RuntimeError:
                    continue
            if not data or not data.get("success"):
                continue
            listed.update(int(item["id"]) for item in data.get("data") or [])
            if not (data.get("meta") or {}).get("nextPage"):
                break
            self.client.pause()
        return listed

    def _folder_api_detail_ids(self, folders_payload: dict[str, Any]) -> list[int]:
        text = str(folders_payload)
        return sorted(set(int(x) for x in re.findall(r"apiDetail\.(\d+)", text)))

    def collect(self, *, folders_payload: dict[str, Any] | None = None) -> dict[str, Any]:
        store: dict[int, dict[str, Any]] = {}
        expected = 0

        try:
            meta = self._fetch_page(1, self.client.config.per_page_options[0]).get("meta") or {}
            expected = int(meta.get("total") or 0)
        except RuntimeError:
            pass

        self._paginate(store)

        listed_ids = self._list_ids_via_small_pages()
        missing_from_list = sorted(listed_ids - set(store))
        if missing_from_list:
            self._fetch_by_ids(store, missing_from_list)

        if folders_payload:
            folder_ids = self._folder_api_detail_ids(folders_payload)
            missing_folder = [i for i in folder_ids if i not in store]
            if missing_folder:
                self._fetch_by_ids(store, missing_folder)

        return {
            "success": True,
            "data": list(store.values()),
            "meta": {
                "total": len(store),
                "expected": expected,
                "listed_ids": len(listed_ids),
            },
        }
