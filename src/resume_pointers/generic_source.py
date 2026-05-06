from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .copilot import (
    _extract_messages,
    _latest_event_timestamp,
    _is_newer_timestamp,
    _load_transcript,
    _mtime_timestamp,
    _parse_timestamp,
    _path_modified_after,
    _sanitize_summary,
    infer_project_from_file_path,
)

TRANSCRIPT_SUFFIXES = (".json", ".jsonl")
MESSAGE_KEYS = {
    "content",
    "text",
    "message",
    "prompt",
    "query",
    "input",
    "user_message",
    "usermessage",
}
PATH_HINTS = ("path", "file", "cwd", "workspace", "root", "dir")
TIMESTAMP_HINTS = ("time", "timestamp", "date", "created", "updated")


def discover_generic_transcripts(base_dir: Path, *, since_timestamp: str | None = None) -> list[Path]:
    if not base_dir.exists():
        return []
    return sorted(
        path
        for path in base_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in TRANSCRIPT_SUFFIXES and _path_modified_after(path, since_timestamp)
    )


def _load_generic_payload(path: Path) -> Any:
    if path.suffix.lower() == ".jsonl":
        return _load_transcript(path)
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def _looks_like_absolute_path(value: str) -> bool:
    return value.startswith("/")


def _walk_payload(value: Any, *, key_hint: str | None = None) -> tuple[list[str], list[str], list[str]]:
    timestamps: list[str] = []
    path_candidates: list[str] = []
    messages: list[str] = []

    if isinstance(value, dict):
        for key, item in value.items():
            child_timestamps, child_paths, child_messages = _walk_payload(item, key_hint=str(key).lower())
            timestamps.extend(child_timestamps)
            path_candidates.extend(child_paths)
            messages.extend(child_messages)
        return timestamps, path_candidates, messages

    if isinstance(value, list):
        for item in value:
            child_timestamps, child_paths, child_messages = _walk_payload(item, key_hint=key_hint)
            timestamps.extend(child_timestamps)
            path_candidates.extend(child_paths)
            messages.extend(child_messages)
        return timestamps, path_candidates, messages

    if not isinstance(value, str):
        return timestamps, path_candidates, messages

    stripped = value.strip()
    if not stripped:
        return timestamps, path_candidates, messages

    key = key_hint or ""
    if any(hint in key for hint in TIMESTAMP_HINTS) and _parse_timestamp(stripped):
        timestamps.append(stripped)
    if any(hint in key for hint in PATH_HINTS) and _looks_like_absolute_path(stripped):
        path_candidates.append(stripped)
    if key in MESSAGE_KEYS:
        messages.append(stripped)
    return timestamps, path_candidates, messages


def _choose_summary_seed(messages: list[str]) -> str:
    for message in messages:
        clean = " ".join(message.split())
        if clean and not clean.startswith("{") and len(clean) > 8:
            return clean
    return "Generic transcript activity was recorded for this project."


def scan_generic_transcripts(base_dir: Path, *, since_timestamp: str | None = None) -> list[dict[str, Any]]:
    activities: list[dict[str, Any]] = []
    for transcript_path in discover_generic_transcripts(base_dir, since_timestamp=since_timestamp):
        payload = _load_generic_payload(transcript_path)
        if payload is None:
            continue

        timestamps, path_candidates, messages = _walk_payload(payload)
        if isinstance(payload, list):
            messages.extend(_extract_messages(payload, "user.message"))
            messages.extend(_extract_messages(payload, "assistant.message"))
            activity_time = _latest_event_timestamp(payload)
        else:
            activity_time = ""

        normalized_paths: list[str] = []
        for candidate in path_candidates:
            if candidate not in normalized_paths:
                normalized_paths.append(candidate)
        if not normalized_paths:
            continue

        candidate_times = [timestamp for timestamp in timestamps if _parse_timestamp(timestamp)]
        candidate_times.sort()
        activity_time = activity_time or (candidate_times[-1] if candidate_times else "") or _mtime_timestamp(transcript_path)
        if activity_time and not _is_newer_timestamp(activity_time, since_timestamp):
            continue

        summary = _sanitize_summary(_choose_summary_seed(messages))
        project_map: dict[str, dict[str, Any]] = {}
        for file_path in normalized_paths:
            inferred = infer_project_from_file_path(file_path)
            if not inferred:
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
