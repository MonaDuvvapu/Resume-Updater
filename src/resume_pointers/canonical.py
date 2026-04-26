from __future__ import annotations

from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

from .paths import CANONICAL_STORE
from .schema import CanonicalStore, validate_canonical_store
from .store import load_json, save_json

PROJECT_NOTE_FIELDS = (
    "system_design",
    "architecture_notes",
    "features",
    "operational_runbooks",
    "troubleshooting_patterns",
    "growth_topics",
)

SKILL_CATEGORIES = (
    "fundamentals",
    "operations",
    "troubleshooting",
    "security",
    "integrations",
    "interview_questions",
)

ROLE_RANKS = ("strongest", "supporting", "niche")


def load_canonical_store(path: Path = CANONICAL_STORE) -> CanonicalStore:
    return validate_canonical_store(load_json(path))


def save_canonical_store(payload: dict[str, Any], path: Path = CANONICAL_STORE) -> CanonicalStore:
    validated = validate_canonical_store(payload)
    save_json(path, validated)
    return validated


def clone_canonical_store(payload: CanonicalStore) -> CanonicalStore:
    return deepcopy(payload)


def list_projects(payload: CanonicalStore) -> list[dict[str, Any]]:
    return payload["project_details"]["projects"]


def get_role(payload: CanonicalStore, name: str) -> dict[str, Any] | None:
    for role in payload["resume"]["roles"]:
        if role["name"].lower() == name.lower():
            return role
    return None


def get_project(payload: CanonicalStore, name: str) -> dict[str, Any] | None:
    for project in payload["project_details"]["projects"]:
        if project["name"].lower() == name.lower():
            return project
    return None


def list_skills(payload: CanonicalStore) -> list[dict[str, Any]]:
    return payload["skills_topics"]["skills"]


def get_skill(payload: CanonicalStore, name: str) -> dict[str, Any] | None:
    for skill in payload["skills_topics"]["skills"]:
        if skill["name"].lower() == name.lower():
            return skill
    return None


def flatten_resume_bullets(payload: CanonicalStore) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for role in payload["resume"]["roles"]:
        for rank in ROLE_RANKS:
            for bullet in role.get(rank, []):
                items.append(
                    {
                        "role": role["name"],
                        "rank": rank,
                        **bullet,
                    }
                )
    return items


def search_resume_bullets(
    payload: CanonicalStore,
    *,
    query: str | None = None,
    role: str | None = None,
    rank: str | None = None,
    project: str | None = None,
) -> list[dict[str, Any]]:
    items = flatten_resume_bullets(payload)
    results: list[dict[str, Any]] = []
    query_lower = query.lower() if query else None
    role_lower = role.lower() if role else None
    rank_lower = rank.lower() if rank else None
    project_lower = project.lower() if project else None

    for item in items:
        if role_lower and item["role"].lower() != role_lower:
            continue
        if rank_lower and item["rank"].lower() != rank_lower:
            continue
        if project_lower and item["project"].lower() != project_lower:
            continue
        if query_lower:
            haystack = " ".join(
                [
                    item["role"],
                    item["rank"],
                    item["project"],
                    item["bullet"],
                    " ".join(ev.get("note", "") for ev in item.get("evidence", [])),
                ]
            ).lower()
            if query_lower not in haystack:
                continue
        results.append(item)
    return results


