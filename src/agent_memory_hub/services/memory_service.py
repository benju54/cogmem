from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from agent_memory_hub.constants import CANONICAL_MEMORY_DIRS, IGNORE_DIRS
from agent_memory_hub.models.memory import BootstrapContext
from agent_memory_hub.storage.local_storage import LocalStorage
from agent_memory_hub.storage.manifest import build_manifest
from agent_memory_hub.utils.jsonio import read_json, write_json
from agent_memory_hub.utils.time import utc_now_iso


class MemoryService:
    def __init__(self, storage: LocalStorage) -> None:
        self.storage = storage

    def initialize_project_memory(self, slug: str, project_name: str, memory_path: Path) -> Path:
        self.storage.ensure_dir(memory_path)
        for subdir in CANONICAL_MEMORY_DIRS:
            self.storage.ensure_dir(memory_path / subdir)
        self.storage.write_text(
            memory_path / "summaries" / "project_summary.md", f"# {project_name}\n"
        )
        self.storage.write_text(memory_path / "decisions" / "decision_log.jsonl", "")
        self.storage.write_text(memory_path / "conversations" / "session_notes.jsonl", "")
        write_json(
            memory_path / "repo_map" / "repo_map.json",
            {"project_slug": slug, "items": [], "generated_at": utc_now_iso()},
        )
        self.refresh_manifest(memory_path=memory_path, slug=slug, project_name=project_name)
        return memory_path / "manifest.json"

    def refresh_manifest(self, memory_path: Path, slug: str, project_name: str) -> Path:
        manifest = build_manifest(
            memory_root=memory_path, project_slug=slug, project_name=project_name
        )
        write_json(memory_path / "manifest.json", manifest.model_dump(mode="json"))
        return memory_path / "manifest.json"

    def ingest_note(
        self, slug: str, title: str, note_file: Path, memory_path: Path, project_name: str
    ) -> Path:
        body = note_file.read_text(encoding="utf-8")
        note_path = memory_path / "conversations" / "session_notes.jsonl"
        with note_path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps({"title": title, "body": body, "created_at": utc_now_iso()}) + "\n"
            )
        return self.refresh_manifest(memory_path, slug, project_name)

    def add_decision(
        self, slug: str, title: str, body: str, memory_path: Path, project_name: str
    ) -> Path:
        decision_path = memory_path / "decisions" / "decision_log.jsonl"
        with decision_path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps({"title": title, "body": body, "created_at": utc_now_iso()}) + "\n"
            )
        return self.refresh_manifest(memory_path, slug, project_name)

    def summarize(self, memory_path: Path, project_name: str, summary: str | None = None) -> Path:
        output = memory_path / "summaries" / "project_summary.md"
        if summary is None:
            summary = f"# {project_name}\n\nManaged by agent-memory-hub.\n"
        self.storage.write_text(output, summary)
        return output

    def export_memory(self, memory_path: Path) -> dict[str, object]:
        return cast(dict[str, object], read_json(memory_path / "manifest.json", default={}))

    def build_repo_map(self, project_slug: str, local_path: Path, memory_path: Path) -> Path:
        items: list[dict[str, object]] = []
        if local_path.exists():
            for child in sorted(local_path.iterdir()):
                if child.name in IGNORE_DIRS:
                    continue
                if child.is_dir():
                    file_count = sum(1 for path in child.rglob("*") if path.is_file())
                    items.append({"path": child.name, "type": "dir", "file_count": file_count})
                else:
                    items.append(
                        {
                            "path": child.name,
                            "type": "file",
                            "size": child.stat().st_size,
                            "suffix": child.suffix,
                        }
                    )
        repo_map_path = memory_path / "repo_map" / "repo_map.json"
        write_json(
            repo_map_path,
            {"project_slug": project_slug, "generated_at": utc_now_iso(), "items": items},
        )
        return repo_map_path

    def artifact_count(self, memory_path: Path) -> int:
        return sum(1 for path in memory_path.rglob("*") if path.is_file())

    def build_bootstrap_context(
        self,
        project_name: str,
        slug: str,
        local_path: str,
        memory_path: Path,
        sync_status: str,
    ) -> BootstrapContext:
        decisions_path = memory_path / "decisions" / "decision_log.jsonl"
        repo_map_path = memory_path / "repo_map" / "repo_map.json"
        notes_path = memory_path / "conversations" / "session_notes.jsonl"
        recent_decisions = [
            line for line in decisions_path.read_text(encoding="utf-8").splitlines()[-5:] if line
        ]
        notes = [line for line in notes_path.read_text(encoding="utf-8").splitlines()[-5:] if line]
        repo_map = read_json(repo_map_path, default={"items": []})
        repo_summary = [item["path"] for item in repo_map.get("items", [])[:10]]
        return BootstrapContext(
            project_name=project_name,
            slug=slug,
            local_path=local_path,
            memory_path=str(memory_path),
            recent_decisions=recent_decisions,
            repo_map_summary=repo_summary,
            recent_notes=notes,
            sync_status=sync_status,
            suggested_next_actions=[
                "Review recent decisions before editing code.",
                "Update the repo map after major file changes.",
                "Run sync push after important memory updates.",
            ],
        )

    def write_bootstrap_file(self, context: BootstrapContext, target_path: Path) -> Path:
        content = "\n".join(
            [
                "# Session Bootstrap",
                f"Project: {context.project_name}",
                f"Slug: {context.slug}",
                f"Local Path: {context.local_path}",
                f"Memory Path: {context.memory_path}",
                "",
                "## Recent Decisions",
                *(context.recent_decisions or ["None yet."]),
                "",
                "## Repo Map",
                *(context.repo_map_summary or ["No repo map entries yet."]),
                "",
                "## Recent Notes",
                *(context.recent_notes or ["No recent notes."]),
                "",
                "## Sync Status",
                context.sync_status,
                "",
                "## Suggested Next Actions",
                *(f"- {item}" for item in context.suggested_next_actions),
                "",
            ]
        )
        self.storage.write_text(target_path, content)
        return target_path
