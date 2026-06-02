from __future__ import annotations

from apifox_scraper.collectors.project import ProjectCollector


class FolderCollector:
    """Folder tree is included in ProjectCollector; kept for extension."""

    def __init__(self, project_collector: ProjectCollector) -> None:
        self._project = project_collector

    def collect(self):
        return self._project.collect()["folders"]
