from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProjectRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    name: str
    slug: str
    local_path: str
    memory_local_path: str
    drive_folder_id: str | None = None
    active: bool = False
    created_at: datetime
    updated_at: datetime
    last_opened_at: datetime | None = None
    last_sync_at: datetime | None = None
    sync_enabled: bool = False
    notes: str | None = None