def search_evidence(
    payload: CanonicalStore,
    *,
    query: str | None = None,
    project: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    query_lower = query.lower() if query else None
    project_lower = project.lower() if project else None
    matches: list[dict[str, Any]] = []

    for project_item in payload["project_details"]["projects"]:
        project_name = project_item["name"]
        if project_lower and project_name.lower() != project_lower:
            continue
        for evidence in project_item.get("evidence", []):
            haystack = " ".join([project_name, evidence.get("source", ""), evidence.get("note", "")]).lower()
            if query_lower and query_lower not in haystack:
                continue
            matches.append(
                {
                    "kind": "project",
                    "project": project_name,
                    "path": project_item.get("path", ""),
                    "source": evidence.get("source", ""),
                    "note": evidence.get("note", ""),
                }
            )

    for bullet in flatten_resume_bullets(payload):
        if project_lower and bullet["project"].lower() != project_lower:
            continue
        for evidence in bullet.get("evidence", []):
            haystack = " ".join(
                [
                    bullet["project"],
                    bullet["role"],
                    bullet["rank"],
                    bullet.get("bullet", ""),
                    evidence.get("source", ""),
                    evidence.get("note", ""),
                ]
            ).lower()
            if query_lower and query_lower not in haystack:
                continue
            matches.append(
                {
                    "kind": "resume_bullet",
                    "project": bullet["project"],
                    "role": bullet["role"],
                    "rank": bullet["rank"],
                    "bullet": bullet.get("bullet", ""),
                    "source": evidence.get("source", ""),
                    "note": evidence.get("note", ""),
                }
            )

    if limit is not None:
        return matches[:limit]
    return matches


def list_automation_runs(payload: CanonicalStore) -> list[dict[str, Any]]:
    return payload["automation_log"]["runs"]


def list_source_checkpoints(payload: CanonicalStore) -> dict[str, dict[str, Any]]:
    return payload["source_checkpoints"]["sources"]


def get_source_checkpoint(payload: CanonicalStore, source_name: str) -> dict[str, Any] | None:
    return payload["source_checkpoints"]["sources"].get(source_name.lower())


def today_iso() -> str:
    return date.today().isoformat()


def _append_unique_string(items: list[str], value: str) -> bool:
    if value not in items:
        items.append(value)
        return True
    return False


def _append_unique_evidence(items: list[dict[str, str]], source: str, note: str) -> bool:
    for item in items:
        if item.get("source") == source and item.get("note") == note:
            return False
    items.append({"source": source, "note": note})
    return True


def _default_project_summary(name: str) -> str:
    return f"{name} is tracked in this resume-memory project. Refine the summary as the work becomes clearer."


def _default_skill_summary(name: str) -> str:
    return f"{name} is a tracked skill area. Expand the summary as the knowledge map becomes more specific."


def ensure_project(
    payload: CanonicalStore,
    *,
    name: str,
    path: str,
    summary: str | None = None,
) -> dict[str, Any]:
    project = get_project(payload, name)
    if project:
        if path and not project.get("path"):
            project["path"] = path
        if summary and (not project.get("summary") or project["summary"] == _default_project_summary(project["name"])):
            project["summary"] = summary
        return project

    project = {
        "name": name,
        "path": path,
        "summary": summary or _default_project_summary(name),
        "system_design": [],
        "architecture_notes": [],
        "features": [],
        "operational_runbooks": [],
        "troubleshooting_patterns": [],
        "growth_topics": [],
        "evidence": [],
    }
    payload["project_details"]["projects"].append(project)
    return project


def ensure_skill(payload: CanonicalStore, *, name: str, summary: str | None = None) -> dict[str, Any]:
    skill = get_skill(payload, name)
    if skill:
        if summary and (not skill.get("summary") or skill["summary"] == _default_skill_summary(skill["name"])):
            skill["summary"] = summary
        return skill

    skill = {
        "name": name,
        "summary": summary or _default_skill_summary(name),
        "categories": {category: [] for category in SKILL_CATEGORIES},
    }
    payload["skills_topics"]["skills"].append(skill)
    return skill


def ensure_automation_run(payload: CanonicalStore, run_date: str) -> dict[str, Any]:
    for run in payload["automation_log"]["runs"]:
        if run["date"] == run_date:
            return run
    run = {
        "date": run_date,
        "status": "partial",
        "summary": "",
        "changes": [],
        "errors": [],
    }
    payload["automation_log"]["runs"].append(run)
    return run


def ensure_source_checkpoint(payload: CanonicalStore, source_name: str) -> dict[str, Any]:
    sources = payload["source_checkpoints"]["sources"]
    checkpoint = sources.get(source_name.lower())
    if checkpoint:
        return checkpoint
    checkpoint = {
        "last_seen_timestamp": "",
        "last_seen_path": "",
        "imported_count": 0,
        "notes": [],
    }
    sources[source_name.lower()] = checkpoint
    return checkpoint


def update_source_checkpoint(
    payload: CanonicalStore,
    *,
    source_name: str,
    last_seen_timestamp: str,
    last_seen_path: str,
    imported_count: int | None = None,
    note: str | None = None,
) -> dict[str, Any]:
    checkpoint = ensure_source_checkpoint(payload, source_name)
    checkpoint["last_seen_timestamp"] = last_seen_timestamp
    checkpoint["last_seen_path"] = last_seen_path
    if imported_count is not None:
        checkpoint["imported_count"] = imported_count
    if note:
        _append_unique_string(checkpoint["notes"], note)
    return checkpoint


def set_last_updated(payload: CanonicalStore, updated_date: str) -> None:
    payload["metadata"]["last_updated"] = updated_date


def add_resume_bullet(
    payload: CanonicalStore,
    *,
    role_name: str,
    rank: str,
    project: str,
    path: str,
    bullet: str,
    evidence: list[dict[str, str]] | None = None,
) -> bool:
    role = get_role(payload, role_name)
    if not role:
        raise ValueError(f"Unknown role: {role_name}")
    rank_lower = rank.lower()
    if rank_lower not in ROLE_RANKS:
        raise ValueError(f"Unknown rank: {rank}")

    for item in role[rank_lower]:
        if item["project"] == project and item["bullet"] == bullet:
            if evidence:
                item.setdefault("evidence", [])
                for evidence_item in evidence:
                    _append_unique_evidence(item["evidence"], evidence_item["source"], evidence_item["note"])
            return False

    new_item: dict[str, Any] = {
        "project": project,
        "path": path,
        "bullet": bullet,
    }
    if evidence:
        new_item["evidence"] = []
        for evidence_item in evidence:
            _append_unique_evidence(new_item["evidence"], evidence_item["source"], evidence_item["note"])
    role[rank_lower].append(new_item)
    return True


def add_project_note(
    payload: CanonicalStore,
    *,
    project_name: str,
    project_path: str,
    section: str,
    note: str,
    summary: str | None = None,
    evidence: list[dict[str, str]] | None = None,
) -> bool:
    if section not in PROJECT_NOTE_FIELDS:
        raise ValueError(f"Unknown project section: {section}")
    project = ensure_project(payload, name=project_name, path=project_path, summary=summary)
    changed = _append_unique_string(project[section], note)
    if evidence:
        project.setdefault("evidence", [])
        for evidence_item in evidence:
            evidence_changed = _append_unique_evidence(project["evidence"], evidence_item["source"], evidence_item["note"])
            changed = changed or evidence_changed
    return changed


def add_skill_topic(
    payload: CanonicalStore,
    *,
    skill_name: str,
    category: str,
    topic: str,
    summary: str | None = None,
) -> bool:
    category_lower = category.lower()
    if category_lower not in SKILL_CATEGORIES:
        raise ValueError(f"Unknown skill category: {category}")
    skill = ensure_skill(payload, name=skill_name, summary=summary)
    return _append_unique_string(skill["categories"][category_lower], topic)


def add_or_update_automation_run(
    payload: CanonicalStore,
    *,
    run_date: str,
    status: str,
    summary: str,
    changes: list[str] | None = None,
    errors: list[str] | None = None,
) -> dict[str, Any]:
    run = ensure_automation_run(payload, run_date)
    run["status"] = status
    run["summary"] = summary
    if changes:
        for item in changes:
            _append_unique_string(run["changes"], item)
    if errors:
        for item in errors:
            _append_unique_string(run["errors"], item)
    return run
