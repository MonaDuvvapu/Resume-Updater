from pathlib import Path

from .config import (
    CONFIG_DIR,
    CONFIG_EXAMPLE_FILE,
    CONFIG_FILE,
    get_launch_agent_setting,
    get_path_setting,
)

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
DATA_DIR = ROOT / "data"
GENERATED_DIR = get_path_setting("output_dir")
GENERATED_JSON_DIR = GENERATED_DIR / "json"
GENERATED_DOCX_DIR = GENERATED_DIR / "docx"
GENERATED_LOG_DIR = GENERATED_DIR / "logs"
DOCS_DIR = ROOT / "docs"

CANONICAL_STORE = DATA_DIR / "canonical_store.json"
RESUME_VIEW = GENERATED_JSON_DIR / "resume_pointers_source.json"
PROJECT_VIEW = GENERATED_JSON_DIR / "project_details_source.json"
SKILLS_VIEW = GENERATED_JSON_DIR / "skills_topics_source.json"
AUTOMATION_LOG_VIEW = GENERATED_JSON_DIR / "automation_log_source.json"

RESUME_DOCX = GENERATED_DOCX_DIR / "codex_project_resume_pointers.docx"
PROJECT_DOCX = GENERATED_DOCX_DIR / "codex_project_details.docx"
SKILLS_DOCX = GENERATED_DOCX_DIR / "codex_skills_topics.docx"
AUTOMATION_LOG_DOCX = GENERATED_DOCX_DIR / "codex_automation_logbook.docx"
CODEX_HISTORY_DIR = get_path_setting("codex_history")
COPILOT_WORKSPACE_STORAGE = get_path_setting("copilot_workspace_storage")
LAUNCH_AGENTS_DIR = get_path_setting("launch_agents_dir")
LAUNCH_AGENT_LABEL = get_launch_agent_setting("label")
LAUNCH_AGENT_RUN_AT_LOAD = bool(get_launch_agent_setting("run_at_load"))
LAUNCH_AGENT_SCHEDULE = get_launch_agent_setting("schedule")
LAUNCH_AGENT_PLIST = LAUNCH_AGENTS_DIR / f"{LAUNCH_AGENT_LABEL}.plist"


def ensure_directories() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_JSON_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_DOCX_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_LOG_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
