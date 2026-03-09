from __future__ import annotations

import json
from pathlib import Path

from agent_memory_hub.services.google_drive_service import GoogleDriveService


class FakeCredentials:
    def __init__(
        self, *, valid: bool = True, expired: bool = False, refresh_token: str | None = None
    ) -> None:
        self.valid = valid
        self.expired = expired
        self.refresh_token = refresh_token
        self.refreshed = False

    def refresh(self, request) -> None:  # type: ignore[no-untyped-def]
        _ = request
        self.valid = True
        self.expired = False
        self.refreshed = True

    def to_json(self) -> str:
        return json.dumps(
            {
                "token": "token",
                "refresh_token": self.refresh_token,
                "valid": self.valid,
                "expired": self.expired,
            }
        )


def test_google_drive_login_runs_oauth_flow(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    creds = tmp_path / "creds.json"
    creds.write_text("{}", encoding="utf-8")
    token = tmp_path / "token.json"
    service = GoogleDriveService(creds, token, "AgentMemoryHub")
    fake_credentials = FakeCredentials()

    monkeypatch.setattr(service, "_load_saved_credentials", lambda: None)
    monkeypatch.setattr(service, "_run_installed_app_flow", lambda: fake_credentials)
    monkeypatch.setattr(service, "_build_client", lambda credentials: object())
    monkeypatch.setattr(service, "ensure_root_folder", lambda: "root-123")

    assert service.login() is True
    assert token.exists()
    assert json.loads(token.read_text(encoding="utf-8"))["token"] == "token"


def test_google_drive_requires_credentials(tmp_path: Path) -> None:
    service = GoogleDriveService(
        tmp_path / "missing.json", tmp_path / "token.json", "AgentMemoryHub"
    )

    assert service.login() is False


def test_google_drive_login_refreshes_saved_token(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    creds = tmp_path / "creds.json"
    creds.write_text("{}", encoding="utf-8")
    token = tmp_path / "token.json"
    token.write_text("{}", encoding="utf-8")
    service = GoogleDriveService(creds, token, "AgentMemoryHub")
    fake_credentials = FakeCredentials(valid=False, expired=True, refresh_token="refresh")

    monkeypatch.setattr(service, "_load_saved_credentials", lambda: fake_credentials)
    monkeypatch.setattr(service, "_import_google_request", lambda: object)
    monkeypatch.setattr(service, "_build_client", lambda credentials: object())
    monkeypatch.setattr(service, "ensure_root_folder", lambda: "root-123")

    assert service.login() is True
    assert fake_credentials.refreshed is True


def test_google_drive_status_uses_saved_credentials(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    service = GoogleDriveService(tmp_path / "creds.json", tmp_path / "token.json", "AgentMemoryHub")
    fake_credentials = FakeCredentials(valid=True)

    monkeypatch.setattr(service, "_load_saved_credentials", lambda: fake_credentials)
    monkeypatch.setattr(service, "find_folder_id", lambda name: "root-123")

    status = service.status()

    assert status["authenticated"] is True
    assert status["root_folder_id"] == "root-123"


def test_google_drive_folder_creation_uses_client(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    class FakeFilesResource:
        def __init__(self) -> None:
            self.created_bodies: list[dict[str, object]] = []

        def list(self, **kwargs):  # type: ignore[no-untyped-def]
            _ = kwargs
            return self

        def create(self, **kwargs):  # type: ignore[no-untyped-def]
            self.created_bodies.append(kwargs["body"])
            return self

        def execute(self) -> dict[str, object]:
            if self.created_bodies:
                return {"id": "created-folder"}
            return {"files": []}

    class FakeClient:
        def __init__(self) -> None:
            self.files_resource = FakeFilesResource()

        def files(self) -> FakeFilesResource:
            return self.files_resource

    service = GoogleDriveService(tmp_path / "creds.json", tmp_path / "token.json", "AgentMemoryHub")
    monkeypatch.setattr(service, "_client", FakeClient())

    folder_id = service.ensure_folder("projects", parent_id="root")

    assert folder_id == "created-folder"
