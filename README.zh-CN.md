# apifox-scraper

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

从 **公开分享** 的 [Apifox](https://apifox.com) 项目抓取接口文档（无需导出权限），生成可导入你自己 Apifox 账号的文件。

[English](README.md)

## 功能

- 可配置分享链接（自动解析 `projectId`、`branchId`）
- 抓取 HTTP 接口、目录树、数据模型、项目设置
- 支持 MCP 优先：若提供 MCP 导出的 OAS 文件，优先生成 OpenAPI，再回退爬取
- 分页容错（多种 `perPage` + `ids=` 批量补全）
- 导出：
  - **`openapi.json`** — OpenAPI 3.0（推荐导入）
  - **`apifox-project.apifox.json`** — 贴近 Apifox 原生目录结构的导入包
  - **`raw/`** — 原始 API 响应，便于二次开发

## 环境要求

- Python 3.10+
- 可访问 `app.apifox.com`（或你的 Apifox 域名）

## 安装

```bash
git clone https://github.com/iruochen/apifox-scraper.git
cd apifox-scraper
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## 快速开始

```bash
# 使用配置文件
cp config.example.yaml config.yaml
# 修改 url、output_dir
apifox-scraper --config config.yaml

# 或直接传 URL
apifox-scraper \
  --url "https://app.apifox.com/project/2393904/apis/api-196428362-run?branchId=2914965" \
  --output ./output/demo \
  --server "https://api.qixiangyun.com"
```

示例配置：[`examples/qixiangyun.yaml`](examples/qixiangyun.yaml)

## 生成文件位置

| 文件 | 路径 |
|------|------|
| **Apifox 原生导入包** | `{output_dir}/apifox-project.apifox.json` |
| OpenAPI 3.0 | `{output_dir}/openapi.json` |
| 抓取摘要 | `{output_dir}/manifest.json` |
| 原始 JSON | `{output_dir}/raw/` |

本仓库示例：`output/qixiangyun/apifox-project.apifox.json`（约 1GB，已在 `.gitignore` 中，不会提交到 GitHub）

## 导入 Apifox

### 方式 A — OpenAPI（推荐）

1. 打开你的 Apifox 项目 → **项目设置** → **导入数据**
2. 选择 **OpenAPI / Swagger**
3. 选择 `output/.../openapi.json`

### 方式 B — Apifox 原生格式

1. **项目设置** → **导入数据** → **Apifox**
2. 选择 `output/.../apifox-project.apifox.json`
3. 按需选择合并/覆盖目录

原生包会保留左侧目录树结构（`apiCollection`），接口字段与公开 API 返回一致。Markdown 文档正文在公开 API 中为 **403**，配置开启后会导出占位 `doc` 节点。

## 命令行

```bash
apifox-scraper --help

# 只解析 URL，不抓取
apifox-scraper --url "https://app.apifox.com/project/2393904?branchId=2914965" --parse-url-only
```

| 参数 | 说明 |
|------|------|
| `--url` | Apifox 分享链接 |
| `--config` | YAML 配置文件 |
| `--output` | 输出目录 |
| `--server` | OpenAPI / 原生导出中的默认服务地址 |
| `--skip-openapi` | 不生成 OpenAPI |
| `--skip-native` | 不生成原生包 |
| `--offline-raw-dir` | 从已有 `raw/` 生成导出（不请求网络） |
| `--mcp-oas-file` | MCP 导出的 OAS JSON 路径（优先作为 OpenAPI） |

## 配置说明

见 [`config.example.yaml`](config.example.yaml)。常用项：

| 配置项 | 说明 |
|--------|------|
| `url` | 公开项目或接口页 URL（需带 `branchId`） |
| `output_dir` | 输出目录 |
| `per_page_options` | 分页大小尝试顺序 |
| `native.default_server_url` | 文档中的默认前置 URL |
| `native.include_docs_placeholders` | 无法抓取 Markdown 时是否保留 doc 占位节点 |
| `source.mode` | `mcp_then_crawl` 或 `crawl_only` |
| `source.mcp_oas_file` | 来自 MCP 的本地 OAS JSON 文件 |

## 目录结构

```
src/apifox_scraper/
  cli.py              # 命令行入口
  config.py           # 配置加载
  url_parser.py       # URL 解析
  client.py           # HTTP 客户端
  collectors/         # 数据采集
  exporters/          # 导出 OpenAPI / 原生格式
  pipeline.py         # 流程编排
```

## 已知限制

- 仅适用于浏览器可匿名打开的 **公开** 项目。
- **Markdown 文档**（`doc.*`）公开 API 返回 403，仅能导出占位节点。
- **环境变量 / 密钥** 在公开接口中通常为空。
- Apifox 分页存在「Client version too low」等限制，工具会多策略去重补全，极少数接口可能仍缺失。
- 请遵守原项目的版权与使用条款。

## 声明

本工具与 Apifox 官方无关。请仅对你有权复制或迁移的项目使用。作者不对滥用行为负责。

## 许可证

MIT — 见 [LICENSE](LICENSE)。
