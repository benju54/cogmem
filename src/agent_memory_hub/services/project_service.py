from __future__ import annotations

from pathlib import Path

from agent_memory_hub.models.project import ProjectRecord
from agent_memory_hub.services.memory_service import MemoryService
from agent_memory_hub.services.registry_service import RegistryService
from agent_memory_hub.utils.paths import safe_slug, sanitize_local_path
from agent_memory_hub.utils.time import utc_now


class ProjectService:
    def __init__(
        self, registry_service: RegistryService, memory_service: MemoryService, projects_root: Path
    ) -> None:
        self.registry_service = registry_service
        self.memory_service = memory_service
        self.projects_root = projects_root

    def create_project(self, name: str, local_path: str, notes: str | None = None) -> ProjectRecord:
        slug = safe_slug(name)
        resolved_path = sanitize_local_path(local_path)
        if not resolved_path.exists():
            resolved_path.mkdir(parents=True, exist_ok=True)
        memory_path = self.projects_root / slug
        self.memory_service.initialize_project_memory(
            slug=slug, project_name=name, memory_path=memory_path
        )
        now = utc_now()
        project = ProjectRecord(
            name=name,
            slug=slug,
            local_path=str(resolved_path),
            memory_local_path=str(memory_path),
            created_at=now,
            updated_at=now,
            notes=notes,
        )
        return self.registry_service.create_project(project)

    def rescan_repo_map(self, slug: str) -> Path:
        project = self.registry_service.get_project(slug)
        if project is None:
            raise ValueError(f"Unknown project: {slug}")
        return self.memory_service.build_repo_map(
            project_slug=project.slug,
            local_path=Path(project.local_path),
            memory_path=Path(project.memory_local_path),
        )
