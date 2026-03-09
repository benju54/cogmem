from __future__ import annotations

from pydantic import BaseModel

from agent_memory_hub.models.project import ProjectRecord


class RegistryManifest(BaseModel):
    version: str = "1"
    exported_at: str
    projects: list[ProjectRecord]
