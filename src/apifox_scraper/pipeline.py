from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from apifox_scraper.client import ApifoxClient
from apifox_scraper.collectors import ApiCollector, ProjectCollector, SchemaCollector
from apifox_scraper.config import ScraperConfig
from apifox_scraper.exporters import ApifoxNativeExporter, OpenApiExporter, RawExporter


class ScrapePipeline:
    def __init__(self, config: ScraperConfig, *, offline_raw_dir: Path | None = None) -> None:
        self.config = config
        self.output_dir = config.output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.offline_raw_dir = offline_raw_dir
        self.client = ApifoxClient(config)

    def _load_raw(self, name: str, *, default: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self.offline_raw_dir is not None
        path = self.offline_raw_dir / name
        if not path.exists():
            if default is not None:
                return default
            raise FileNotFoundError(path)
        with path.open(encoding="utf-8") as f:
            return json.load(f)

    def _export_all(
        self,
        *,
        project_bundle: dict[str, Any],
        schemas_payload: dict[str, Any],
        apis_payload: dict[str, Any],
    ) -> dict[str, Any]:
        summary: dict[str, Any] = {"output_dir": str(self.output_dir)}

        project_data = (project_bundle["project"].get("data") or {})
        modules = (project_bundle["modules"].get("data") or [])
        folders = (project_bundle["folders"].get("data") or [])
        schemas = (schemas_payload.get("data") or [])
        apis = apis_payload.get("data") or []
        settings = (project_bundle["settings"].get("data") or {})
        common_parameters = (project_bundle["common_parameters"].get("data") or {})
        security_schemes = (project_bundle["security_schemes"].get("data") or [])
        scrape_meta = apis_payload.get("meta") or {}

        if self.config.export.raw:
            raw = RawExporter(self.output_dir)
            paths = {
                "project.json": project_bundle["project"],
                "modules.json": project_bundle["modules"],
                "api-folders.json": project_bundle["folders"],
                "settings.json": project_bundle["settings"],
                "common-parameters.json": project_bundle["common_parameters"],
                "security-schemes.json": project_bundle["security_schemes"],
                "data-schemas.json": schemas_payload,
                "http-apis-all.json": apis_payload,
            }
            summary["raw_files"] = {k: str(raw.save(k, v)) for k, v in paths.items()}

        if self.config.export.openapi:
            path = OpenApiExporter(
                self.output_dir,
                default_server=self.config.native.default_server_url,
            ).export(
                project=project_data,
                apis=apis,
                schemas=schemas,
                folders=folders,
            )
            summary["openapi"] = str(path)

        if self.config.export.apifox_native:
            path = ApifoxNativeExporter(
                self.output_dir,
                include_doc_placeholders=self.config.native.include_docs_placeholders,
                default_server_url=self.config.native.default_server_url,
            ).export(
                project=project_data,
                modules=modules,
                folders=folders,
                apis=apis,
                schemas=schemas,
                settings=settings,
                common_parameters=common_parameters,
                security_schemes=security_schemes,
                source_url=self.config.parsed_url.source_url,
                scrape_meta=scrape_meta,
            )
            summary["apifox_native"] = str(path)

        summary["stats"] = {
            "apis": len(apis),
            "schemas": len(schemas),
            "folders": len(folders),
            "expected_apis": scrape_meta.get("expected"),
        }

        manifest_path = self.output_dir / "manifest.json"
        with manifest_path.open("w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        summary["manifest"] = str(manifest_path)
        return summary

    def run(self) -> dict[str, Any]:
        if self.offline_raw_dir:
            project_bundle = {
                "project": self._load_raw("project.json"),
                "modules": self._load_raw("modules.json"),
                "folders": self._load_raw("api-folders.json"),
                "settings": self._load_raw("settings.json"),
                "common_parameters": self._load_raw("common-parameters.json"),
                "security_schemes": self._load_raw(
                    "security-schemes.json",
                    default={"success": True, "data": []},
                ),
            }
            schemas_payload = self._load_raw("data-schemas.json")
            apis_payload = self._load_raw("http-apis-all.json")
            return self._export_all(
                project_bundle=project_bundle,
                schemas_payload=schemas_payload,
                apis_payload=apis_payload,
            )

        project_bundle = ProjectCollector(self.client).collect()
        folders_payload = project_bundle["folders"]
        schemas_payload = SchemaCollector(self.client).collect()
        apis_payload = ApiCollector(self.client).collect(folders_payload=folders_payload)

        return self._export_all(
            project_bundle=project_bundle,
            schemas_payload=schemas_payload,
            apis_payload=apis_payload,
        )
