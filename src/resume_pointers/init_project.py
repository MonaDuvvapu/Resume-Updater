from __future__ import annotations

import shutil
from pathlib import Path

from .config import CONFIG_DIR, CONFIG_EXAMPLE_FILE, CONFIG_FILE, ROOT

DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
GENERATED_DIR = ROOT / "generated"
CANONICAL_TEMPLATE = DATA_DIR / "canonical_store.template.json"
CANONICAL_STORE = DATA_DIR / "canonical_store.json"


def initialize_local_workspace() -> list[str]:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    changes: list[str] = []

    if not CONFIG_FILE.exists():
        shutil.copyfile(CONFIG_EXAMPLE_FILE, CONFIG_FILE)
        changes.append(f"Created {CONFIG_FILE} from config.example.json.")

    if not CANONICAL_STORE.exists():
        shutil.copyfile(CANONICAL_TEMPLATE, CANONICAL_STORE)
        changes.append(f"Created {CANONICAL_STORE} from canonical_store.template.json.")

    for directory in (GENERATED_DIR, DOCS_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    if not changes:
        changes.append("Local workspace already initialized.")
    return changes
