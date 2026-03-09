from __future__ import annotations

from pathlib import Path

from agent_memory_hub.models.memory import ProjectManifest
from agent_memory_hub.models.sync import ConflictRecord, SyncPlan
from agent_memory_hub.services.google_drive_service import GoogleDriveService, RemoteFile
from agent_memory_hub.utils.hashing import file_sha256
from agent_memory_hub.utils.jsonio import read_json
from agent_memory_hub.utils.time import utc_now_iso


class SyncService:
    def __init__(self, google_drive_service: GoogleDriveService) -> None:
        self.google_drive_service = google_drive_service

    def status(self) -> dict[str, str | bool | None]:
        return self.google_drive_service.status()

    def plan_project_sync(self, memory_path: Path, remote_files: list[RemoteFile]) -> SyncPlan:
        local_manifest = self._load_manifest(memory_path)
        local_map = {entry.path: entry for entry in local_manifest.files}
        remote_map = {entry.path: entry for entry in remote_files}
        plan = SyncPlan()

        for relative_path, local_entry in local_map.items():
            remote_entry = remote_map.get(relative_path)
            if remote_entry is None:
                plan.uploads.append(relative_path)
                continue
            if remote_entry.checksum == local_entry.checksum:
                continue
            if remote_entry.modified_at > local_entry.modified_at:
                plan.downloads.append(relative_path)
            elif remote_entry.modified_at < local_entry.modified_at:
                plan.uploads.append(relative_path)
            else:
                suffix = Path(relative_path).suffix
                conflict_name = (
                    f"{Path(relative_path).stem}.conflict.{utc_now_iso().replace(':', '-')}{suffix}"
                )
                plan.conflicts.append(
                    ConflictRecord(
                        relative_path=relative_path,
                        local_checksum=local_entry.checksum,
                        remote_checksum=remote_entry.checksum,
                        resolved_path=str(Path(relative_path).with_name(conflict_name)),
                    )
                )

        for relative_path in remote_map:
            if relative_path not in local_map:
                plan.downloads.append(relative_path)

        return plan

    def dry_run(self, slug: str, memory_path: Path) -> SyncPlan:
        return self.plan_project_sync(
            memory_path, self.google_drive_service.list_project_files(slug)
        )

    def pull_project(self, slug: str, memory_path: Path) -> SyncPlan:
        remote_files = self.google_drive_service.list_project_files(slug)
        plan = self.plan_project_sync(memory_path, remote_files)
        remote_map = {item.path: item for item in remote_files}
        for relative_path in plan.downloads:
            target = memory_path / relative_path
            remote = remote_map[relative_path]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(remote.content)
        for conflict in plan.conflicts:
            remote = remote_map[conflict.relative_path]
            conflict_path = memory_path / conflict.resolved_path
            conflict_path.parent.mkdir(parents=True, exist_ok=True)
            conflict_path.write_bytes(remote.content)
        return plan

    def push_project(self, slug: str, memory_path: Path) -> SyncPlan:
        plan = self.dry_run(slug, memory_path)
        for relative_path in plan.uploads:
            self.google_drive_service.upload_file(slug, relative_path, memory_path / relative_path)
        return plan

    def _load_manifest(self, memory_path: Path) -> ProjectManifest:
        payload = read_json(memory_path / "manifest.json", default=None)
        if payload is None:
            raise FileNotFoundError(f"Manifest missing: {memory_path / 'manifest.json'}")
        return ProjectManifest.model_validate(payload)

    @staticmethod
    def compute_file_checksum(path: Path) -> str:
        return file_sha256(path)
