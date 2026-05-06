# Resume Pointers

Resume Pointers is a local career-memory system for AI-assisted development work. It imports transcript history from tools like Codex and GitHub Copilot, normalizes that work into one canonical store, and generates resume bullets, project notes, skills maps, and an automation logbook from the same data.

The project is designed to be:
- config-driven
- clone-safe
- locally automated
- easy to extend with new source adapters

## Quick Start

macOS / Linux:

```bash
git clone <your-repo-url>
cd resume-pointers
./start.sh
```

Windows PowerShell:

```powershell
git clone <your-repo-url>
cd resume-pointers
.\start.ps1
```

The bootstrap script will:
- create `.venv` if needed
- install or refresh the local Python dependencies into `.venv`
- walk first-time users through an interactive setup for:
  - the generated output folder
  - which local coding assistants to scan
  - the local history path for each enabled source
- create `config/config.json` if needed
- create `data/canonical_store.json` from `data/canonical_store.template.json` if needed
- validate the canonical store
- build the derived JSON views and Word documents

After that, you can still edit `config/config.json` by hand, or rerun:

```bash
python scripts/init_project.py --interactive --reconfigure
```

## Layout

- `config/`
  - User-editable project configuration.
  - Main file: `config/config.json`
  - Example template: `config/config.example.json`

- `data/`
  - Canonical source of truth.
  - Main file: `data/canonical_store.json`

- `generated/json/`
  - Derived compatibility views:
  - `resume_pointers_source.json`
  - `project_details_source.json`
  - `skills_topics_source.json`
  - `automation_log_source.json`

- `generated/docx/`
  - Rendered Word documents:
  - `codex_project_resume_pointers.docx`
  - `codex_project_details.docx`
  - `codex_skills_topics.docx`
  - `codex_automation_logbook.docx`

- `src/resume_pointers/`
  - Application logic for syncing views, rendering documents, augmentation, and build flow.

- `scripts/`
  - Thin entrypoints for local runs and automation.

- `docs/`
  - Project documentation.

## Local Files

These files are intentionally local and should stay out of git:
- `config/config.json`
- `data/canonical_store.json`
- `generated/`
- `.local/`

Tracked templates:
- `config/config.example.json`
- `data/canonical_store.template.json`

## Workflow

1. Run `./start.sh` and pick an output folder plus the local source paths you want scanned
   On Windows, use `.\start.ps1`.
2. Import or maintain your local `data/canonical_store.json`
3. Run `python scripts/build_outputs.py`
4. Review the generated files under `generated/`

For new AI coding tools, the intended setup is config-driven:

```json
{
  "paths": {
    "cursor_history": "~/.cursor/projects",
    "claude_code_history": "~/.claude/projects"
  },
  "sources": {
    "enabled": ["codex", "copilot", "cursor", "claude_code"]
  }
}
```

If the enabled source is a built-in source name such as `cursor` or `claude_code`, the daily runner will automatically use the matching adapter. If the source name is unknown but you provide a `<source_name>_history` path, the project will fall back to the generic JSON/JSONL transcript adapter.

## Operating Model

- Treat `data/canonical_store.json` as authoritative.
- Treat `config/config.json` as the place for machine-specific paths and enabled sources.
- Treat everything under `generated/` as derived output and therefore gitignored.
- Treat the template files as publishable scaffolding, not your live personal data.
- Prefer updating canonical data and rebuilding instead of editing generated files by hand.

## Useful Commands

```bash
./start.sh
python scripts/init_project.py
python scripts/init_project.py --interactive --reconfigure
python scripts/build_outputs.py
python scripts/augment_canonical_store.py
python scripts/cli.py validate
python scripts/cli.py summary
python scripts/cli.py show-source-paths
python scripts/cli.py scan-source cursor --use-checkpoint
python scripts/cli.py import-source claude_code
python scripts/cli.py list-projects
python scripts/cli.py list-skills
python scripts/cli.py show-project gpfslim
python scripts/cli.py show-skill "OAuth and OIDC"
python scripts/cli.py search-bullets gpfs --role "Systems Engineer"
python scripts/cli.py list-runs
python scripts/cli.py list-checkpoints
python scripts/cli.py add-run 2026-04-20 success "Rebuilt documents" --change "Imported Copilot activity"
python scripts/cli.py add-bullet "Systems Engineer" strongest gpfslim "/abs/path/to/gpfslim" "Designed a shared GPFS service pattern for HPC applications."
python scripts/cli.py add-project-note gpfslim "/abs/path/to/gpfslim" architecture_notes "FastAPI service wraps GPFS REST operations for Kubernetes consumers."
python scripts/cli.py add-skill-topic GPFS fundamentals "policy language"
python scripts/cli.py scan-codex --use-checkpoint
python scripts/cli.py import-codex
python scripts/cli.py scan-copilot --use-checkpoint
python scripts/cli.py import-copilot
python scripts/cli.py --help
python scripts/cli.py import-codex --help
python scripts/mcp_server.py
python scripts/run_daily_if_needed.py
python scripts/install_launch_agent.py
python scripts/mcp_server.py
resume-pointers --help
make validate
make build
make test
make run-daily
make install-launch-agent
python3 -m unittest discover -s tests
```

