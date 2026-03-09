# cogmem

Persistent project memory for developers and terminal-based coding agents, backed by local files, SQLite, optional Cognee processing, and Google Drive sync.

## Purpose

`cogmem` gives you a stable project registry and per-project memory workspace that survives shell sessions and machine changes. It is CLI-first in `v0.1.0`, open-source, and structured so additional terminal integrations can be added without rewriting the core memory and sync layers.

## Features

- Project registry stored in SQLite with JSON export/import manifest support
- Per-project memory folders with canonical artifacts and snapshots
- Rich-powered startup picker and bootstrap file generation
- Google Drive sync with dry-run planning and conflict-safe downloads
- Optional Cognee-backed ingestion and retrieval behind a fallback layer
- Autosync worker with file locking
- Adapter bootstrap generation for a local agent, Claude Code, and Gemini CLI

## Architecture Overview

The application is organized into five layers:

1. Registry layer: SQLite-backed project metadata and sync state
2. Memory layer: canonical project memory files on the local filesystem
3. Sync layer: local/remote manifest planning plus Drive transport
4. Bootstrap layer: startup flow, project selection, and session bootstrap output
5. Adapter layer: lightweight target-specific bootstrap emitters

See [docs/architecture.md](/home/mistral/cogmem/docs/architecture.md) for details.

## Why It Feels Production-Ready

- Deterministic local state with SQLite plus file manifests
- Typed service-layer design with thin CLI commands
- Test coverage across registry, memory, sync planning, conflict handling, bootstrap generation, and mocked Google auth
- Optional remote sync that does not block the local product from working

## Install

Requirements:

- Python 3.11+
- `uv`

```bash
uv sync --all-extras --dev
```

If you only want Google Drive support in addition to the default app:

```bash
uv sync --extra google --dev
```

## Quickstart

```bash
uv run amh init
uv run amh project create --name "OCR Engine" --path /path/to/repo
uv run amh start
```

The default data root is `~/.agent-memory-hub`. Windows is experimental in `v0.1.0`.

## Google Drive Setup

Google Drive support is optional. Follow [docs/google-drive-setup.md](/home/mistral/cogmem/docs/google-drive-setup.md), then:

```bash
uv run amh sync login-google
uv run amh sync push
```

`amh sync login-google` now uses the desktop OAuth browser flow from Google's official Python client libraries. The OAuth token is stored in your user config directory.

## Command Examples

```bash
uv run amh project list
uv run amh memory add-decision ocr-engine --title "Use poppler" --body "Chosen for scanned PDF conversion"
uv run amh memory build-repo-map ocr-engine
uv run amh sync dry-run
uv run amh adapter bootstrap ocr-engine --target local-agent
```

## How To Test

```bash
make lint
make typecheck
make test
```

Integration tests are opt-in:

```bash
make test-integration
```

## Roadmap

- Deeper terminal-agent integrations
- More robust semantic retrieval and ranking
- Optional hosted sync backends beyond Google Drive
- Non-interactive JSON-first automation flows

See [docs/roadmap.md](/home/mistral/cogmem/docs/roadmap.md).

## Limitations

- Google Drive sync is file-manifest based and not intended for concurrent high-volume collaboration
- Cognee integration is best-effort and optional
- Windows path behavior is not fully hardened in v0.1.0

## Security Notes

- Only files under the project memory folder are synced
- `.env`, secrets, and arbitrary repository files are never uploaded by default
- OAuth tokens are stored in the user config directory
- `.amhignore` can exclude generated memory artifacts from sync planning
