from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from agent_memory_hub.cli import app

runner = CliRunner()


def setup_project(tmp_path: Path, monkeypatch) -> Path:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("AMH_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("AMH_AUTOSYNC_INTERVAL_SECONDS", "0")
    repo = tmp_path / "repo"
    runner.invoke(app, ["init"])
    runner.invoke(app, ["project", "create", "--name", "OCR Engine", "--path", str(repo)])
    return repo


def test_project_show_activate_remove_and_rescan(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    setup_project(tmp_path, monkeypatch)

    show = runner.invoke(app, ["project", "show", "ocr-engine", "--json"])
    activate = runner.invoke(app, ["project", "activate", "ocr-engine"])
    rescan = runner.invoke(app, ["project", "rescan", "ocr-engine"])
    remove = runner.invoke(app, ["project", "remove", "ocr-engine", "--soft"])

    assert show.exit_code == 0
    assert json.loads(show.stdout)["slug"] == "ocr-engine"
    assert activate.exit_code == 0
    assert rescan.exit_code == 0
    assert remove.exit_code == 0


def test_memory_commands(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    setup_project(tmp_path, monkeypatch)
    note = tmp_path / "note.md"
    note.write_text("hello", encoding="utf-8")

    status = runner.invoke(app, ["memory", "status", "ocr-engine"])
    ingest = runner.invoke(
        app, ["memory", "ingest-note", "ocr-engine", "--title", "Decision", "--file", str(note)]
    )
    decision = runner.invoke(
        app,
        ["memory", "add-decision", "ocr-engine", "--title", "Use poppler", "--body", "Chosen"],
    )
    repo_map = runner.invoke(app, ["memory", "build-repo-map", "ocr-engine"])
    summarize = runner.invoke(app, ["memory", "summarize", "ocr-engine"])
    exported = runner.invoke(app, ["memory", "export", "ocr-engine"])

    assert status.exit_code == 0
    assert ingest.exit_code == 0
    assert decision.exit_code == 0
    assert repo_map.exit_code == 0
    assert summarize.exit_code == 0
    assert "project_slug" in exported.stdout


def test_sync_adapter_and_doctor_commands(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    setup_project(tmp_path, monkeypatch)
    creds = tmp_path / "creds.json"
    creds.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("AMH_GOOGLE_CREDENTIALS_FILE", str(creds))
    monkeypatch.setattr(
        "agent_memory_hub.services.google_drive_service.GoogleDriveService.login",
        lambda self: True,
    )

    enable = runner.invoke(app, ["sync", "enable", "ocr-engine"])
    status = runner.invoke(app, ["sync", "status"])
    dry_run = runner.invoke(app, ["sync", "dry-run"])
    push = runner.invoke(app, ["sync", "push"])
    pull = runner.invoke(app, ["sync", "pull"])
    project_pull = runner.invoke(app, ["sync", "project", "ocr-engine", "--pull"])
    project_push = runner.invoke(app, ["sync", "project", "ocr-engine", "--push"])
    once = runner.invoke(app, ["sync", "autosync", "once", "ocr-engine"])
    start = runner.invoke(app, ["sync", "autosync", "start", "ocr-engine", "--iterations", "1"])
    stop = runner.invoke(app, ["sync", "autosync", "stop"])
    adapter = runner.invoke(app, ["adapter", "bootstrap", "ocr-engine", "--target", "local-agent"])
    doctor = runner.invoke(app, ["doctor"])
    login = runner.invoke(app, ["sync", "login-google"])
    disable = runner.invoke(app, ["sync", "disable", "ocr-engine"])

    assert enable.exit_code == 0
    assert status.exit_code == 0
    assert "configured" in status.stdout
    assert dry_run.exit_code == 0
    assert push.exit_code == 0
    assert pull.exit_code == 0
    assert project_pull.exit_code == 0
    assert project_push.exit_code == 0
    assert once.exit_code == 0
    assert start.exit_code == 0
    assert stop.exit_code == 0
    assert adapter.exit_code == 0
    assert doctor.exit_code == 0
    assert login.exit_code == 0
    assert disable.exit_code == 0
