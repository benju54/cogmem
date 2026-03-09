# Architecture

## Layers

`agent-memory-hub` is organized around a small set of service objects:

- `RegistryService`: CRUD access to the local project registry and active project state
- `MemoryService`: canonical memory artifact creation, note ingestion, decisions, summaries, and repo maps
- `SyncService`: manifest generation, sync planning, conflict detection, and file transfer orchestration
- `GoogleDriveService`: isolated Google Drive API access behind a narrow interface
- `BootstrapService`: startup orchestration and session bootstrap generation

## Data Model

Every project has:

- a registry record in SQLite
- a memory folder under the app data root
- a manifest describing tracked files, checksums, and sync metadata

The registry can be exported to JSON for remote sync. Project memory is isolated by slug to avoid cross-project contamination.

## Sync Strategy

Sync planning compares local and remote manifests:

- local-only files become upload candidates
- remote-only files become download candidates
- differing checksums resolve by modification time
- if both sides changed, the remote file is written as a local conflict copy

No file outside the managed memory root is considered eligible for sync.

## Extensibility

Adapters generate bootstrap files for target agents without coupling the core to any single runtime. Future integrations can add richer transport or context APIs while reusing the registry, memory, and sync layers.

