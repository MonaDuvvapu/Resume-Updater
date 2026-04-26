from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable

from .canonical import (
    get_project,
    get_skill,
    list_automation_runs,
    list_projects,
    list_skills,
    list_source_checkpoints,
    load_canonical_store,
    search_evidence,
    search_resume_bullets,
)
from .config import load_config
from .paths import CANONICAL_STORE
from .sources import build_source_spec

JSONRPC_VERSION = "2.0"
MCP_PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "resume-pointers"
SERVER_VERSION = "0.1.0"


def _json_text(payload: Any) -> str:
    return json.dumps(payload, indent=2, sort_keys=True)


def _text_result(payload: Any) -> dict[str, Any]:
    return {
        "content": [
            {
                "type": "text",
                "text": _json_text(payload),
            }
        ]
    }


def _load_store(store_path: Path) -> dict[str, Any]:
    return load_canonical_store(store_path)


def _tool_list_projects(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    store = _load_store(store_path)
    query = str(arguments.get("query", "")).lower().strip()
    limit = int(arguments.get("limit", 50))
    projects = list_projects(store)
    if query:
        projects = [
            item
            for item in projects
            if query in " ".join([item["name"], item["path"], item["summary"]]).lower()
        ]
    return _text_result(projects[:limit])


def _tool_get_project(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    name = str(arguments.get("name", "")).strip()
    if not name:
        return {"isError": True, **_text_result({"error": "name is required"})}
    store = _load_store(store_path)
    project = get_project(store, name)
    if not project:
        return {"isError": True, **_text_result({"error": f"Project not found: {name}"})}
    return _text_result(project)


def _tool_search_bullets(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    store = _load_store(store_path)
    limit = int(arguments.get("limit", 10))
    results = search_resume_bullets(
        store,
        query=arguments.get("query"),
        role=arguments.get("role"),
        rank=arguments.get("rank"),
        project=arguments.get("project"),
    )
    return _text_result(results[:limit])


def _tool_list_skills(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    store = _load_store(store_path)
    query = str(arguments.get("query", "")).lower().strip()
    limit = int(arguments.get("limit", 50))
    skills = list_skills(store)
    if query:
        filtered: list[dict[str, Any]] = []
        for skill in skills:
            haystack = " ".join(
                [skill["name"], skill["summary"], json.dumps(skill["categories"], sort_keys=True)]
            ).lower()
            if query in haystack:
                filtered.append(skill)
        skills = filtered
    return _text_result(skills[:limit])


def _tool_get_skill(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    name = str(arguments.get("name", "")).strip()
    if not name:
        return {"isError": True, **_text_result({"error": "name is required"})}
    store = _load_store(store_path)
    skill = get_skill(store, name)
    if not skill:
        return {"isError": True, **_text_result({"error": f"Skill not found: {name}"})}
    return _text_result(skill)


def _tool_list_checkpoints(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    store = _load_store(store_path)
    return _text_result(list_source_checkpoints(store))


def _tool_list_runs(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    store = _load_store(store_path)
    limit = int(arguments.get("limit", 20))
    runs = list_automation_runs(store)
    return _text_result(runs[-limit:])


def _tool_search_evidence(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    store = _load_store(store_path)
    limit = int(arguments.get("limit", 20))
    matches = search_evidence(
        store,
        query=arguments.get("query"),
        project=arguments.get("project"),
        limit=limit,
    )
    return _text_result(matches)


def _tool_show_source_paths(arguments: dict[str, Any], store_path: Path) -> dict[str, Any]:
    del store_path
    config = load_config()
    enabled = [str(item).lower() for item in config["sources"]["enabled"]]
    items: list[dict[str, Any]] = []
    for source_name in sorted(enabled):
        spec = build_source_spec(source_name)
        base_dir = spec.base_dir
        items.append(
            {
                "name": spec.name,
                "label": spec.label,
                "adapter": spec.adapter,
                "path_setting": spec.path_setting,
                "path": str(base_dir) if base_dir else "",
                "exists": bool(base_dir and base_dir.exists()),
            }
        )
    return _text_result(items)


TOOL_HANDLERS: dict[str, Callable[[dict[str, Any], Path], dict[str, Any]]] = {
    "list_projects": _tool_list_projects,
    "get_project": _tool_get_project,
    "search_bullets": _tool_search_bullets,
    "list_skills": _tool_list_skills,
    "get_skill": _tool_get_skill,
    "list_checkpoints": _tool_list_checkpoints,
    "list_runs": _tool_list_runs,
    "search_evidence": _tool_search_evidence,
    "show_source_paths": _tool_show_source_paths,
}


TOOL_DEFINITIONS = [
    {
        "name": "list_projects",
        "description": "List tracked projects from the canonical store, optionally filtered by text query.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 50},
            },
        },
    },
    {
        "name": "get_project",
        "description": "Get the full tracked project record by name.",
        "inputSchema": {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}},
        },
    },
    {
        "name": "search_bullets",
        "description": "Search resume bullets by text, role, rank, or project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "role": {"type": "string"},
                "rank": {"type": "string"},
                "project": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
        },
    },
    {
        "name": "list_skills",
        "description": "List tracked skills, optionally filtered by text query.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 50},
            },
        },
    },
    {
        "name": "get_skill",
        "description": "Get the full tracked skill record by name.",
        "inputSchema": {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}},
        },
    },
    {
        "name": "list_checkpoints",
        "description": "List source checkpoints used for incremental imports.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "list_runs",
        "description": "List recent automation runs from the logbook.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 20}},
        },
    },
    {
        "name": "search_evidence",
        "description": "Search evidence attached to projects and resume bullets.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "project": {"type": "string"},
                "limit": {"type": "integer", "default": 20},
            },
        },
    },
    {
        "name": "show_source_paths",
        "description": "Show enabled source paths and adapter types from config/config.json.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _success_response(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "result": result}


def _error_response(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": JSONRPC_VERSION,
        "id": request_id,
        "error": {
            "code": code,
            "message": message,
        },
    }


def handle_request(request: dict[str, Any], store_path: Path = CANONICAL_STORE) -> dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")
    params = request.get("params", {}) or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        result = {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {
                "tools": {
                    "listChanged": False,
                }
            },
            "serverInfo": {
                "name": SERVER_NAME,
                "version": SERVER_VERSION,
            },
            "instructions": "Read-only MCP server for the Resume Pointers canonical store.",
        }
        return _success_response(request_id, result)

    if method == "ping":
        return _success_response(request_id, {})

    if method == "tools/list":
        return _success_response(request_id, {"tools": TOOL_DEFINITIONS})

    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {}) or {}
        handler = TOOL_HANDLERS.get(str(tool_name))
        if handler is None:
            return _error_response(request_id, -32601, f"Unknown tool: {tool_name}")
        try:
            result = handler(arguments, store_path)
        except Exception as exc:
            return _error_response(request_id, -32000, str(exc))
        return _success_response(request_id, result)

    return _error_response(request_id, -32601, f"Method not found: {method}")


def _read_message(input_stream: Any) -> dict[str, Any] | None:
    content_length: int | None = None
    while True:
        line = input_stream.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        header = line.decode("utf-8").strip()
        if header.lower().startswith("content-length:"):
            content_length = int(header.split(":", 1)[1].strip())

    if content_length is None:
        raise ValueError("Missing Content-Length header")

    body = input_stream.read(content_length)
    if not body:
        return None
    return json.loads(body.decode("utf-8"))


def _write_message(output_stream: Any, payload: dict[str, Any]) -> None:
    encoded = json.dumps(payload).encode("utf-8")
    output_stream.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("utf-8"))
    output_stream.write(encoded)
    output_stream.flush()


def serve(store_path: Path = CANONICAL_STORE) -> int:
    input_stream = sys.stdin.buffer
    output_stream = sys.stdout.buffer

    while True:
        request = _read_message(input_stream)
        if request is None:
            return 0
        response = handle_request(request, store_path)
        if response is not None:
            _write_message(output_stream, response)


def main(argv: list[str] | None = None) -> int:
    del argv
    return serve()
