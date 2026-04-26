from __future__ import annotations

import json
import os
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
CONFIG_FILE = CONFIG_DIR / "config.json"
CONFIG_EXAMPLE_FILE = CONFIG_DIR / "config.example.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "paths": {
        "codex_history": "~/.codex/sessions",
        "copilot_workspace_storage": "~/Library/Application Support/Code/User/workspaceStorage",
        "output_dir": "generated",
        "launch_agents_dir": "~/Library/LaunchAgents",
    },
    "launch_agent": {
        "label": "com.sduvvapu.resume-pointers.daily",
        "run_at_load": True,
        "schedule": {
            "hour": 8,
            "minute": 0,
        },
    },
    "sources": {
        "enabled": ["codex", "copilot"],
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _resolve_config_path(path: Path | None = None) -> Path:
    if path is not None:
        return path
    env_path = os.environ.get("RESUME_POINTERS_CONFIG")
    if env_path:
        resolved = Path(os.path.expanduser(env_path))
        if resolved.exists():
            return resolved
        sibling_example = resolved.with_name("config.example.json")
        if sibling_example.exists():
            return sibling_example
        return resolved
    if CONFIG_FILE.exists():
        return CONFIG_FILE
    if CONFIG_EXAMPLE_FILE.exists():
        return CONFIG_EXAMPLE_FILE
    return CONFIG_FILE


def _validate_config(config: dict[str, Any]) -> None:
    if not isinstance(config.get("paths"), dict):
        raise ValueError("config.paths must be an object")
    if not isinstance(config.get("launch_agent"), dict):
        raise ValueError("config.launch_agent must be an object")
    if not isinstance(config.get("sources"), dict):
        raise ValueError("config.sources must be an object")
    enabled = config["sources"].get("enabled")
    if not isinstance(enabled, list) or not all(isinstance(item, str) for item in enabled):
        raise ValueError("config.sources.enabled must be a list of strings")


@lru_cache(maxsize=1)
def load_config() -> dict[str, Any]:
    path = _resolve_config_path()
    raw = json.loads(path.read_text())
    config = _deep_merge(DEFAULT_CONFIG, raw)
    _validate_config(config)
    return config


def reset_config_cache() -> None:
    load_config.cache_clear()


def get_path_setting(name: str) -> Path:
    raw = load_config()["paths"][name]
    path = Path(os.path.expanduser(raw))
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def get_optional_path_setting(name: str) -> Path | None:
    raw = load_config()["paths"].get(name)
    if not raw:
        return None
    path = Path(os.path.expanduser(raw))
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def get_launch_agent_setting(name: str) -> Any:
    return load_config()["launch_agent"][name]


def source_enabled(name: str) -> bool:
    enabled = {item.lower() for item in load_config()["sources"]["enabled"]}
    return name.lower() in enabled


def list_enabled_sources() -> list[str]:
    return [str(item).lower() for item in load_config()["sources"]["enabled"]]
