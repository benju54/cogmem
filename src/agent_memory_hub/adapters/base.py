from __future__ import annotations

from enum import StrEnum


class AdapterTarget(StrEnum):
    LOCAL_AGENT = "local-agent"
    CLAUDE_CODE = "claude-code"
    GEMINI_CLI = "gemini-cli"
