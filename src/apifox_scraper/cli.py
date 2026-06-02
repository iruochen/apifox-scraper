from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from apifox_scraper import __version__
from apifox_scraper.config import load_config
from apifox_scraper.pipeline import ScrapePipeline
from apifox_scraper.url_parser import parse_apifox_url


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apifox-scraper",
        description="Scrape publicly shared Apifox projects and export import files.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--url", help="Apifox public project or API share URL")
    parser.add_argument("--config", type=Path, help="YAML config file path")
    parser.add_argument("--output", type=Path, help="Output directory")
    parser.add_argument(
        "--parse-url-only",
        action="store_true",
        help="Print parsed project/branch ids and exit",
    )
    parser.add_argument(
        "--skip-openapi",
        action="store_true",
        help="Do not write openapi.json",
    )
    parser.add_argument(
        "--skip-native",
        action="store_true",
        help="Do not write apifox-project.apifox.json",
    )
    parser.add_argument(
        "--server",
        help="Default server base URL for OpenAPI / native export",
    )
    parser.add_argument(
        "--offline-raw-dir",
        type=Path,
        help="Skip network scrape; build exports from an existing raw/ directory",
    )
    parser.add_argument(
        "--mcp-oas-file",
        type=Path,
        help="Prefer this MCP-fetched OAS file for openapi.json; fallback to crawl data when absent.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.parse_url_only:
        if not args.url:
            print("--url is required with --parse-url-only", file=sys.stderr)
            return 2
        parsed = parse_apifox_url(args.url)
        print(json.dumps(parsed.__dict__, ensure_ascii=False, indent=2))
        return 0

    overrides: dict = {}
    if args.output:
        overrides["output_dir"] = str(args.output)
    if args.skip_openapi:
        overrides.setdefault("export", {})["openapi"] = False
    if args.skip_native:
        overrides.setdefault("export", {})["apifox_native"] = False
    if args.server:
        overrides.setdefault("native", {})["default_server_url"] = args.server
    if args.mcp_oas_file:
        overrides.setdefault("source", {})["mcp_oas_file"] = str(args.mcp_oas_file)
        overrides.setdefault("source", {})["mode"] = "mcp_then_crawl"

    config = load_config(url=args.url, config_path=args.config, overrides=overrides or None)
    summary = ScrapePipeline(config, offline_raw_dir=args.offline_raw_dir).run()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
