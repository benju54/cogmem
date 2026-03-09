from __future__ import annotations

from pathlib import Path

from agent_memory_hub.storage.manifest import build_manifest


def test_manifest_creation(tmp_path: Path) -> None:
    memory_root = tmp_path / "memory"
    (memory_root / "summaries").mkdir(parents=True)
    summary_file = memory_root / "summaries" / "project_summary.md"
    summary_file.write_text("summary", encoding="utf-8")

    manifest = build_manifest(memory_root, "demo", "Demo")

    assert manifest.project_slug == "demo"
    assert manifest.checksums["summaries/project_summary.md"]
    assert manifest.files[0].path == "summaries/project_summary.md"
