from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .copilot import _is_newer_timestamp, _latest_event_timestamp, _mtime_timestamp, _path_modified_after, _sanitize_summary, infer_project_from_file_path


def discover_cursor_transcripts(base_dir: Path, *, since_timestamp: str | None = None) -> list[Path]:
    if not base_dir.exists():
        return []
    return sorted(
        path
        for path in base_dir.glob("*/agent-transcripts/*/*.jsonl")
        if _path_modified_after(path, since_timestamp)
    )


def _load_transcript(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    try:
        raw_lines = path.read_text().splitlines()
    except OSError:
        return events
    for line in raw_lines:
        line = line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            events.append(parsed)
    return events


def _extract_tool_paths(content: list[dict[str, Any]]) -> list[str]:
    file_paths: list[str] = []
    for item in content:
        if not isinstance(item, dict):
            continue
        if item.get("type") != "tool_use":
            continue
        raw_input = item.get("input")
        if not isinstance(raw_input, dict):
            continue
        for key in ("path", "target_directory", "cwd", "workspace", "root"):
            value = raw_input.get(key)
            if isinstance(value, str) and value.startswith("/") and value not in file_paths:
                file_paths.append(value)
    return file_paths


def _extract_file_paths(events: list[dict[str, Any]]) -> list[str]:
    file_paths: list[str] = []
    for event in events:
        message = event.get("message")
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for path in _extract_tool_paths(content):
            if path not in file_paths:
                file_paths.append(path)
    return file_paths


def _extract_role_messages(events: list[dict[str, Any]], role: str) -> list[str]:
    messages: list[str] = []
    for event in events:
        if event.get("role") != role:
            continue
        message = event.get("message")
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for item in content:
            if not isinstance(item, dict):
                continue
            if item.get("type") != "text":
                continue
            text = item.get("text")
            if isinstance(text, str) and text.strip():
                messages.append(text.strip())
    return messages


def _is_cursor_internal_path(path_str: str) -> bool:
    normalized = path_str.lower()
    return "/.cursor/" in normalized or "/library/application support/cursor/" in normalized


def _filter_workspace_paths(file_paths: list[str]) -> list[str]:
    preferred = [path for path in file_paths if not _is_cursor_internal_path(path)]
    return preferred or file_paths


def _choose_summary_seed(user_messages: list[str], assistant_messages: list[str]) -> str:
    for message in user_messages:
        clean = " ".join(message.split())
        if clean:
            return clean
    for message in assistant_messages:
        clean = " ".join(message.split())
        if clean and clean != "[REDACTED]":
            return clean
    return "Cursor activity was recorded for this project."


def _workspace_identifier_from_transcript_path(path: Path) -> str | None:
    parts = path.parts
    if "projects" not in parts:
        return None
    index = parts.index("projects")
    if len(parts) <= index + 1:
        return None
    return parts[index + 1]


def _infer_workspace_fallback(path: Path) -> tuple[str, str] | None:
    workspace_id = _workspace_identifier_from_transcript_path(path)
    if not workspace_id:
        return None
    project_root = path.parents[2]
    return workspace_id, str(project_root)


def scan_cursor_transcripts(base_dir: Path, *, since_timestamp: str | None = None) -> list[dict[str, Any]]:
    activities: list[dict[str, Any]] = []
    for transcript_path in discover_cursor_transcripts(base_dir, since_timestamp=since_timestamp):
        events = _load_transcript(transcript_path)
        if not events:
            continue

        file_paths = _filter_workspace_paths(_extract_file_paths(events))
        if not file_paths:
            fallback = _infer_workspace_fallback(transcript_path)
            if not fallback:
                continue
            project_name, project_path = fallback
            file_paths = [project_path]
        else:
            project_name = ""
            project_path = ""

        user_messages = _extract_role_messages(events, "user")
        assistant_messages = _extract_role_messages(events, "assistant")

        seed_text = _choose_summary_seed(user_messages, assistant_messages)
        summary = _sanitize_summary(seed_text)
        activity_time = _latest_event_timestamp(events) or _mtime_timestamp(transcript_path)
        if not _is_newer_timestamp(activity_time, since_timestamp):
            continue

        project_map: dict[str, dict[str, Any]] = {}
        for file_path in file_paths:
            if _is_cursor_internal_path(file_path):
                inferred = _infer_workspace_fallback(transcript_path)
            else:
                inferred = infer_project_from_file_path(file_path)
            if inferred is None:
                inferred = _infer_workspace_fallback(transcript_path)
            if inferred is None:
                continue
            project_name, project_path = inferred
            activity = project_map.setdefault(
                project_path.lower(),
                {
                    "project_name": project_name,
                    "project_path": project_path,
                    "transcript_path": str(transcript_path),
                    "start_time": activity_time,
                    "summary": summary,
                    "file_paths": [],
                },
            )
            if file_path not in activity["file_paths"]:
                activity["file_paths"].append(file_path)

        activities.extend(project_map.values())
    return activities
