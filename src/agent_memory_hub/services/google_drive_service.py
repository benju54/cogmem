from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.file"]


@dataclass
class RemoteFile:
    path: str
    checksum: str
    modified_at: str
    content: bytes


class GoogleDriveService:
    def __init__(
        self, credentials_file: Path | None, token_file: Path, root_folder_name: str
    ) -> None:
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.root_folder_name = root_folder_name
        self._client: Any | None = None
        self._credentials: Any | None = None

    def is_configured(self) -> bool:
        return self.credentials_file is not None and self.credentials_file.exists()

    def is_authenticated(self) -> bool:
        credentials = self._load_saved_credentials()
        return bool(credentials is not None and getattr(credentials, "valid", False))

    def login(self) -> bool:
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.is_configured():
            return False

        credentials = self._load_saved_credentials()
        if credentials is not None and getattr(credentials, "valid", False):
            self._credentials = credentials
        elif (
            credentials is not None
            and getattr(credentials, "expired", False)
            and getattr(credentials, "refresh_token", None)
        ):
            self._refresh_credentials(credentials)
            self._credentials = credentials
        else:
            self._credentials = self._run_installed_app_flow()

        self._write_token(self._credentials)
        self._client = self._build_client(self._credentials)
        self.ensure_root_folder()
        return True

    def status(self) -> dict[str, str | bool | None]:
        credentials = self._load_saved_credentials()
        root_folder_id = None
        if credentials is not None and getattr(credentials, "valid", False):
            self._credentials = credentials
            try:
                root_folder_id = self.find_folder_id(self.root_folder_name)
            except Exception:
                root_folder_id = None
        return {
            "configured": self.is_configured(),
            "authenticated": bool(credentials is not None and getattr(credentials, "valid", False)),
            "root_folder_id": root_folder_id,
        }

    def list_project_files(self, slug: str) -> list[RemoteFile]:
        _ = slug
        return []

    def upload_file(self, slug: str, relative_path: str, local_file: Path) -> None:
        _ = (slug, relative_path, local_file)

    def download_file(self, slug: str, relative_path: str, destination: Path) -> None:
        _ = (slug, relative_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.touch()

    def fetch_registry_manifest(self) -> dict[str, Any] | None:
        return None

    def push_registry_manifest(self, manifest_path: Path) -> None:
        _ = manifest_path

    def create_project_folder(self, slug: str) -> str:
        projects_folder_id = self.ensure_folder("projects", parent_id=self.ensure_root_folder())
        return self.ensure_folder(slug, parent_id=projects_folder_id)

    def ensure_root_folder(self) -> str:
        existing = self.find_folder_id(self.root_folder_name)
        if existing is not None:
            return existing
        return self.ensure_folder(self.root_folder_name)

    def find_folder_id(self, name: str, parent_id: str | None = None) -> str | None:
        service = self._get_client()
        escaped_name = name.replace("'", "\\'")
        query_parts = [
            "mimeType = 'application/vnd.google-apps.folder'",
            "trashed = false",
            f"name = '{escaped_name}'",
        ]
        if parent_id is not None:
            query_parts.append(f"'{parent_id}' in parents")
        response = (
            service.files()
            .list(
                q=" and ".join(query_parts),
                spaces="drive",
                fields="files(id,name)",
                pageSize=1,
            )
            .execute()
        )
        files = cast(list[dict[str, str]], response.get("files", []))
        if not files:
            return None
        return files[0]["id"]

    def ensure_folder(self, name: str, parent_id: str | None = None) -> str:
        existing = self.find_folder_id(name, parent_id=parent_id)
        if existing is not None:
            return existing

        body: dict[str, Any] = {
            "name": name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if parent_id is not None:
            body["parents"] = [parent_id]

        response = self._get_client().files().create(body=body, fields="id").execute()
        return cast(str, response["id"])

    def _load_saved_credentials(self) -> Any | None:
        if not self.token_file.exists():
            return None
        credentials_cls = self._import_google_credentials()
        try:
            credentials = credentials_cls.from_authorized_user_file(
                str(self.token_file), DRIVE_SCOPES
            )
        except (ValueError, json.JSONDecodeError, OSError):
            return None
        return credentials

    def _refresh_credentials(self, credentials: Any) -> None:
        request_cls = self._import_google_request()
        credentials.refresh(request_cls())

    def _run_installed_app_flow(self) -> Any:
        if self.credentials_file is None:
            raise RuntimeError("Google credentials file is not configured.")
        flow_cls = self._import_installed_app_flow()
        flow = flow_cls.from_client_secrets_file(str(self.credentials_file), DRIVE_SCOPES)
        return flow.run_local_server(port=0, open_browser=True)

    def _write_token(self, credentials: Any) -> None:
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        self.token_file.write_text(credentials.to_json(), encoding="utf-8")

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if self._credentials is None:
            credentials = self._load_saved_credentials()
            if credentials is None or not getattr(credentials, "valid", False):
                raise RuntimeError(
                    "Google Drive client is not authenticated. Run `amh sync login-google`."
                )
            self._credentials = credentials
        self._client = self._build_client(self._credentials)
        return self._client

    def _build_client(self, credentials: Any) -> Any:
        build = self._import_google_build()
        return build("drive", "v3", credentials=credentials, cache_discovery=False)

    @staticmethod
    def _import_google_credentials() -> Any:
        try:
            from google.oauth2.credentials import Credentials
        except ImportError as exc:  # pragma: no cover - dependency failure path
            raise RuntimeError(
                "Google support is not installed. Run `uv sync --extra google --dev`."
            ) from exc
        return Credentials

    @staticmethod
    def _import_google_request() -> Any:
        try:
            from google.auth.transport.requests import Request
        except ImportError as exc:  # pragma: no cover - dependency failure path
            raise RuntimeError(
                "Google support is not installed. Run `uv sync --extra google --dev`."
            ) from exc
        return Request

    @staticmethod
    def _import_installed_app_flow() -> Any:
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
        except ImportError as exc:  # pragma: no cover - dependency failure path
            raise RuntimeError(
                "Google OAuth support is not installed. Run `uv sync --extra google --dev`."
            ) from exc
        return InstalledAppFlow

    @staticmethod
    def _import_google_build() -> Any:
        try:
            from googleapiclient.discovery import build
        except ImportError as exc:  # pragma: no cover - dependency failure path
            raise RuntimeError(
                "Google Drive API client is not installed. Run `uv sync --extra google --dev`."
            ) from exc
        return build
