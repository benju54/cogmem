from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileLock:
    path: Path

    def acquire(self) -> bool:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.touch(exist_ok=False)
        except FileExistsError:
            return False
        return True

    def release(self) -> None:
        if self.path.exists():
            self.path.unlink()
