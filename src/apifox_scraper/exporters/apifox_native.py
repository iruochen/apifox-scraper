"""Build Apifox-native import JSON aligned with the public API payload shape."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class ApifoxNativeExporter:
    """Export a tree-shaped bundle close to Apifox desktop export."""

    FORMAT_VERSION = "1.2.0"

    def __init__(
        self,
        output_dir: Path,
        *,
        include_doc_placeholders: bool = True,
        default_server_url: str = "",
    ) -> None:
        self.output_path = output_dir / "apifox-project.apifox.json"
        self.include_doc_placeholders = include_doc_placeholders
        self.default_server_url = default_server_url

    def _parse_child_ref(self, ref: str) -> tuple[str, int]:
        kind, raw_id = ref.split(".", 1)
        return kind, int(raw_id)

    def _build_tree_items(
        self,
        children: list[str],
        *,
        folders_by_id: dict[int, dict[str, Any]],
        apis_by_id: dict[int, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for ref in children or []:
            kind, node_id = self._parse_child_ref(ref)
            if kind == "apiDetailFolder":
                folder = folders_by_id.get(node_id)
                if not folder:
                    continue
                child_items = self._build_tree_items(
                    folder.get("children") or [],
                    folders_by_id=folders_by_id,
                    apis_by_id=apis_by_id,
                )
                items.append(
                    {
                        "type": "folder",
                        "name": folder.get("name", ""),
                        "id": node_id,
                        "moduleId": folder.get("moduleId"),
                        "auth": folder.get("auth") or {},
                        "preProcessors": folder.get("preProcessors") or [],
                        "postProcessors": folder.get("postProcessors") or [],
                        "description": folder.get("description") or "",
                        "items": child_items,
                        "item": child_items,
                    }
                )
            elif kind == "apiDetail":
                api = apis_by_id.get(node_id)
                if not api:
                    continue
                items.append(
                    {
                        "type": "http",
                        "name": api.get("name", ""),
                        "id": node_id,
                        "api": api,
                    }
                )
            elif kind == "doc" and self.include_doc_placeholders:
                items.append(
                    {
                        "type": "doc",
                        "name": f"doc-{node_id}",
                        "id": node_id,
                        "content": "",
                        "visibility": "INHERITED",
                        "note": "Markdown body not available via public API (403).",
                    }
                )
        return items

    def _schema_collection(self, schemas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "type": "schema",
                "name": s.get("displayName") or s.get("name") or f"schema-{s.get('id')}",
                "id": s.get("id"),
                "schema": s,
            }
            for s in schemas
        ]

    def export(
        self,
        *,
        project: dict[str, Any],
        modules: list[dict[str, Any]],
        folders: list[dict[str, Any]],
        apis: list[dict[str, Any]],
        schemas: list[dict[str, Any]],
        settings: dict[str, Any],
        common_parameters: Any,
        security_schemes: Any,
        source_url: str,
        scrape_meta: dict[str, Any] | None = None,
    ) -> Path:
        folders_by_id = {int(f["id"]): f for f in folders if f.get("id") is not None}
        apis_by_id = {int(a["id"]): a for a in apis}

        roots = [f for f in folders if f.get("type") == "root"]
        root = roots[0] if roots else None
        api_collection: list[dict[str, Any]] = []
        if root:
            root_items = self._build_tree_items(
                root.get("children") or [],
                folders_by_id=folders_by_id,
                apis_by_id=apis_by_id,
            )
            api_collection.append(
                {
                    "type": "root",
                    "name": root.get("name", "根目录"),
                    "id": root.get("id"),
                    "moduleId": root.get("moduleId"),
                    "items": root_items,
                    "item": root_items,
                }
            )

        servers = []
        if self.default_server_url:
            servers = [{"name": "default", "baseUrl": self.default_server_url}]

        bundle: dict[str, Any] = {
            "apifoxProject": self.FORMAT_VERSION,
            "info": {
                "name": project.get("name", ""),
                "description": project.get("description", ""),
                "mockRule": project.get("mockRule") or {},
            },
            "projectSetting": settings,
            "modules": modules,
            "apiCollection": api_collection,
            "schemaCollection": [
                {
                    "name": modules[0].get("name", "默认模块") if modules else "Schemas",
                    "moduleId": modules[0].get("id") if modules else None,
                    "items": self._schema_collection(schemas),
                }
            ],
            "commonParameters": common_parameters,
            "securitySchemeCollection": security_schemes,
            "environmentCollection": [],
            "globals": [],
            "servers": servers,
            "meta": {
                "sourceUrl": source_url,
                "scrapedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "scrapeStats": scrape_meta or {},
            },
        }

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.output_path.open("w", encoding="utf-8") as f:
            json.dump(bundle, f, ensure_ascii=False, indent=2)
        return self.output_path
