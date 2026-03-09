from __future__ import annotations

from pydantic import BaseModel, Field


class ConflictRecord(BaseModel):
    relative_path: str
    local_checksum: str | None = None
    remote_checksum: str | None = None
    resolved_path: str


class SyncPlan(BaseModel):
    uploads: list[str] = Field(default_factory=list)
    downloads: list[str] = Field(default_factory=list)
    conflicts: list[ConflictRecord] = Field(default_factory=list)
    registry_pull: bool = False
    registry_push: bool = False


class SyncStatus(BaseModel):
    configured: bool
    authenticated: bool
    root_folder_id: str | None = None
