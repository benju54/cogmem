from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from agent_memory_hub.models.project import ProjectRecord
from agent_memory_hub.models.registry import RegistryManifest
from agent_memory_hub.utils.jsonio import write_json
from agent_memory_hub.utils.time import utc_now_iso


class RegistryService:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def list_projects(self) -> list[ProjectRecord]:
        rows = self.connection.execute("SELECT * FROM projects ORDER BY name ASC").fetchall()
        return [self._row_to_project(row) for row in rows]

    def get_project(self, slug: str) -> ProjectRecord | None:
        row = self.connection.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
        return self._row_to_project(row) if row is not None else None

    def create_project(self, project: ProjectRecord) -> ProjectRecord:
        self.connection.execute(
            """
            INSERT INTO projects (
                name, slug, local_path, memory_local_path, drive_folder_id, active,
                created_at, updated_at, last_opened_at, last_sync_at, sync_enabled, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project.name,
                project.slug,
                project.local_path,
                project.memory_local_path,
                project.drive_folder_id,
                int(project.active),
                project.created_at.isoformat(),
                project.updated_at.isoformat(),
                project.last_opened_at.isoformat() if project.last_opened_at else None,
                project.last_sync_at.isoformat() if project.last_sync_at else None,
                int(project.sync_enabled),
                project.notes,
            ),
        )
        self.connection.commit()
        return self.get_project(project.slug) or project

    def activate_project(self, slug: str) -> ProjectRecord:
        now = utc_now_iso()
        self.connection.execute("UPDATE projects SET active = 0")
        self.connection.execute(
            "UPDATE projects SET active = 1, last_opened_at = ?, updated_at = ? WHERE slug = ?",
            (now, now, slug),
        )
        self.connection.commit()
        project = self.get_project(slug)
        if project is None:
            raise ValueError(f"Unknown project: {slug}")
        return project

    def update_sync(self, slug: str, enabled: bool, last_sync_at: datetime | None = None) -> None:
        self.connection.execute(
            "UPDATE projects SET sync_enabled = ?, last_sync_at = ?, updated_at = ? WHERE slug = ?",
            (
                int(enabled),
                last_sync_at.isoformat() if last_sync_at else None,
                utc_now_iso(),
                slug,
            ),
        )
        self.connection.commit()

    def remove_project(self, slug: str, soft: bool = True) -> None:
        if soft:
            self.connection.execute(
                """
                UPDATE projects
                SET active = 0, updated_at = ?, notes = COALESCE(notes, '') || '\n[removed]'
                WHERE slug = ?
                """,
                (utc_now_iso(), slug),
            )
        else:
            self.connection.execute("DELETE FROM projects WHERE slug = ?", (slug,))
        self.connection.commit()

    def export_manifest(self, destination: str) -> RegistryManifest:
        manifest = RegistryManifest(exported_at=utc_now_iso(), projects=self.list_projects())
        write_json(path=Path(destination), payload=manifest.model_dump(mode="json"))
        return manifest

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> ProjectRecord:
        def parse_dt(value: str | None) -> datetime | None:
            return datetime.fromisoformat(value) if value else None

        return ProjectRecord(
            id=row["id"],
            name=row["name"],
            slug=row["slug"],
            local_path=row["local_path"],
            memory_local_path=row["memory_local_path"],
            drive_folder_id=row["drive_folder_id"],
            active=bool(row["active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            last_opened_at=parse_dt(row["last_opened_at"]),
            last_sync_at=parse_dt(row["last_sync_at"]),
            sync_enabled=bool(row["sync_enabled"]),
            notes=row["notes"],
        )
