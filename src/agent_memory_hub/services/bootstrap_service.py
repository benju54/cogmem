from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.table import Table

from agent_memory_hub.models.project import ProjectRecord
from agent_memory_hub.services.memory_service import MemoryService
from agent_memory_hub.services.project_service import ProjectService
from agent_memory_hub.services.registry_service import RegistryService
from agent_memory_hub.services.sync_service import SyncService


class BootstrapService:
    def __init__(
        self,
        registry_service: RegistryService,
        project_service: ProjectService,
        memory_service: MemoryService,
        sync_service: SyncService,
        console: Console,
    ) -> None:
        self.registry_service = registry_service
        self.project_service = project_service
        self.memory_service = memory_service
        self.sync_service = sync_service
        self.console = console

    def render_picker(self, projects: list[ProjectRecord]) -> None:
        table = Table(title="Projects")
        for column in ("Name", "Slug", "Local Path", "Sync", "Last Sync", "Memory Artifacts"):
            table.add_column(column)
        for project in projects:
            table.add_row(
                project.name,
                project.slug,
                project.local_path,
                "yes" if project.sync_enabled else "no",
                project.last_sync_at.isoformat() if project.last_sync_at else "-",
                str(self.memory_service.artifact_count(Path(project.memory_local_path))),
            )
        self.console.print(table)

    def start(self, slug: str | None = None) -> tuple[ProjectRecord, Path]:
        projects = self.registry_service.list_projects()
        if not projects:
            raise ValueError("No projects found. Create one with `amh project create`.")
        self.render_picker(projects)
        selected = next((project for project in projects if project.slug == slug), projects[0])
        self.registry_service.activate_project(selected.slug)
        context = self.memory_service.build_bootstrap_context(
            project_name=selected.name,
            slug=selected.slug,
            local_path=selected.local_path,
            memory_path=Path(selected.memory_local_path),
            sync_status="enabled" if selected.sync_enabled else "disabled",
        )
        bootstrap_path = (
            Path(selected.memory_local_path) / "artifacts" / "bootstrap" / ".session_bootstrap.md"
        )
        self.memory_service.write_bootstrap_file(context, bootstrap_path)
        return selected, bootstrap_path
