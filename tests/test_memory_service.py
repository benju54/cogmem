from __future__ import annotations

import json
from pathlib import Path


def test_memory_ingest_and_decision(memory_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    memory_path = tmp_path / "memory"
    memory_service.initialize_project_memory("demo", "Demo", memory_path)
    note = tmp_path / "note.md"
    note.write_text("hello", encoding="utf-8")

    memory_service.ingest_note("demo", "Decision", note, memory_path, "Demo")
    memory_service.add_decision("demo", "Use poppler", "Chosen for OCR", memory_path, "Demo")

    notes_lines = (
        (memory_path / "conversations" / "session_notes.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    decision_lines = (
        (memory_path / "decisions" / "decision_log.jsonl").read_text(encoding="utf-8").splitlines()
    )

    assert json.loads(notes_lines[0])["title"] == "Decision"
    assert json.loads(decision_lines[0])["title"] == "Use poppler"


def test_repo_map_generation(memory_service, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "src").mkdir()
    (repo / "src" / "main.py").write_text("print('x')", encoding="utf-8")
    memory_path = tmp_path / "memory"
    memory_service.initialize_project_memory("demo", "Demo", memory_path)

    output = memory_service.build_repo_map("demo", repo, memory_path)
    payload = json.loads(output.read_text(encoding="utf-8"))

    assert any(item["path"] == "src" for item in payload["items"])
