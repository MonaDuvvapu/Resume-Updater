from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .copilot import _latest_event_timestamp, _mtime_timestamp, _sanitize_summary, infer_project_from_file_path
from .copilot import _is_newer_timestamp, _path_modified_after
from .paths import CODEX_HISTORY_DIR


def discover_codex_sessions(
    base_dir: Path = CODEX_HISTORY_DIR,
    *,
    since_timestamp: str | None = None,
) -> list[Path]:
    if not base_dir.exists():
        return []
    return sorted(path for path in base_dir.rglob("*.jsonl") if _path_modified_after(path, since_timestamp))


def _load_session(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def _extract_user_messages(events: list[dict[str, Any]]) -> list[str]:
    messages: list[str] = []
    for event in events:
        event_type = event.get("type")
        if event_type == "response_item":
            payload = event.get("payload", {})
            if payload.get("type") != "message" or payload.get("role") != "user":
                continue
            text = " ".join(
                part.get("text", "") for part in payload.get("content", []) if isinstance(part, dict)
            ).strip()
            if text:
                messages.append(text)
        elif event_type == "event_msg":
            payload = event.get("payload", {})
            if payload.get("type") != "user_message":
                continue
            text = str(payload.get("message", "")).strip()
            if text:
                messages.append(text)
    return messages


def _choose_summary_seed(messages: list[str]) -> str:
    for message in messages:
        stripped = message.strip()
        if not stripped:
            continue
        if stripped.startswith("<environment_context>"):
            continue
        return stripped
    return "Codex activity was recorded for this project."


def scan_codex_sessions(
    base_dir: Path = CODEX_HISTORY_DIR,
    *,
    since_timestamp: str | None = None,
) -> list[dict[str, Any]]:
    activities: list[dict[str, Any]] = []
    for session_path in discover_codex_sessions(base_dir, since_timestamp=since_timestamp):
        events = _load_session(session_path)
        if not events:
            continue

        session_meta = next(
            (event.get("payload", {}) for event in events if event.get("type") == "session_meta"),
            None,
        )
        if not session_meta:
            continue

        cwd = session_meta.get("cwd")
        if not isinstance(cwd, str) or not cwd:
            continue

        inferred = infer_project_from_file_path(cwd)
        if not inferred:
            continue

        project_name, project_path = inferred
        session_start_time = str(session_meta.get("timestamp", ""))
        activity_time = _latest_event_timestamp(events, fallback=session_start_time) or _mtime_timestamp(session_path)
        if not _is_newer_timestamp(activity_time, since_timestamp):
            continue
        messages = _extract_user_messages(events)
        summary = _sanitize_summary(_choose_summary_seed(messages))

        activities.append(
            {
                "project_name": project_name,
                "project_path": project_path,
                "transcript_path": str(session_path),
                "start_time": activity_time,
                "session_start_time": session_start_time,
                "summary": summary,
                "cwd": cwd,
            }
        )
    return activities
