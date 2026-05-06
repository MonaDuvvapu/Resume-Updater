from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .cursor import scan_cursor_transcripts
from .codex import scan_codex_sessions
from .config import get_optional_path_setting, list_enabled_sources
from .copilot import scan_copilot_transcripts
from .generic_source import scan_generic_transcripts


@dataclass(frozen=True)
class SourceSpec:
    name: str
    label: str
    adapter: str
    path_setting: str
    base_dir: Path | None
    metadata_note: str
    summary_template: str
    checkpoint_note: str
    metadata_source_suffix: str | None = None


def _humanize_source_name(name: str) -> str:
    return name.replace("_", " ").replace("-", " ").title()


BUILTIN_SOURCES: dict[str, dict[str, str | None]] = {
    "codex": {
        "label": "Codex",
        "adapter": "codex",
        "path_setting": "codex_history",
        "metadata_note": "Codex session activity can be imported from local Codex session JSONL files.",
        "summary_template": "{project_name} includes work that was discussed or explored through Codex sessions.",
        "checkpoint_note": "Only session files newer than the last imported Codex timestamp are scanned.",
        "metadata_source_suffix": None,
    },
    "copilot": {
        "label": "GitHub Copilot",
        "adapter": "copilot",
        "path_setting": "copilot_workspace_storage",
        "metadata_note": "GitHub Copilot transcript activity can be imported from local VS Code workspaceStorage JSONL files.",
        "summary_template": "{project_name} includes work that was discussed or explored through GitHub Copilot sessions.",
        "checkpoint_note": "Only transcripts newer than the last imported Copilot timestamp are scanned.",
        "metadata_source_suffix": " and GitHub Copilot transcript history",
    },
    "cursor": {
        "label": "Cursor",
        "adapter": "cursor",
        "path_setting": "cursor_history",
        "metadata_note": "Cursor transcript activity can be imported from local Cursor agent transcript JSONL files.",
        "summary_template": "{project_name} includes work that was discussed or explored through Cursor sessions.",
        "checkpoint_note": "Only transcript files newer than the last imported Cursor timestamp are scanned.",
        "metadata_source_suffix": " and Cursor transcript history",
    },
    "claude_code": {
        "label": "Claude Code",
        "adapter": "generic",
        "path_setting": "claude_code_history",
        "metadata_note": "Claude Code transcript activity can be imported from local JSON or JSONL history files when readable on disk.",
        "summary_template": "{project_name} includes work that was discussed or explored through Claude Code sessions.",
        "checkpoint_note": "Only transcript files newer than the last imported Claude Code timestamp are scanned.",
        "metadata_source_suffix": " and Claude Code transcript history",
    },
}


def build_source_spec(name: str) -> SourceSpec:
    key = name.lower()
    raw = BUILTIN_SOURCES.get(key)
    if raw is None:
        label = _humanize_source_name(key)
        path_setting = f"{key}_history"
        raw = {
            "label": label,
            "adapter": "generic",
            "path_setting": path_setting,
            "metadata_note": f"{label} activity can be imported from local JSON or JSONL history files when readable on disk.",
            "summary_template": f"{{project_name}} includes work that was discussed or explored through {label} sessions.",
            "checkpoint_note": f"Only transcript files newer than the last imported {label} timestamp are scanned.",
            "metadata_source_suffix": f" and {label} transcript history",
        }

    path_setting = str(raw["path_setting"])
    return SourceSpec(
        name=key,
        label=str(raw["label"]),
        adapter=str(raw["adapter"]),
        path_setting=path_setting,
        base_dir=get_optional_path_setting(path_setting),
        metadata_note=str(raw["metadata_note"]),
        summary_template=str(raw["summary_template"]),
        checkpoint_note=str(raw["checkpoint_note"]),
        metadata_source_suffix=str(raw["metadata_source_suffix"]) if raw["metadata_source_suffix"] else None,
    )


def iter_enabled_sources() -> list[SourceSpec]:
    return [build_source_spec(name) for name in list_enabled_sources()]


def scan_source_activities(spec: SourceSpec, *, since_timestamp: str | None = None) -> list[dict[str, object]]:
    if spec.base_dir is None:
        return []
    if spec.adapter == "codex":
        return scan_codex_sessions(spec.base_dir, since_timestamp=since_timestamp)
    if spec.adapter == "copilot":
        return scan_copilot_transcripts(spec.base_dir, since_timestamp=since_timestamp)
    if spec.adapter == "cursor":
        return scan_cursor_transcripts(spec.base_dir, since_timestamp=since_timestamp)
    return scan_generic_transcripts(spec.base_dir, since_timestamp=since_timestamp)
