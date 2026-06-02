from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def json_schema_to_oas(schema: dict | None) -> dict:
    if not schema:
        return {"type": "object"}
    if isinstance(schema, dict) and schema.get("type") == "reference" and schema.get("reference"):
        ref = schema["reference"]
        if not ref.startswith("#/"):
            ref = f"#/components/schemas/{ref}"
        return {"$ref": ref}
    return schema


class OpenApiExporter:
    def __init__(self, output_dir: Path, *, default_server: str = "") -> None:
        self.output_path = output_dir / "openapi.json"
        self.default_server = default_server

    def _operation(self, api: dict[str, Any]) -> dict[str, Any]:
        op: dict[str, Any] = {
            "summary": api.get("name") or "",
            "description": api.get("description") or "",
            "operationId": api.get("operationId") or str(api.get("id")),
            "tags": list(api.get("tags") or []),
            "parameters": [],
            "responses": {},
        }

        for param in api.get("parameters") or []:
            if not isinstance(param, dict):
                continue
            loc = (param.get("in") or param.get("location") or "query").lower()
            p = {
                "name": param.get("name", ""),
                "in": loc,
                "description": param.get("description") or "",
                "required": bool(param.get("required")),
                "schema": json_schema_to_oas(param.get("schema") or param.get("jsonSchema")),
            }
            if param.get("example") is not None:
                p["example"] = param.get("example")
            op["parameters"].append(p)

        body = api.get("requestBody") or {}
        if body:
            content: dict[str, Any] = {}
            media_types = body.get("mediaType") or body.get("type") or ["application/json"]
            if isinstance(media_types, str):
                media_types = [media_types]
            for mt in media_types:
                content[mt] = {
                    "schema": json_schema_to_oas(body.get("jsonSchema") or body.get("schema")),
                }
                if body.get("example") is not None:
                    content[mt]["example"] = body.get("example")
            if not content:
                content["application/json"] = {
                    "schema": json_schema_to_oas(body.get("jsonSchema") or body.get("schema")),
                }
            op["requestBody"] = {"content": content}

        for resp in api.get("responses") or []:
            code = str(resp.get("code") or resp.get("name") or "200")
            op["responses"][code] = {
                "description": resp.get("description") or "",
                "content": {},
            }
            ct = resp.get("contentType") or resp.get("mediaType") or "application/json"
            if resp.get("jsonSchema") or resp.get("itemSchema"):
                op["responses"][code]["content"][ct] = {
                    "schema": json_schema_to_oas(resp.get("jsonSchema") or resp.get("itemSchema")),
                }

        if not op["responses"]:
            op["responses"]["200"] = {"description": "OK"}
        return op

    def export(
        self,
        *,
        project: dict[str, Any],
        apis: list[dict[str, Any]],
        schemas: list[dict[str, Any]],
        folders: list[dict[str, Any]],
    ) -> Path:
        folder_names = {int(f["id"]): f.get("name", "") for f in folders if f.get("id") is not None}
        oas: dict[str, Any] = {
            "openapi": "3.0.3",
            "info": {
                "title": project.get("name") or "Apifox Import",
                "description": project.get("description") or "",
                "version": "1.0.0",
            },
            "paths": {},
            "components": {"schemas": {}},
            "tags": [],
        }

        if self.default_server:
            oas["servers"] = [{"url": self.default_server}]

        for schema in schemas:
            sid = schema.get("id")
            if not sid:
                continue
            key = f"schema_{sid}"
            oas["components"]["schemas"][key] = json_schema_to_oas(
                schema.get("jsonSchema") or schema.get("schema") or {"type": "object"}
            )

        seen_tags: set[str] = set()
        for api in apis:
            path = api.get("path") or "/"
            method = (api.get("method") or "get").lower()
            oas["paths"].setdefault(path, {})
            op = self._operation(api)
            folder_id = api.get("folderId")
            if folder_id and folder_id in folder_names:
                tag = folder_names[folder_id]
                if tag and tag not in op["tags"]:
                    op["tags"].append(tag)
                if tag and tag not in seen_tags:
                    seen_tags.add(tag)
                    oas["tags"].append({"name": tag})
            oas["paths"][path][method] = op

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.output_path.open("w", encoding="utf-8") as f:
            json.dump(oas, f, ensure_ascii=False, indent=2)
        return self.output_path
