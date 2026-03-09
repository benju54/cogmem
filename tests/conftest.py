from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest

from agent_memory_hub.config import Settings
from agent_memory_hub.db.sqlite import Database
from agent_memory_hub.services.google_drive_service import GoogleDriveService, RemoteFile
from agent_memory_hub.services.memory_service import MemoryService
from agent_memory_hub.services.project_service import ProjectService
from agent_memory_hub.services.registry_service import RegistryService
from agent_memory_hub.services.sync_service import SyncService
from agent_memory_hub.storage.local_storage import LocalStorage


class FakeGoogleDriveService(GoogleDriveService):
    def __init__(self, root: Path) -> None:
        super().__init__(
            credentials_file=root / "creds.json",
            token_file=root / "token.json",
            root_folder_name="AgentMemoryHub",
        )
        self.remote_files: dict[str, list[RemoteFile]] = {}
        self.uploads: list[tuple[str, str]] = []

    def list_project_files(self, slug: str) -> list[RemoteFile]:
        return self.remote_files.get(slug, [])

    def upload_file(self, slug: str, relative_path: str, local_file: Path) -> None:
        self.uploads.append((slug, relative_path))


@pytest.fixture()
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("AMH_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("AMH_GOOGLE_CREDENTIALS_FILE", str(tmp_path / "creds.json"))
    config = Settings()
    config.ensure_directories()
    return config


@pytest.fixture()
def registry_service(settings: Settings) -> Generator[RegistryService, None, None]:
    connection = Database(settings.db_path).connect()
    service = RegistryService(connection)
    yield service
    connection.close()


@pytest.fixture()
def memory_service() -> MemoryService:
    return MemoryService(LocalStorage())


@pytest.fixture()
def project_service(
    settings: Settings, registry_service: RegistryService, memory_service: MemoryService
) -> ProjectService:
    return ProjectService(registry_service, memory_service, settings.projects_root)


@pytest.fixture()
def fake_drive(tmp_path: Path) -> FakeGoogleDriveService:
    return FakeGoogleDriveService(tmp_path)


@pytest.fixture()
def sync_service(fake_drive: FakeGoogleDriveService) -> SyncService:
    return SyncService(fake_drive)
