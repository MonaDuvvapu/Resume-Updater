from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .paths import COPILOT_WORKSPACE_STORAGE

MONTH_FOLDER_RE = re.compile(r"^[A-Z][a-z]{2} \d{4}$")


def _parse_timestamp(value: str) -> datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _is_newer_timestamp(candidate: str, since_timestamp: str | None) -> bool:
    if not since_timestamp:
        return True
    candidate_dt = _parse_timestamp(candidate)
    since_dt = _parse_timestamp(since_timestamp)
    if candidate_dt is None:
        return False
    if since_dt is None:
        return True
    return candidate_dt > since_dt


def _path_modified_after(path: Path, since_timestamp: str | None) -> bool:
    if not since_timestamp:
        return True
    since_dt = _parse_timestamp(since_timestamp)
    if since_dt is None:
        return True
    try:
        modified = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    except OSError:
        return False
    return modified > since_dt


def _mtime_timestamp(path: Path) -> str:
    try:
        modified = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    except OSError:
        return ""
    return modified.isoformat().replace("+00:00", "Z")


def _latest_event_timestamp(events: list[dict[str, Any]], fallback: str = "") -> str:
    timestamps: list[str] = []
    if fallback:
        timestamps.append(fallback)
    for event in events:
        top_level = event.get("timestamp")
        if isinstance(top_level, str) and _parse_timestamp(top_level):
            timestamps.append(top_level)
        data = event.get("data")
        if isinstance(data, dict):
            for key in ("timestamp", "startTime", "time", "createdAt", "updatedAt"):
                value = data.get(key)
                if isinstance(value, str) and _parse_timestamp(value):
                    timestamps.append(value)
    if not timestamps:
        return ""
    return max(timestamps, key=lambda value: _parse_timestamp(value) or datetime.min.replace(tzinfo=timezone.utc))


def discover_copilot_transcripts(
    base_dir: Path = COPILOT_WORKSPACE_STORAGE,
    *,
    since_timestamp: str | None = None,
) -> list[Path]:
    if not base_dir.exists():
        return []
    return sorted(
        path
        for path in base_dir.glob("*/GitHub.copilot-chat/transcripts/*.jsonl")
        if _path_modified_after(path, since_timestamp)
    )


def _load_transcript(path: Path) -> list[dict[str, Any]]:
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


def _parse_arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return parsed
    return {}


def _extract_file_paths(events: list[dict[str, Any]]) -> list[str]:
    file_paths: list[str] = []
    for event in events:
        data = event.get("data", {})
        parsed_arguments = _parse_arguments(data.get("arguments"))
        file_path = parsed_arguments.get("filePath")
        if isinstance(file_path, str) and file_path not in file_paths:
            file_paths.append(file_path)
        for tool_request in data.get("toolRequests", []):
            parsed_request = _parse_arguments(tool_request.get("arguments"))
            tool_file_path = parsed_request.get("filePath")
            if isinstance(tool_file_path, str) and tool_file_path not in file_paths:
                file_paths.append(tool_file_path)
    return file_paths


def _extract_messages(events: list[dict[str, Any]], event_type: str) -> list[str]:
    messages: list[str] = []
    for event in events:
        if event.get("type") != event_type:
            continue
        content = event.get("data", {}).get("content")
        if isinstance(content, str) and content.strip():
            messages.append(content.strip())
    return messages


def _sanitize_summary(text: str) -> str:
    single_line = " ".join(text.split())
    if len(single_line) <= 180:
        return single_line
    return single_line[:177].rstrip() + "..."


def _looks_like_shell_output(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    return stripped.startswith("[") or "kubectl " in stripped or "\n" in stripped


def _choose_summary_seed(user_messages: list[str], assistant_messages: list[str]) -> str:
    for message in user_messages:
        if not _looks_like_shell_output(message):
            return message
    for message in assistant_messages:
        if message.strip():
            return message
    for message in user_messages:
        if message.strip():
            return message
    return "GitHub Copilot activity was recorded for this project."


def infer_project_from_file_path(path_str: str) -> tuple[str, str] | None:
    path = Path(path_str)
    if not path.is_absolute():
        return None

    for parent in [path] + list(path.parents):
        if (parent / ".git").exists():
            return parent.name, str(parent)

    parts = path.parts
    if "Projects" in parts:
        index = parts.index("Projects")
        tail = parts[index + 1 :]
        if len(tail) >= 2 and MONTH_FOLDER_RE.match(tail[0]):
            return tail[1], str(Path(*parts[: index + 3]))
        if tail:
            return tail[0], str(Path(*parts[: index + 2]))

    if "Documents" in parts:
        index = parts.index("Documents")
        tail = parts[index + 1 :]
        if tail:
            return tail[0], str(Path(*parts[: index + 2]))

    return None


def scan_copilot_transcripts(
    base_dir: Path = COPILOT_WORKSPACE_STORAGE,
    *,
    since_timestamp: str | None = None,
) -> list[dict[str, Any]]:
    activities: list[dict[str, Any]] = []
    for transcript_path in discover_copilot_transcripts(base_dir, since_timestamp=since_timestamp):
        events = _load_transcript(transcript_path)
        if not events:
            continue
        file_paths = _extract_file_paths(events)
        if not file_paths:
            continue

        user_messages = _extract_messages(events, "user.message")
        assistant_messages = _extract_messages(events, "assistant.message")
        seed_text = _choose_summary_seed(user_messages, assistant_messages)
        summary = _sanitize_summary(seed_text)

        start_time = ""
        for event in events:
            if event.get("type") == "session.start":
                start_time = str(event.get("data", {}).get("startTime", ""))
                break
        if not start_time:
            start_time = str(events[0].get("timestamp", ""))
        activity_time = _latest_event_timestamp(events, fallback=start_time) or _mtime_timestamp(transcript_path)
        if not _is_newer_timestamp(activity_time, since_timestamp):
            continue

        project_map: dict[str, dict[str, Any]] = {}
        for file_path in file_paths:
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
                    "session_start_time": start_time,
                    "summary": summary,
                    "file_paths": [],
                },
            )
            if file_path not in activity["file_paths"]:
                activity["file_paths"].append(file_path)

        activities.extend(project_map.values())
    return activities
