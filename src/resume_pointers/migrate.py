from .paths import CANONICAL_STORE, PROJECT_VIEW, RESUME_VIEW, SKILLS_VIEW
from .store import load_json, save_json


def migrate_to_canonical_store() -> None:
    resume = load_json(RESUME_VIEW)
    details = load_json(PROJECT_VIEW)
    skills = load_json(SKILLS_VIEW)

    canonical = {
        "metadata": {
            "owner": resume["metadata"]["owner"],
            "last_updated": max(
                resume["metadata"]["last_updated"],
                details["metadata"]["last_updated"],
                skills["metadata"]["last_updated"],
            ),
            "source": "Codex session history",
            "notes": [
                "This is the canonical source of truth for Resume Pointers.",
                "Generated views should be treated as derived files and can be rebuilt from this store.",
                "Prefer updating this file and rebuilding outputs instead of editing multiple source files by hand.",
            ],
        },
        "resume": {
            "notes": resume["metadata"]["notes"],
            "roles": resume["roles"],
        },
        "project_details": {
            "notes": details["metadata"]["notes"],
            "projects": details["projects"],
        },
        "skills_topics": {
            "notes": skills["metadata"]["notes"],
            "skills": skills["skills"],
        },
    }

    save_json(CANONICAL_STORE, canonical)

