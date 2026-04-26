from .paths import AUTOMATION_LOG_VIEW, PROJECT_VIEW, RESUME_VIEW, SKILLS_VIEW
from .store import save_json


def sync_canonical_views(canonical: dict) -> None:
    metadata = canonical["metadata"]

    resume_view = {
        "metadata": {
            "owner": metadata["owner"],
            "last_updated": metadata["last_updated"],
            "source": metadata["source"],
            "notes": canonical["resume"]["notes"]
            + ["Generated from canonical_store.json. Edit the canonical store instead of this file."],
        },
        "roles": canonical["resume"]["roles"],
    }

    project_view = {
        "metadata": {
            "owner": metadata["owner"],
            "last_updated": metadata["last_updated"],
            "source": metadata["source"],
            "notes": canonical["project_details"]["notes"]
            + ["Generated from canonical_store.json. Edit the canonical store instead of this file."],
        },
        "projects": canonical["project_details"]["projects"],
    }

    skills_view = {
        "metadata": {
            "owner": metadata["owner"],
            "last_updated": metadata["last_updated"],
            "source": metadata["source"],
            "notes": canonical["skills_topics"]["notes"]
            + ["Generated from canonical_store.json. Edit the canonical store instead of this file."],
        },
        "skills": canonical["skills_topics"]["skills"],
    }

    automation_log_view = {
        "metadata": {
            "owner": metadata["owner"],
            "last_updated": metadata["last_updated"],
            "source": metadata["source"],
            "notes": canonical["automation_log"]["notes"]
            + ["Generated from canonical_store.json. Edit the canonical store instead of this file."],
        },
        "automation_id": canonical["automation_log"]["automation_id"],
        "runs": canonical["automation_log"]["runs"],
    }

    save_json(RESUME_VIEW, resume_view)
    save_json(PROJECT_VIEW, project_view)
    save_json(SKILLS_VIEW, skills_view)
    save_json(AUTOMATION_LOG_VIEW, automation_log_view)

