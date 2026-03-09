from __future__ import annotations

from pathlib import Path

from agent_memory_hub.utils.time import utc_now


def test_registry_create_and_list(registry_service) -> None:  # type: ignore[no-untyped-def]
    from agent_memory_hub.models.project import ProjectRecord

    now = utc_now()
    registry_service.create_project(
        ProjectRecord(
            name="Demo",
            slug="demo",
            local_path="/tmp/demo",
            memory_local_path="/tmp/memory",
            created_at=now,
            updated_at=now,
        )
    )

    projects = registry_service.list_projects()

    assert len(projects) == 1
    assert projects[0].slug == "demo"


def test_registry_export_manifest(registry_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    destination = tmp_path / "manifest.json"
    manifest = registry_service.export_manifest(str(destination))

    assert destination.exists()
    assert manifest.version == "1"
