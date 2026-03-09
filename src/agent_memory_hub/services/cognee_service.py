from __future__ import annotations

from pathlib import Path


class CogneeService:
    def __init__(self) -> None:
        self.available = False
        try:
            import cognee  # type: ignore  # noqa: F401

            self.available = True
        except Exception:
            self.available = False

    def ingest_text(self, project_slug: str, text: str, source: str) -> bool:
        _ = (project_slug, text, source)
        return self.available

    def retrieve(self, project_slug: str, query: str, limit: int = 5) -> list[str]:
        _ = (project_slug, query, limit)
        return []

    def index_memory_path(self, project_slug: str, memory_path: Path) -> bool:
        _ = (project_slug, memory_path)
        return self.available
