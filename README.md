# apifox-scraper

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Scrape **publicly shared** [Apifox](https://apifox.com) projects (no export permission required) and generate files you can import into your own Apifox workspace.

[中文文档](README.zh-CN.md)

## Features

- Configurable share URL (`projectId`, `branchId` parsed automatically)
- Collects HTTP APIs, folder tree, data schemas, project settings
- MCP-first workflow: prefer MCP-fetched OpenAPI when provided, then fallback to crawl
- Resilient pagination (`perPage` fallbacks + `ids=` batch recovery)
- Exports:
  - **`openapi.json`** — OpenAPI 3.0 (recommended for import)
  - **`apifox-project.apifox.json`** — tree-shaped bundle close to Apifox native layout
  - **`raw/`** — original API responses for debugging / custom tooling

## Requirements

- Python 3.10+
- Network access to `app.apifox.com` (or your Apifox host)

## Install

```bash
git clone https://github.com/iruochen/apifox-scraper.git
cd apifox-scraper
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Quick start

```bash
# Using a config file
cp config.example.yaml config.yaml
# edit url / output_dir
apifox-scraper --config config.yaml

# Or pass the URL directly
apifox-scraper \
  --url "https://app.apifox.com/project/2393904/apis/api-196428362-run?branchId=2914965" \
  --output ./output/demo \
  --server "https://api.qixiangyun.com"
```

Example project config: [`examples/qixiangyun.yaml`](examples/qixiangyun.yaml)

## Output files (after a run)

| File | Path |
|------|------|
| **Apifox native import** | `{output_dir}/apifox-project.apifox.json` |
| OpenAPI 3.0 | `{output_dir}/openapi.json` |
| Scrape manifest | `{output_dir}/manifest.json` |
| Raw API dumps | `{output_dir}/raw/` |

Example (this repo’s demo config): `output/qixiangyun/apifox-project.apifox.json`

## Import into Apifox

### Option A — OpenAPI (recommended)

1. Open your Apifox project → **Project Settings** → **Import Data**
2. Choose **OpenAPI / Swagger**
3. Select `output/.../openapi.json`

### Option B — Apifox native bundle

1. **Project Settings** → **Import Data** → **Apifox**
2. Select `output/.../apifox-project.apifox.json`
3. Review import options (merge vs overwrite folders)

The native file preserves folder hierarchy (`apiCollection` tree) and full API objects as returned by the public API. Markdown doc bodies are **not** available without guest doc permissions; placeholder `doc` nodes are included when enabled in config.

## CLI

```bash
apifox-scraper --help

# Inspect parsed IDs without scraping
apifox-scraper --url "https://app.apifox.com/project/2393904?branchId=2914965" --parse-url-only
```

| Flag | Description |
|------|-------------|
| `--url` | Apifox share URL |
| `--config` | YAML config file |
| `--output` | Output directory |
| `--server` | Default `servers[0].url` in OpenAPI / native export |
| `--skip-openapi` | Skip OpenAPI export |
| `--skip-native` | Skip native bundle export |
| `--offline-raw-dir` | Build exports from cached `raw/` (no HTTP) |
| `--mcp-oas-file` | MCP-fetched OAS JSON path (preferred OpenAPI source) |

## Configuration

See [`config.example.yaml`](config.example.yaml). Important fields:

| Key | Description |
|-----|-------------|
| `url` | Public project or API page URL (must include `branchId` query) |
| `output_dir` | Where artifacts are written |
| `per_page_options` | Pagination sizes tried in order |
| `native.default_server_url` | Base URL shown in exported docs |
| `native.include_docs_placeholders` | Add `doc` nodes when markdown cannot be fetched |
| `source.mode` | `mcp_then_crawl` or `crawl_only` |
| `source.mcp_oas_file` | Local OAS JSON from MCP export |

## Project layout

```
src/apifox_scraper/
  cli.py              # CLI entry
  config.py           # YAML + overrides
  url_parser.py       # URL → projectId / branchId
  client.py           # HTTP + retries
  collectors/         # apis, schemas, project metadata
  exporters/          # raw, openapi, apifox_native
  pipeline.py         # orchestration
```

## Limitations

- Only works for **public** projects you can open in a browser without login (or with public guest access).
- **Markdown docs** (`doc.*` nodes) return HTTP 403 on the public API; placeholders are exported instead.
- **Environments / secrets** are usually empty in public responses.
- Apifox pagination is unstable; the scraper deduplicates by API id and uses multiple strategies. A small number of APIs may still be missing if the server blocks requests.
- Respect the original project’s license and terms of use.

## Legal

This tool is unofficial and not affiliated with Apifox. Use it only for projects you are allowed to copy or migrate. The authors are not responsible for misuse.

## License

MIT — see [LICENSE](LICENSE).
