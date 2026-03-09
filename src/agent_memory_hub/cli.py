from __future__ import annotations

import json
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console

from agent_memory_hub.adapters.base import AdapterTarget
from agent_memory_hub.config import Settings
from agent_memory_hub.db.sqlite import Database
from agent_memory_hub.logging import configure_logging
from agent_memory_hub.services.adapter_service import AdapterService
from agent_memory_hub.services.autosync_service import AutoSyncService
from agent_memory_hub.services.bootstrap_service import BootstrapService
from agent_memory_hub.services.google_drive_service import GoogleDriveService
from agent_memory_hub.services.memory_service import MemoryService
from agent_memory_hub.services.project_service import ProjectService
from agent_memory_hub.services.registry_service import RegistryService
from agent_memory_hub.services.sync_service import SyncService
from agent_memory_hub.storage.local_storage import LocalStorage

app = typer.Typer(help="Persistent project memory for coding agents.")
project_app = typer.Typer()
memory_app = typer.Typer()
sync_app = typer.Typer()
adapter_app = typer.Typer()
app.add_typer(project_app, name="project")
app.add_typer(memory_app, name="memory")
app.add_typer(sync_app, name="sync")
app.add_typer(adapter_app, name="adapter")
console = Console()


def build_services() -> dict[str, Any]:
    settings = Settings()
    settings.ensure_directories()
    connection = Database(settings.db_path).connect()
    registry = RegistryService(connection)
    storage = LocalStorage()
    memory = MemoryService(storage)
    project = ProjectService(registry, memory, settings.projects_root)
    drive = GoogleDriveService(
        settings.google_credentials_file, settings.token_path, settings.google_drive_root
    )
    sync = SyncService(drive)
    bootstrap = BootstrapService(registry, project, memory, sync, console)
    adapter = AdapterService(registry, memory)
    autosync = AutoSyncService(sync, settings.data_dir / ".autosync.lock")
    return {
        "settings": settings,
        "connection": connection,
        "registry": registry,
        "memory": memory,
        "project": project,
        "drive": drive,
        "sync": sync,
        "bootstrap": bootstrap,
        "adapter": adapter,
        "autosync": autosync,
    }


@contextmanager
def service_scope() -> Generator[dict[str, Any], None, None]:
    services = build_services()
    try:
        yield services
    finally:
        connection = services.get("connection")
        if isinstance(connection, sqlite3.Connection):
            connection.close()


@app.callback()
def app_callback(verbose: bool = typer.Option(False, "--verbose")) -> None:
    configure_logging(verbose=verbose)


@app.command("init")
def init_cmd() -> None:
    with service_scope() as services:
        services["registry"].export_manifest(str(services["settings"].registry_export_path))
        console.print("Initialized agent-memory-hub.")


@app.command("start")
def start_cmd(slug: str | None = typer.Option(None, "--slug")) -> None:
    with service_scope() as services:
        project, bootstrap_path = services["bootstrap"].start(slug=slug)
        console.print(f"Selected project: {project.name} ({project.slug})")
        console.print(f"Local path: {project.local_path}")
        console.print(f"Memory path: {project.memory_local_path}")
        console.print(f"Bootstrap: {bootstrap_path}")


@project_app.command("list")
def project_list(json_output: bool = typer.Option(False, "--json")) -> None:
    with service_scope() as services:
        projects = [
            project.model_dump(mode="json") for project in services["registry"].list_projects()
        ]
        if json_output:
            typer.echo(json.dumps(projects, indent=2))
            return
        for project in projects:
            console.print(f"{project['slug']}: {project['name']} -> {project['local_path']}")


@project_app.command("create")
def project_create(
    name: str = typer.Option(..., "--name"), path: str = typer.Option(..., "--path")
) -> None:
    with service_scope() as services:
        project = services["project"].create_project(name=name, local_path=path)
        services["registry"].export_manifest(str(services["settings"].registry_export_path))
        console.print(f"Created project {project.slug}")


