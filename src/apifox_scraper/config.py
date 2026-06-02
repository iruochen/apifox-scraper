"""Configuration loading from YAML and CLI overrides."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from apifox_scraper.url_parser import ParsedApifoxUrl, parse_apifox_url


@dataclass
class ExportOptions:
    raw: bool = True
    openapi: bool = True
    apifox_native: bool = True


@dataclass
class NativeOptions:
    include_docs_placeholders: bool = True
    default_server_url: str = ""


@dataclass
class SourceOptions:
    # mcp_then_crawl | crawl_only
    mode: str = "mcp_then_crawl"
    # Optional path to OAS json fetched by MCP tools.
    mcp_oas_file: str = ""


@dataclass
class ScraperConfig:
    parsed_url: ParsedApifoxUrl
    output_dir: Path = Path("./output")
    locale: str = "zh-CN"
    per_page_options: list[int] = field(default_factory=lambda: [150, 75, 100, 50])
    ids_batch_size: int = 25
    request_delay_seconds: float = 0.25
    max_retries: int = 12
    export: ExportOptions = field(default_factory=ExportOptions)
    native: NativeOptions = field(default_factory=NativeOptions)
    source: SourceOptions = field(default_factory=SourceOptions)

    @property
    def project_id(self) -> int:
        return self.parsed_url.project_id

    @property
    def branch_id(self) -> str:
        if not self.parsed_url.branch_id:
            raise ValueError(
                "branchId is required. Add ?branchId=... to the URL or set branch_id in config."
            )
        return self.parsed_url.branch_id

    @property
    def project_api_base(self) -> str:
        return self.parsed_url.project_api_base


def _merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge_dict(out[key], value)
        else:
            out[key] = value
    return out


def load_config(
    *,
    url: str | None = None,
    config_path: Path | None = None,
    overrides: dict[str, Any] | None = None,
) -> ScraperConfig:
    data: dict[str, Any] = {}
    if config_path and config_path.exists():
        with config_path.open(encoding="utf-8") as f:
            loaded = yaml.safe_load(f) or {}
        if not isinstance(loaded, dict):
            raise ValueError(f"Config file must be a mapping: {config_path}")
        data = loaded

    if overrides:
        data = _merge_dict(data, overrides)

    source_url = url or data.get("url")
    if not source_url:
        raise ValueError("Provide --url or url: in config file")

    api_base = data.get("api_base", "https://app.apifox.com")
    parsed = parse_apifox_url(source_url, default_api_base=api_base)

    if data.get("project_id"):
        parsed = ParsedApifoxUrl(
            api_base=parsed.api_base,
            project_id=int(data["project_id"]),
            branch_id=str(data.get("branch_id") or parsed.branch_id or ""),
            api_detail_id=parsed.api_detail_id,
            source_url=parsed.source_url,
        )
    if data.get("branch_id"):
        parsed = ParsedApifoxUrl(
            api_base=parsed.api_base,
            project_id=parsed.project_id,
            branch_id=str(data["branch_id"]),
            api_detail_id=parsed.api_detail_id,
            source_url=parsed.source_url,
        )

    export_raw = data.get("export", {})
    native_raw = data.get("native", {})
    source_raw = data.get("source", {})

    return ScraperConfig(
        parsed_url=parsed,
        output_dir=Path(data.get("output_dir", "./output")),
        locale=str(data.get("locale", "zh-CN")),
        per_page_options=list(data.get("per_page_options", [150, 75, 100, 50])),
        ids_batch_size=int(data.get("ids_batch_size", 25)),
        request_delay_seconds=float(data.get("request_delay_seconds", 0.25)),
        max_retries=int(data.get("max_retries", 12)),
        export=ExportOptions(
            raw=bool(export_raw.get("raw", True)),
            openapi=bool(export_raw.get("openapi", True)),
            apifox_native=bool(export_raw.get("apifox_native", True)),
        ),
        native=NativeOptions(
            include_docs_placeholders=bool(native_raw.get("include_docs_placeholders", True)),
            default_server_url=str(native_raw.get("default_server_url", "")),
        ),
        source=SourceOptions(
            mode=str(source_raw.get("mode", "mcp_then_crawl")),
            mcp_oas_file=str(source_raw.get("mcp_oas_file", "")),
        ),
    )
