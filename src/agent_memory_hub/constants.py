from __future__ import annotations

APP_NAME = "agent-memory-hub"
DEFAULT_DRIVE_ROOT = "AgentMemoryHub"
REGISTRY_MANIFEST_NAME = "projects_manifest.json"
PROJECTS_DIRNAME = "projects"
REGISTRY_DIRNAME = "registry"
DB_FILENAME = "registry.db"
DEFAULT_AUTOSYNC_INTERVAL_SECONDS = 60
MANIFEST_VERSION = "1"
IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "target",
    "__pycache__",
    ".pytest_cache",
    "coverage",
    ".cache",
}
CANONICAL_MEMORY_DIRS = (
    "summaries",
    "decisions",
    "repo_map",
    "conversations",
    "artifacts/bootstrap",
    "embeddings",
    "snapshots",
)
