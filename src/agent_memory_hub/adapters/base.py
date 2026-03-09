from __future__ import annotations

from enum import StrEnum


class AdapterTarget(StrEnum):
    CODEX = "codex"
    CLAUDE_CODE = "claude-code"
    GEMINI_CLI = "gemini-cli"
