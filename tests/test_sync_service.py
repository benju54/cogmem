from __future__ import annotations

from pathlib import Path

from agent_memory_hub.services.google_drive_service import RemoteFile


def test_sync_planner_upload_and_download(memory_service, sync_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    memory_path = tmp_path / "memory"
    memory_service.initialize_project_memory("demo", "Demo", memory_path)
    (memory_path / "summaries" / "project_summary.md").write_text("local", encoding="utf-8")
    memory_service.refresh_manifest(memory_path, "demo", "Demo")

    remote = [
        RemoteFile(
            path="repo_map/repo_map.json",
            checksum="other",
            modified_at="999999999999999999",
            content=b"{}",
        ),
        RemoteFile(
            path="new/remote.txt",
            checksum="abc",
            modified_at="999999999999999999",
            content=b"remote",
        ),
    ]

    plan = sync_service.plan_project_sync(memory_path, remote)

    assert "summaries/project_summary.md" in plan.uploads
    assert "new/remote.txt" in plan.downloads


def test_conflict_resolution_creates_copy(memory_service, sync_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    memory_path = tmp_path / "memory"
    memory_service.initialize_project_memory("demo", "Demo", memory_path)
    target = memory_path / "summaries" / "project_summary.md"
    target.write_text("same-time-local", encoding="utf-8")
    memory_service.refresh_manifest(memory_path, "demo", "Demo")
    manifest = (memory_path / "manifest.json").read_text(encoding="utf-8")
    manifest_files = __import__("json").loads(manifest)["files"]
    modified_at = next(
        item["modified_at"]
        for item in manifest_files
        if item["path"] == "summaries/project_summary.md"
    )
    sync_service.google_drive_service.remote_files["demo"] = [
        RemoteFile(
            path="summaries/project_summary.md",
            checksum="remote-checksum",
            modified_at=modified_at,
            content=b"remote",
        )
    ]

    plan = sync_service.pull_project("demo", memory_path)

    assert plan.conflicts
    conflict_path = memory_path / plan.conflicts[0].resolved_path
    assert conflict_path.exists()
