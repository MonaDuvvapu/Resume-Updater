# Architecture

## Layout

- `config/`
  - Publishable configuration scaffolding and local machine config.
  - `config.example.json` is committed.
  - `config.json` is local-only.
- `data/`
  - Publishable canonical template plus local canonical data store.
  - `canonical_store.template.json` is committed.
  - `canonical_store.json` is local-only.
- `generated/json/`
  - Derived compatibility views.
- `generated/docx/`
  - Rendered Word documents.
- `src/resume_pointers/`
  - Application logic for syncing views, rendering documents, and canonical augmentation.
- `scripts/`
  - Thin entrypoints for local runs and automation.

## Source Of Truth

`data/canonical_store.json` is authoritative for a local workspace.

`data/canonical_store.template.json` is the tracked starting point for new clones.

Everything else is generated from it.

## Initialization Flow

1. `scripts/init_project.py` creates missing local files from committed templates.
2. `config/config.json` drives source paths, enabled sources, output locations, and launch-agent settings.
3. `data/canonical_store.json` accumulates imported work history, checkpoints, and generated resume/project/skills memory.

`./start.sh` wraps this initialization flow for new clones.

## Build Flow

1. Update canonical data.
2. Sync derived JSON views.
3. Render all `.docx` outputs.

The `scripts/build_outputs.py` entrypoint runs that full sequence.

## Import Flow

1. Read enabled sources from `config/config.json`.
2. Resolve the adapter for each source.
3. Read the source checkpoint from `data/canonical_store.json`.
4. Scan only newer candidate files.
5. Normalize activity into project evidence.
6. Advance the checkpoint after a successful import.

This keeps the automation incremental instead of rescanning full history every morning.

## Access Layers

- CLI:
  - operational and maintenance entrypoints
- Daily runner:
  - local scheduled automation
- MCP server:
  - read-only query surface over the canonical store

All three layers are intentionally thin over the same canonical helpers.