@project_app.command("show")
def project_show(slug: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        payload = project.model_dump(mode="json")
        typer.echo(json.dumps(payload, indent=2) if json_output else json.dumps(payload, indent=2))


@project_app.command("activate")
def project_activate(slug: str) -> None:
    with service_scope() as services:
        project = services["registry"].activate_project(slug)
        console.print(f"Activated {project.slug}")


@project_app.command("remove")
def project_remove(slug: str, soft: bool = typer.Option(True, "--soft/--hard")) -> None:
    with service_scope() as services:
        services["registry"].remove_project(slug, soft=soft)
        console.print(f"Removed {slug}")


@project_app.command("rescan")
def project_rescan(slug: str) -> None:
    with service_scope() as services:
        output = services["project"].rescan_repo_map(slug)
        console.print(f"Repo map updated: {output}")


@memory_app.command("status")
def memory_status(slug: str) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        count = services["memory"].artifact_count(Path(project.memory_local_path))
        console.print(f"{slug}: {count} artifacts")


@memory_app.command("ingest-note")
def memory_ingest_note(
    slug: str,
    title: Annotated[str, typer.Option("--title")],
    file: Annotated[Path, typer.Option("--file")],
) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        services["memory"].ingest_note(
            slug=slug,
            title=title,
            note_file=file,
            memory_path=Path(project.memory_local_path),
            project_name=project.name,
        )
        console.print(f"Ingested note into {slug}")


@memory_app.command("add-decision")
def memory_add_decision(
    slug: str, title: str = typer.Option(..., "--title"), body: str = typer.Option(..., "--body")
) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        services["memory"].add_decision(
            slug, title, body, Path(project.memory_local_path), project.name
        )
        console.print(f"Added decision to {slug}")


@memory_app.command("build-repo-map")
def memory_build_repo_map(slug: str) -> None:
    with service_scope() as services:
        output = services["project"].rescan_repo_map(slug)
        console.print(f"Repo map built: {output}")


@memory_app.command("summarize")
def memory_summarize(slug: str) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        output = services["memory"].summarize(Path(project.memory_local_path), project.name)
        console.print(f"Summary updated: {output}")


@memory_app.command("export")
def memory_export(slug: str) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        typer.echo(
            json.dumps(services["memory"].export_memory(Path(project.memory_local_path)), indent=2)
        )


@sync_app.command("login-google")
def sync_login_google() -> None:
    with service_scope() as services:
        success = services["drive"].login()
        if not success:
            raise typer.BadParameter("Google credentials file is not configured.")
        console.print("Google Drive login state initialized.")


@sync_app.command("status")
def sync_status() -> None:
    with service_scope() as services:
        typer.echo(json.dumps(services["sync"].status(), indent=2))


@sync_app.command("pull")
def sync_pull() -> None:
    with service_scope() as services:
        for project in services["registry"].list_projects():
            if project.sync_enabled:
                services["sync"].pull_project(project.slug, Path(project.memory_local_path))
        console.print("Pull completed.")


@sync_app.command("push")
def sync_push() -> None:
    with service_scope() as services:
        for project in services["registry"].list_projects():
            if project.sync_enabled:
                services["sync"].push_project(project.slug, Path(project.memory_local_path))
        console.print("Push completed.")


@sync_app.command("project")
def sync_project(
    slug: str,
    pull: bool = typer.Option(False, "--pull"),
    push: bool = typer.Option(False, "--push"),
) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        if pull:
            services["sync"].pull_project(slug, Path(project.memory_local_path))
        if push:
            services["sync"].push_project(slug, Path(project.memory_local_path))
        console.print(f"Sync finished for {slug}")


@sync_app.command("enable")
def sync_enable(slug: str) -> None:
    with service_scope() as services:
        services["registry"].update_sync(slug, True)
        console.print(f"Sync enabled for {slug}")


@sync_app.command("disable")
def sync_disable(slug: str) -> None:
    with service_scope() as services:
        services["registry"].update_sync(slug, False)
        console.print(f"Sync disabled for {slug}")


autosync_app = typer.Typer()
sync_app.add_typer(autosync_app, name="autosync")


@autosync_app.command("start")
def autosync_start(slug: str, iterations: int = typer.Option(1, "--iterations")) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        count = services["autosync"].run_loop(
            slug,
            Path(project.memory_local_path),
            services["settings"].autosync_interval_seconds,
            iterations=iterations,
        )
        console.print(f"Autosync runs: {count}")


@autosync_app.command("stop")
def autosync_stop() -> None:
    with service_scope() as services:
        lock_path = services["settings"].data_dir / ".autosync.lock"
        if lock_path.exists():
            lock_path.unlink()
        console.print("Autosync stopped.")


@autosync_app.command("once")
def autosync_once(slug: str) -> None:
    with service_scope() as services:
        project = services["registry"].get_project(slug)
        if project is None:
            raise typer.BadParameter(f"Unknown project: {slug}")
        services["autosync"].run_once(slug, Path(project.memory_local_path))
        console.print("Autosync run completed.")


@sync_app.command("dry-run")
def sync_dry_run() -> None:
    with service_scope() as services:
        payload: dict[str, object] = {}
        for project in services["registry"].list_projects():
            payload[project.slug] = (
                services["sync"]
                .dry_run(project.slug, Path(project.memory_local_path))
                .model_dump(mode="json")
            )
        typer.echo(json.dumps(payload, indent=2))


@adapter_app.command("bootstrap")
def adapter_bootstrap(
    slug: str, target: Annotated[AdapterTarget, typer.Option("--target")]
) -> None:
    with service_scope() as services:
        output = services["adapter"].bootstrap(slug, target.value)
        console.print(f"Bootstrap generated: {output}")


@app.command("doctor")
def doctor() -> None:
    with service_scope() as services:
        settings = services["settings"]
        payload = {
            "data_dir": str(settings.data_dir),
            "config_dir": str(settings.config_dir),
            "db_exists": settings.db_path.exists(),
            "google": services["sync"].status(),
            "projects_root_writable": settings.projects_root.exists(),
        }
        typer.echo(json.dumps(payload, indent=2))
