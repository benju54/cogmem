from __future__ import annotations

from pathlib import Path

from agent_memory_hub.models.memory import ManifestFileEntry, ProjectManifest
from agent_memory_hub.utils.hashing import file_sha256
from agent_memory_hub.utils.time import utc_now_iso


def build_manifest(memory_root: Path, project_slug: str, project_name: str) -> ProjectManifest:
    files: list[ManifestFileEntry] = []
    checksums: dict[str, str] = {}
    for file_path in sorted(path for path in memory_root.rglob("*") if path.is_file()):
        relative = file_path.relative_to(memory_root).as_posix()
        checksum = file_sha256(file_path)
        files.append(
            ManifestFileEntry(
                path=relative,
                checksum=checksum,
                modified_at=file_path.stat().st_mtime_ns.__str__(),
                size=file_path.stat().st_size,
            )
        )
        checksums[relative] = checksum

    return ProjectManifest(
        project_slug=project_slug,
        project_name=project_name,
        generated_at=utc_now_iso(),
        sync_metadata={"last_sync_at": None},
        checksums=checksums,
        indexes={
            "decisions": ["decisions/decision_log.jsonl"],
            "repo_map": ["repo_map/repo_map.json"],
            "summaries": ["summaries/project_summary.md"],
            "conversations": ["conversations/session_notes.jsonl"],
        },
        files=files,
    )
