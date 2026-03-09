from __future__ import annotations

from pathlib import Path

from platformdirs import user_config_dir, user_data_dir
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from agent_memory_hub.constants import (
    APP_NAME,
    DB_FILENAME,
    DEFAULT_AUTOSYNC_INTERVAL_SECONDS,
    DEFAULT_DRIVE_ROOT,
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AMH_", extra="ignore")

    data_dir: Path = Field(default_factory=lambda: Path(user_data_dir(APP_NAME)))
    config_dir: Path = Field(default_factory=lambda: Path(user_config_dir(APP_NAME)))
    google_credentials_file: Path | None = None
    google_token_file: Path | None = None
    google_drive_root: str = DEFAULT_DRIVE_ROOT
    autosync_interval_seconds: int = DEFAULT_AUTOSYNC_INTERVAL_SECONDS
    log_level: str = "INFO"

    @property
    def db_path(self) -> Path:
        return self.data_dir / DB_FILENAME

    @property
    def projects_root(self) -> Path:
        return self.data_dir / "projects"

    @property
    def registry_export_path(self) -> Path:
        return self.data_dir / "registry" / "projects_manifest.json"

    @property
    def token_path(self) -> Path:
        if self.google_token_file is not None:
            return self.google_token_file
        return self.config_dir / "google_token.json"

    def ensure_directories(self) -> None:
        for path in (
            self.data_dir,
            self.config_dir,
            self.projects_root,
            self.registry_export_path.parent,
        ):
            path.mkdir(parents=True, exist_ok=True)
