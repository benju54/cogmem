from __future__ import annotations

from pathlib import Path

from agent_memory_hub.services.memory_service import MemoryService
from agent_memory_hub.services.registry_service import RegistryService


class AdapterService:
    def __init__(self, registry_service: RegistryService, memory_service: MemoryService) -> None:
        self.registry_service = registry_service
        self.memory_service = memory_service

    def bootstrap(self, slug: str, target: str) -> Path:
        project = self.registry_service.get_project(slug)
        if project is None:
            raise ValueError(f"Unknown project: {slug}")
        context = self.memory_service.build_bootstrap_context(
            project_name=project.name,
            slug=project.slug,
            local_path=project.local_path,
            memory_path=Path(project.memory_local_path),
            sync_status="enabled" if project.sync_enabled else "disabled",
        )
        output = (
            Path(project.memory_local_path)
            / "artifacts"
            / "bootstrap"
            / f".session_bootstrap.{target}.md"
        )
        return self.memory_service.write_bootstrap_file(context, output)
