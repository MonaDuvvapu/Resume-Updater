from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Callable

from .config import CONFIG_DIR, CONFIG_EXAMPLE_FILE, CONFIG_FILE, ROOT, reset_config_cache

DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
GENERATED_DIR = ROOT / "generated"
CANONICAL_TEMPLATE = DATA_DIR / "canonical_store.template.json"
CANONICAL_STORE = DATA_DIR / "canonical_store.json"
PromptFn = Callable[[str], str]

SOURCE_BOOTSTRAP = (
    ("codex", "Codex", "codex_history", "~/.codex/sessions"),
    ("copilot", "GitHub Copilot", "copilot_workspace_storage", "~/Library/Application Support/Code/User/workspaceStorage"),
    ("cursor", "Cursor", "cursor_history", "~/.cursor/projects"),
    ("claude_code", "Claude Code", "claude_code_history", "~/.claude/projects"),
)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def _save_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _resolve_user_path(value: str) -> Path:
    return Path(os.path.expanduser(value)).resolve()


def _prompt_with_default(prompt_fn: PromptFn, message: str, default: str) -> str:
    response = prompt_fn(f"{message} [{default}]: ").strip()
    return response or default


def _prompt_yes_no(prompt_fn: PromptFn, message: str, default: bool) -> bool:
    suffix = "Y/n" if default else "y/N"
    response = prompt_fn(f"{message} [{suffix}]: ").strip().lower()
    if not response:
        return default
    if response in {"y", "yes"}:
        return True
    if response in {"n", "no"}:
        return False
    return default


def _build_config_from_template(
    prompt_fn: PromptFn,
    *,
    existing_config: dict | None = None,
) -> tuple[dict, list[str]]:
    config = existing_config or _load_json(CONFIG_EXAMPLE_FILE)
    changes: list[str] = []
    paths = config.setdefault("paths", {})
    sources = config.setdefault("sources", {})

    default_output = str(paths.get("output_dir", "generated"))
    output_dir = _prompt_with_default(prompt_fn, "Output folder for generated files", default_output)
    paths["output_dir"] = output_dir
    changes.append(f"Configured output_dir as {output_dir}.")

    enabled: list[str] = []
    for source_name, label, path_key, default_path in SOURCE_BOOTSTRAP:
        configured_value = str(paths.get(path_key, default_path))
        resolved = _resolve_user_path(configured_value)
        detected = resolved.exists()
        if detected:
            enable_default = True
            detected_message = f"Found {label} history at {resolved}"
        else:
            enable_default = False
            detected_message = f"Did not find {label} history at {resolved}"
        print(detected_message)
        should_enable = _prompt_yes_no(prompt_fn, f"Enable {label} as a scanned source?", enable_default)
        if not should_enable:
            continue
        selected_path = _prompt_with_default(prompt_fn, f"Path for {label} history", configured_value)
        paths[path_key] = selected_path
        enabled.append(source_name)
        changes.append(f"Enabled {label} using {selected_path}.")

    sources["enabled"] = enabled
    return config, changes


def initialize_local_workspace(
    *,
    interactive: bool = False,
    reconfigure: bool = False,
    prompt_fn: PromptFn = input,
) -> list[str]:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    changes: list[str] = []

    if not CONFIG_FILE.exists():
        if interactive:
            config_payload, config_changes = _build_config_from_template(prompt_fn)
            _save_json(CONFIG_FILE, config_payload)
            changes.append(f"Created {CONFIG_FILE} from interactive setup.")
            changes.extend(config_changes)
        else:
            shutil.copyfile(CONFIG_EXAMPLE_FILE, CONFIG_FILE)
            changes.append(f"Created {CONFIG_FILE} from config.example.json.")
    elif interactive and reconfigure:
        config_payload = _load_json(CONFIG_FILE)
        config_payload, config_changes = _build_config_from_template(prompt_fn, existing_config=config_payload)
        _save_json(CONFIG_FILE, config_payload)
        changes.append(f"Updated {CONFIG_FILE} from interactive setup.")
        changes.extend(config_changes)

    if not CANONICAL_STORE.exists():
        shutil.copyfile(CANONICAL_TEMPLATE, CANONICAL_STORE)
        changes.append(f"Created {CANONICAL_STORE} from canonical_store.template.json.")

    for directory in (GENERATED_DIR, DOCS_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    if not changes:
        changes.append("Local workspace already initialized.")
    reset_config_cache()
    return changes
