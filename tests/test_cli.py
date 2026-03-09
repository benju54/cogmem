from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from agent_memory_hub.cli import app

runner = CliRunner()


def test_cli_init_and_project_create(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("AMH_DATA_DIR", str(tmp_path / "data"))
    repo = tmp_path / "repo"

    result = runner.invoke(app, ["init"])
    create = runner.invoke(app, ["project", "create", "--name", "OCR Engine", "--path", str(repo)])
    listing = runner.invoke(app, ["project", "list", "--json"])

    assert result.exit_code == 0
    assert create.exit_code == 0
    assert "ocr-engine" in listing.stdout


def test_cli_start_generates_bootstrap(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("AMH_DATA_DIR", str(tmp_path / "data"))
    repo = tmp_path / "repo"
    runner.invoke(app, ["init"])
    runner.invoke(app, ["project", "create", "--name", "OCR Engine", "--path", str(repo)])

    result = runner.invoke(app, ["start", "--slug", "ocr-engine"])

    bootstrap = (
        tmp_path
        / "data"
        / "projects"
        / "ocr-engine"
        / "artifacts"
        / "bootstrap"
        / ".session_bootstrap.md"
    )
    assert result.exit_code == 0
    assert bootstrap.exists()
