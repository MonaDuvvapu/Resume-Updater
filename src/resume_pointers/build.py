from .canonical import load_canonical_store
from .paths import ensure_directories
from .renderers import (
    render_automation_log_doc,
    render_project_doc,
    render_resume_doc,
    render_skills_doc,
)
from .views import sync_canonical_views


def build_outputs() -> None:
    ensure_directories()
    canonical = load_canonical_store()
    sync_canonical_views(canonical)
    render_resume_doc()
    render_project_doc()
    render_skills_doc()
    render_automation_log_doc()
