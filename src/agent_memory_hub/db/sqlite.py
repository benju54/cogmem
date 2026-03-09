from __future__ import annotations

import sqlite3
from pathlib import Path

from agent_memory_hub.db.migrations import run_migrations


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        run_migrations(connection)
        return connection
