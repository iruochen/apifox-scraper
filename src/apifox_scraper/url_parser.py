"""Parse Apifox share / project URLs into project and branch identifiers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse


@dataclass(frozen=True)
class ParsedApifoxUrl:
    api_base: str
    project_id: int
    branch_id: str | None
    api_detail_id: int | None
    source_url: str

    @property
    def project_api_base(self) -> str:
        return f"{self.api_base.rstrip('/')}/api/v1/projects/{self.project_id}"


_PROJECT_RE = re.compile(r"/project/(\d+)")
_API_DETAIL_RE = re.compile(r"/apis/api-(\d+)")


def parse_apifox_url(url: str, *, default_api_base: str = "https://app.apifox.com") -> ParsedApifoxUrl:
    parsed = urlparse(url.strip())
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"Invalid URL: {url!r}")

    api_base = f"{parsed.scheme}://{parsed.netloc}"
    if "apifox" not in parsed.netloc:
        raise ValueError(f"URL does not look like an Apifox host: {url!r}")

    project_match = _PROJECT_RE.search(parsed.path)
    if not project_match:
        raise ValueError(f"Could not find project id in URL path: {url!r}")
    project_id = int(project_match.group(1))

    query = parse_qs(parsed.query)
    branch_values = query.get("branchId") or query.get("branch_id")
    branch_id = branch_values[0] if branch_values else None

    api_match = _API_DETAIL_RE.search(parsed.path)
    api_detail_id = int(api_match.group(1)) if api_match else None

    return ParsedApifoxUrl(
        api_base=api_base or default_api_base,
        project_id=project_id,
        branch_id=branch_id,
        api_detail_id=api_detail_id,
        source_url=url.strip(),
    )
