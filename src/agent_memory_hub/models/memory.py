from __future__ import annotations

from pydantic import BaseModel, Field


class ManifestFileEntry(BaseModel):
    path: str
    checksum: str
    modified_at: str
    size: int


class ProjectManifest(BaseModel):
    version: str = "1"
    project_slug: str
    project_name: str
    generated_at: str
    sync_metadata: dict[str, str | None]
    checksums: dict[str, str] = Field(default_factory=dict)
    indexes: dict[str, list[str]] = Field(default_factory=dict)
    files: list[ManifestFileEntry] = Field(default_factory=list)


class BootstrapContext(BaseModel):
    project_name: str
    slug: str
    local_path: str
    memory_path: str
    recent_decisions: list[str] = Field(default_factory=list)
    repo_map_summary: list[str] = Field(default_factory=list)
    recent_notes: list[str] = Field(default_factory=list)
    sync_status: str = "disabled"
    suggested_next_actions: list[str] = Field(default_factory=list)
