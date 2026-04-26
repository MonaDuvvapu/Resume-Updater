import json
from pathlib import Path
from typing import Any

from docx import Document

from .paths import (
    AUTOMATION_LOG_DOCX,
    AUTOMATION_LOG_VIEW,
    PROJECT_DOCX,
    PROJECT_VIEW,
    RESUME_DOCX,
    RESUME_VIEW,
    SKILLS_DOCX,
    SKILLS_VIEW,
)


def add_bullet(doc: Document, text: str) -> None:
    paragraph = doc.add_paragraph(style="List Bullet")
    paragraph.add_run(text)


def add_section(doc: Document, title: str, items: list[Any]) -> None:
    if not items:
        return
    doc.add_paragraph(title)
    for item in items:
        add_bullet(doc, format_item(item))


def format_item(item: Any) -> str:
    if isinstance(item, dict):
        source = item.get("source", "")
        note = item.get("note", "")
        if source and note:
            return f"{note} [{source}]"
        return note or source
    return str(item)


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def render_resume_doc() -> None:
    data = _load(RESUME_VIEW)
    doc = Document()
    doc.add_heading("Codex Project Resume Pointers", level=0)
    meta = data["metadata"]
    doc.add_paragraph(
        f"Owner: {meta['owner']} | Source: {meta['source']} | Last updated: {meta['last_updated']}"
    )
    for note in meta.get("notes", []):
        add_bullet(doc, note)

    for role in data["roles"]:
        doc.add_heading(role["name"], level=1)
        for title, key in (("Strongest", "strongest"), ("Supporting", "supporting"), ("Niche", "niche")):
            items = role.get(key, [])
            if not items:
                continue
            doc.add_paragraph(title)
            for item in items:
                add_bullet(doc, f"{item['bullet']} {{{item['project']}}}")

    doc.save(RESUME_DOCX)


def render_project_doc() -> None:
    data = _load(PROJECT_VIEW)
    doc = Document()
    doc.add_heading("Codex Project Details", level=0)
    meta = data["metadata"]
    doc.add_paragraph(
        f"Owner: {meta['owner']} | Source: {meta['source']} | Last updated: {meta['last_updated']}"
    )
    for note in meta.get("notes", []):
        add_bullet(doc, note)

    for project in data["projects"]:
        doc.add_heading(project["name"], level=1)
        doc.add_paragraph(project["path"])
        doc.add_paragraph("Summary")
        doc.add_paragraph(project["summary"])
        add_section(doc, "System Design", project.get("system_design", []))
        add_section(doc, "Architecture Notes", project.get("architecture_notes", []))
        add_section(doc, "Detailed Features", project.get("features", []))
        add_section(doc, "Operational Runbooks", project.get("operational_runbooks", []))
        add_section(doc, "Troubleshooting Patterns", project.get("troubleshooting_patterns", []))
        add_section(doc, "Growth Topics", project.get("growth_topics", []))
        add_section(doc, "Evidence / Provenance", project.get("evidence", []))

    doc.save(PROJECT_DOCX)


def render_skills_doc() -> None:
    data = _load(SKILLS_VIEW)
    doc = Document()
    doc.add_heading("Skills and Topics to Know", level=0)
    meta = data["metadata"]
    doc.add_paragraph(
        f"Owner: {meta['owner']} | Source: {meta['source']} | Last updated: {meta['last_updated']}"
    )
    for note in meta.get("notes", []):
        add_bullet(doc, note)

    for skill in data["skills"]:
        doc.add_heading(skill["name"], level=1)
        doc.add_paragraph(skill["summary"])
        categories = skill.get("categories", {})
        add_section(doc, "Fundamentals", categories.get("fundamentals", []))
        add_section(doc, "Operations", categories.get("operations", []))
        add_section(doc, "Troubleshooting", categories.get("troubleshooting", []))
        add_section(doc, "Security", categories.get("security", []))
        add_section(doc, "Integrations", categories.get("integrations", []))
        add_section(doc, "Interview Questions", categories.get("interview_questions", []))

    doc.save(SKILLS_DOCX)


def render_automation_log_doc() -> None:
    data = _load(AUTOMATION_LOG_VIEW)
    doc = Document()
    doc.add_heading("Automation Logbook", level=0)
    meta = data["metadata"]
    doc.add_paragraph(
        f"Owner: {meta['owner']} | Source: {meta['source']} | Last updated: {meta['last_updated']} | Automation ID: {data['automation_id']}"
    )
    for note in meta.get("notes", []):
        add_bullet(doc, note)

    for run in data.get("runs", []):
        doc.add_heading(f"{run['date']} - {run['status']}", level=1)
        if run.get("summary"):
            doc.add_paragraph("Summary")
            doc.add_paragraph(run["summary"])
        add_section(doc, "Changes", run.get("changes", []))
        add_section(doc, "Errors", run.get("errors", []))

    doc.save(AUTOMATION_LOG_DOCX)

