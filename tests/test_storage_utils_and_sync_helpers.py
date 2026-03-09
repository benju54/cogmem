from __future__ import annotations

from pathlib import Path

from agent_memory_hub.services.google_drive_service import RemoteFile
from agent_memory_hub.utils.jsonio import read_json, write_json
from agent_memory_hub.utils.locks import FileLock


def test_jsonio_and_file_lock(tmp_path: Path) -> None:
    payload = {"a": 1}
    path = tmp_path / "data.json"
    write_json(path, payload)

    assert read_json(path) == payload

    lock = FileLock(tmp_path / ".lock")
    assert lock.acquire() is True
    assert lock.acquire() is False
    lock.release()
    assert not lock.path.exists()


def test_sync_push_pull_and_checksum(memory_service, sync_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    memory_path = tmp_path / "memory"
    memory_service.initialize_project_memory("demo", "Demo", memory_path)
    summary = memory_path / "summaries" / "project_summary.md"
    summary.write_text("local", encoding="utf-8")
    memory_service.refresh_manifest(memory_path, "demo", "Demo")

    sync_service.google_drive_service.remote_files["demo"] = [
        RemoteFile(
            path="conversations/remote.txt",
            checksum="abc",
            modified_at="999999999999999999",
            content=b"remote-text",
        )
    ]

    push_plan = sync_service.push_project("demo", memory_path)
    pull_plan = sync_service.pull_project("demo", memory_path)

    assert any(
        item[1] == "summaries/project_summary.md"
        for item in sync_service.google_drive_service.uploads
    )
    assert "conversations/remote.txt" in pull_plan.downloads
    assert sync_service.compute_file_checksum(summary)
    assert push_plan.uploads
