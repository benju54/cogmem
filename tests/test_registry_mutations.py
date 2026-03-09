from __future__ import annotations

from pathlib import Path


def test_registry_activate_update_sync_and_remove(registry_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    from agent_memory_hub.models.project import ProjectRecord
    from agent_memory_hub.utils.time import utc_now

    now = utc_now()
    local = tmp_path / "repo"
    memory = tmp_path / "memory"
    local.mkdir()
    memory.mkdir()
    registry_service.create_project(
        ProjectRecord(
            name="Demo",
            slug="demo",
            local_path=str(local),
            memory_local_path=str(memory),
            created_at=now,
            updated_at=now,
        )
    )

    active = registry_service.activate_project("demo")
    registry_service.update_sync("demo", True, last_sync_at=now)
    registry_service.remove_project("demo", soft=True)
    fetched = registry_service.get_project("demo")

    assert active.active is True
    assert fetched is not None
    assert fetched.sync_enabled is True
    assert "[removed]" in (fetched.notes or "")
