from __future__ import annotations

from typing import Any, TypedDict


class Metadata(TypedDict):
    owner: str
    last_updated: str
    source: str
    notes: list[str]


class EvidenceItem(TypedDict):
    source: str
    note: str


class ResumeBullet(TypedDict, total=False):
    project: str
    path: str
    bullet: str
    evidence: list[EvidenceItem]


class ResumeRole(TypedDict):
    name: str
    strongest: list[ResumeBullet]
    supporting: list[ResumeBullet]
    niche: list[ResumeBullet]


class ProjectDetail(TypedDict, total=False):
    name: str
    path: str
    summary: str
    system_design: list[str]
    architecture_notes: list[str]
    features: list[str]
    operational_runbooks: list[str]
    troubleshooting_patterns: list[str]
    growth_topics: list[str]
    evidence: list[EvidenceItem]


class SkillCategories(TypedDict):
    fundamentals: list[str]
    operations: list[str]
    troubleshooting: list[str]
    security: list[str]
    integrations: list[str]
    interview_questions: list[str]


class Skill(TypedDict):
    name: str
    summary: str
    categories: SkillCategories


class AutomationRun(TypedDict):
    date: str
    status: str
    summary: str
    changes: list[str]
    errors: list[str]


class AutomationLog(TypedDict):
    notes: list[str]
    automation_id: str
    runs: list[AutomationRun]


class SourceCheckpoint(TypedDict):
    last_seen_timestamp: str
    last_seen_path: str
    imported_count: int
    notes: list[str]


class SourceCheckpoints(TypedDict):
    notes: list[str]
    sources: dict[str, SourceCheckpoint]


class CanonicalStore(TypedDict):
    metadata: Metadata
    resume: dict[str, Any]
    project_details: dict[str, Any]
    skills_topics: dict[str, Any]
    automation_log: AutomationLog
    source_checkpoints: SourceCheckpoints


class SchemaValidationError(ValueError):
    pass


