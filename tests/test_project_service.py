from __future__ import annotations

from pathlib import Path


def test_project_create(project_service, settings) -> None:  # type: ignore[no-untyped-def]
    repo = Path(settings.data_dir) / "repos" / "ocr-engine"
    project = project_service.create_project("OCR Engine", str(repo))

    assert project.slug == "ocr-engine"
    assert Path(project.local_path).exists()
    assert Path(project.memory_local_path, "manifest.json").exists()


def test_project_rescan(project_service, settings) -> None:  # type: ignore[no-untyped-def]
    repo = Path(settings.data_dir) / "repos" / "ocr-engine"
    repo.mkdir(parents=True)
    (repo / "README.md").write_text("demo", encoding="utf-8")
    project_service.create_project("OCR Engine", str(repo))

    output = project_service.rescan_repo_map("ocr-engine")

    assert output.exists()
