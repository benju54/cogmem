from __future__ import annotations

from pathlib import Path

from agent_memory_hub.services.autosync_service import AutoSyncService


def test_autosync_run_once_and_lock(memory_service, sync_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    memory_path = tmp_path / "memory"
    memory_service.initialize_project_memory("demo", "Demo", memory_path)
    autosync = AutoSyncService(sync_service, tmp_path / ".lock")

    assert autosync.run_once("demo", memory_path) is True
    autosync.lock_path.touch()
    assert autosync.run_once("demo", memory_path) is False


def test_autosync_run_loop(memory_service, sync_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    memory_path = tmp_path / "memory"
    memory_service.initialize_project_memory("demo", "Demo", memory_path)
    autosync = AutoSyncService(sync_service, tmp_path / ".loop.lock")

    assert autosync.run_loop("demo", memory_path, interval_seconds=0, iterations=2) == 2
