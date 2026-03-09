from __future__ import annotations

import re
from pathlib import Path


def safe_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "project"


def sanitize_local_path(raw_path: str | Path) -> Path:
    path = Path(raw_path).expanduser().resolve()
    return path