def _expect(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def _is_string_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _validate_metadata(section: Any, path: str, errors: list[str]) -> None:
    _expect(isinstance(section, dict), f"{path} must be an object", errors)
    if not isinstance(section, dict):
        return
    for key in ("owner", "last_updated", "source"):
        _expect(isinstance(section.get(key), str), f"{path}.{key} must be a string", errors)
    _expect(_is_string_list(section.get("notes")), f"{path}.notes must be a list of strings", errors)


def _validate_evidence_list(items: Any, path: str, errors: list[str]) -> None:
    _expect(isinstance(items, list), f"{path} must be a list", errors)
    if not isinstance(items, list):
        return
    for index, item in enumerate(items):
        item_path = f"{path}[{index}]"
        _expect(isinstance(item, dict), f"{item_path} must be an object", errors)
        if not isinstance(item, dict):
            continue
        _expect(isinstance(item.get("source"), str), f"{item_path}.source must be a string", errors)
        _expect(isinstance(item.get("note"), str), f"{item_path}.note must be a string", errors)


def _validate_resume_section(section: Any, errors: list[str]) -> None:
    _expect(isinstance(section, dict), "resume must be an object", errors)
    if not isinstance(section, dict):
        return
    _expect(_is_string_list(section.get("notes")), "resume.notes must be a list of strings", errors)
    roles = section.get("roles")
    _expect(isinstance(roles, list), "resume.roles must be a list", errors)
    if not isinstance(roles, list):
        return
    for r_index, role in enumerate(roles):
        role_path = f"resume.roles[{r_index}]"
        _expect(isinstance(role, dict), f"{role_path} must be an object", errors)
        if not isinstance(role, dict):
            continue
        _expect(isinstance(role.get("name"), str), f"{role_path}.name must be a string", errors)
        for bucket in ("strongest", "supporting", "niche"):
            items = role.get(bucket)
            _expect(isinstance(items, list), f"{role_path}.{bucket} must be a list", errors)
            if not isinstance(items, list):
                continue
            for b_index, item in enumerate(items):
                item_path = f"{role_path}.{bucket}[{b_index}]"
                _expect(isinstance(item, dict), f"{item_path} must be an object", errors)
                if not isinstance(item, dict):
                    continue
                for key in ("project", "path", "bullet"):
                    _expect(isinstance(item.get(key), str), f"{item_path}.{key} must be a string", errors)
                if "evidence" in item:
                    _validate_evidence_list(item["evidence"], f"{item_path}.evidence", errors)


def _validate_project_details(section: Any, errors: list[str]) -> None:
    _expect(isinstance(section, dict), "project_details must be an object", errors)
    if not isinstance(section, dict):
        return
    _expect(_is_string_list(section.get("notes")), "project_details.notes must be a list of strings", errors)
    projects = section.get("projects")
    _expect(isinstance(projects, list), "project_details.projects must be a list", errors)
    if not isinstance(projects, list):
        return
    list_fields = (
        "system_design",
        "architecture_notes",
        "features",
        "operational_runbooks",
        "troubleshooting_patterns",
        "growth_topics",
    )
    for p_index, project in enumerate(projects):
        project_path = f"project_details.projects[{p_index}]"
        _expect(isinstance(project, dict), f"{project_path} must be an object", errors)
        if not isinstance(project, dict):
            continue
        for key in ("name", "path", "summary"):
            _expect(isinstance(project.get(key), str), f"{project_path}.{key} must be a string", errors)
        for field in list_fields:
            _expect(_is_string_list(project.get(field)), f"{project_path}.{field} must be a list of strings", errors)
        if "evidence" in project:
            _validate_evidence_list(project["evidence"], f"{project_path}.evidence", errors)


def _validate_skills(section: Any, errors: list[str]) -> None:
    _expect(isinstance(section, dict), "skills_topics must be an object", errors)
    if not isinstance(section, dict):
        return
    _expect(_is_string_list(section.get("notes")), "skills_topics.notes must be a list of strings", errors)
    skills = section.get("skills")
    _expect(isinstance(skills, list), "skills_topics.skills must be a list", errors)
    if not isinstance(skills, list):
        return
    expected_categories = (
        "fundamentals",
        "operations",
        "troubleshooting",
        "security",
        "integrations",
        "interview_questions",
    )
    for s_index, skill in enumerate(skills):
        skill_path = f"skills_topics.skills[{s_index}]"
        _expect(isinstance(skill, dict), f"{skill_path} must be an object", errors)
        if not isinstance(skill, dict):
            continue
        _expect(isinstance(skill.get("name"), str), f"{skill_path}.name must be a string", errors)
        _expect(isinstance(skill.get("summary"), str), f"{skill_path}.summary must be a string", errors)
        categories = skill.get("categories")
        _expect(isinstance(categories, dict), f"{skill_path}.categories must be an object", errors)
        if not isinstance(categories, dict):
            continue
        for category in expected_categories:
            _expect(
                _is_string_list(categories.get(category)),
                f"{skill_path}.categories.{category} must be a list of strings",
                errors,
            )


def _validate_automation_log(section: Any, errors: list[str]) -> None:
    _expect(isinstance(section, dict), "automation_log must be an object", errors)
    if not isinstance(section, dict):
        return
    _expect(_is_string_list(section.get("notes")), "automation_log.notes must be a list of strings", errors)
    _expect(isinstance(section.get("automation_id"), str), "automation_log.automation_id must be a string", errors)
    runs = section.get("runs")
    _expect(isinstance(runs, list), "automation_log.runs must be a list", errors)
    if not isinstance(runs, list):
        return
    for r_index, run in enumerate(runs):
        run_path = f"automation_log.runs[{r_index}]"
        _expect(isinstance(run, dict), f"{run_path} must be an object", errors)
        if not isinstance(run, dict):
            continue
        for key in ("date", "status", "summary"):
            _expect(isinstance(run.get(key), str), f"{run_path}.{key} must be a string", errors)
        _expect(_is_string_list(run.get("changes")), f"{run_path}.changes must be a list of strings", errors)
        _expect(_is_string_list(run.get("errors")), f"{run_path}.errors must be a list of strings", errors)


def _validate_source_checkpoints(section: Any, errors: list[str]) -> None:
    _expect(isinstance(section, dict), "source_checkpoints must be an object", errors)
    if not isinstance(section, dict):
        return
    _expect(_is_string_list(section.get("notes")), "source_checkpoints.notes must be a list of strings", errors)
    sources = section.get("sources")
    _expect(isinstance(sources, dict), "source_checkpoints.sources must be an object", errors)
    if not isinstance(sources, dict):
        return
    for source_name, checkpoint in sources.items():
        checkpoint_path = f"source_checkpoints.sources.{source_name}"
        _expect(isinstance(checkpoint, dict), f"{checkpoint_path} must be an object", errors)
        if not isinstance(checkpoint, dict):
            continue
        _expect(
            isinstance(checkpoint.get("last_seen_timestamp"), str),
            f"{checkpoint_path}.last_seen_timestamp must be a string",
            errors,
        )
        _expect(
            isinstance(checkpoint.get("last_seen_path"), str),
            f"{checkpoint_path}.last_seen_path must be a string",
            errors,
        )
        _expect(
            isinstance(checkpoint.get("imported_count"), int),
            f"{checkpoint_path}.imported_count must be an integer",
            errors,
        )
        _expect(
            _is_string_list(checkpoint.get("notes")),
            f"{checkpoint_path}.notes must be a list of strings",
            errors,
        )


def validate_canonical_store(payload: Any) -> CanonicalStore:
    errors: list[str] = []
    _expect(isinstance(payload, dict), "canonical store must be an object", errors)
    if not isinstance(payload, dict):
        raise SchemaValidationError("canonical store must be an object")

    _validate_metadata(payload.get("metadata"), "metadata", errors)
    _validate_resume_section(payload.get("resume"), errors)
    _validate_project_details(payload.get("project_details"), errors)
    _validate_skills(payload.get("skills_topics"), errors)
    _validate_automation_log(payload.get("automation_log"), errors)
    _validate_source_checkpoints(payload.get("source_checkpoints"), errors)

    if errors:
        raise SchemaValidationError("Canonical store validation failed:\n- " + "\n- ".join(errors))
    return payload  # type: ignore[return-value]
