from __future__ import annotations

import sqlite3


def run_migrations(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            local_path TEXT NOT NULL,
            memory_local_path TEXT NOT NULL,
            drive_folder_id TEXT,
            active INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_opened_at TEXT,
            last_sync_at TEXT,
            sync_enabled INTEGER NOT NULL DEFAULT 0,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS sync_state (
            project_slug TEXT NOT NULL,
            relative_path TEXT NOT NULL,
            checksum TEXT NOT NULL,
            modified_at TEXT NOT NULL,
            PRIMARY KEY (project_slug, relative_path)
        );
        """
    )
    connection.commit()
