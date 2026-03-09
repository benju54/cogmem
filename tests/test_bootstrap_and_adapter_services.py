from __future__ import annotations

from pathlib import Path
from typing import Any

from rich.console import Console

from agent_memory_hub.services.adapter_service import AdapterService
from agent_memory_hub.services.bootstrap_service import BootstrapService


def test_bootstrap_service_start_creates_file(
    registry_service: Any,
    project_service: Any,
    memory_service: Any,
    sync_service: Any,
    settings: Any,
) -> None:
    repo = Path(settings.data_dir) / "repo"
    project = project_service.create_project("OCR Engine", str(repo))
    bootstrap = BootstrapService(
        registry_service, project_service, memory_service, sync_service, Console(record=True)
    )

    selected, bootstrap_path = bootstrap.start(slug=project.slug)

    assert selected.slug == "ocr-engine"
    assert bootstrap_path.exists()
    assert "Session Bootstrap" in bootstrap_path.read_text(encoding="utf-8")


def test_adapter_service_bootstrap(
    registry_service: Any,
    project_service: Any,
    memory_service: Any,
    settings: Any,
) -> None:
    repo = Path(settings.data_dir) / "repo"
    project_service.create_project("OCR Engine", str(repo))
    adapter = AdapterService(registry_service, memory_service)

    output = adapter.bootstrap("ocr-engine", "local-agent")

    assert output.exists()
    assert output.name == ".session_bootstrap.local-agent.md"
