from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from agent_memory_hub.services.sync_service import SyncService
from agent_memory_hub.utils.locks import FileLock


@dataclass
class AutoSyncService:
    sync_service: SyncService
    lock_path: Path

    def run_once(self, slug: str, memory_path: Path) -> bool:
        lock = FileLock(self.lock_path)
        if not lock.acquire():
            return False
        try:
            self.sync_service.push_project(slug, memory_path)
        finally:
            lock.release()
        return True

    def run_loop(
        self, slug: str, memory_path: Path, interval_seconds: int, iterations: int = 1
    ) -> int:
        count = 0
        for _ in range(iterations):
            if self.run_once(slug, memory_path):
                count += 1
            time.sleep(interval_seconds)
        return count