## Validation And Tests

- `src/resume_pointers/schema.py`
  - Typed schema definitions and runtime validation for `data/canonical_store.json`.
- `src/resume_pointers/config.py`
  - Loads `config/config.json`, resolves `~` and repo-relative paths, and exposes enabled-source settings.
- `tests/`
  - Basic validation and CLI smoke tests.

The build path validates the canonical store before generating outputs.

## Schema-Aware Helpers

- `src/resume_pointers/canonical.py`
  - Central helpers for loading, validating, saving, querying, and safely updating the canonical store.
  - Includes write-oriented helpers for automation runs, resume bullets, project notes, and skill topics.
  - This is the preferred layer to build future automation updates and CLI features on top of.

## Source Adapters

- `src/resume_pointers/copilot.py`
  - Discovers local GitHub Copilot Chat transcript JSONL files under VS Code `workspaceStorage`.
  - Infers touched projects from absolute file paths inside tool calls.
  - Supports `scan-copilot` for inspection and `import-copilot` for adding Copilot-backed project evidence into the canonical store.

- `src/resume_pointers/cursor.py`
  - Discovers local Cursor agent transcript JSONL files under `~/.cursor/projects`.
  - Prefers real workspace file paths and falls back to the Cursor workspace identifier when only internal paths are present.
  - Supports `scan-source cursor` and `import-source cursor`.

- `src/resume_pointers/generic_source.py`
  - Scans generic JSON and JSONL transcript files for timestamps, project paths, and message content.
  - This is the fallback path used for generic configured sources such as `claude_code`, and for any future enabled source that follows the `<source_name>_history` config convention.

## Codex Support

- `src/resume_pointers/codex.py`
  - Discovers local Codex session JSONL files under the configured Codex sessions path.
  - Uses session `cwd`, timestamps, and user prompts to infer project activity.
  - Supports `scan-codex` for inspection and `import-codex` for adding Codex-backed project evidence into the canonical store.

Imported Codex and Copilot activity currently lands in project details and evidence first. That keeps the project defensible and lets you review the work before turning it into resume bullets.

Both source importers now maintain per-source checkpoints inside `data/canonical_store.json`. The daily runner and CLI import commands use those checkpoints by default so they only scan candidate files newer than the last imported timestamp for each source.

The startup-safe daily runner is registry-driven now. It reads the enabled source list from `config/config.json`, resolves a built-in adapter or the generic fallback, and then imports those sources without further code changes.

The CLI is registry-driven too:
- `scan-source <name>` inspects any configured source
- `import-source <name>` imports any configured source
- `scan-codex`, `scan-copilot`, `import-codex`, and `import-copilot` remain as compatibility aliases

## MCP Server

- `src/resume_pointers/mcp_server.py`
  - Read-only stdio MCP server over the canonical store.
  - Keeps the MCP layer thin by reusing canonical helpers instead of duplicating store logic.
  - Exposes tools for projects, skills, bullets, checkpoints, runs, evidence, and configured source paths.

- `scripts/mcp_server.py`
  - Thin launcher for local MCP use.

Useful command:

```bash
python3 scripts/mcp_server.py
```

Initial tool surface:
- `list_projects`
- `get_project`
- `search_bullets`
- `list_skills`
- `get_skill`
- `list_checkpoints`
- `list_runs`
- `search_evidence`
- `show_source_paths`

## Startup-Safe Daily Run

- `scripts/run_daily_if_needed.py`
  - Runs once per day, using the automation log as the daily guard.
  - Imports local activity from each enabled source, advances source checkpoints, records a run entry, and rebuilds derived outputs.
  - If it already ran today, it exits cleanly without rewriting the store again.

- `scripts/install_launch_agent.py`
  - Optional macOS-only helper for local scheduling.
  - Installs a `launchd` agent at `~/Library/LaunchAgents/<label>.plist`
  - Configures `RunAtLoad` so the workflow runs when the laptop is first turned on or you first log in.
  - Also schedules the configured morning run from `config/config.json` for mornings when the laptop is already on.
  - Writes stdout/stderr to `generated/logs/launchd_stdout.log` and `generated/logs/launchd_stderr.log`
  - Pass `--load-now` if you want to try loading the agent into the current login session immediately.

If you are on Windows, treat the `launchd` integration as not applicable. The core import/build workflow is cross-platform; the scheduled startup automation is currently macOS-first.
