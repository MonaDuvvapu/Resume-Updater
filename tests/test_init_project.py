import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from resume_pointers.config import load_config, reset_config_cache  # noqa: E402
from resume_pointers.init_project import initialize_local_workspace  # noqa: E402


class InitProjectTests(unittest.TestCase):
    def test_initialize_local_workspace_creates_missing_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "config").mkdir()
            (root / "data").mkdir()
            (root / "config" / "config.example.json").write_text(
                json.dumps(
                    {
                        "paths": {
                            "output_dir": "generated"
                        },
                        "sources": {
                            "enabled": ["codex"]
                        }
                    }
                )
            )
            (root / "data" / "canonical_store.template.json").write_text(
                json.dumps(
                    {
                        "metadata": {"owner": "Your Name", "last_updated": "1970-01-01", "source": "test", "notes": []},
                        "resume": {"notes": [], "roles": []},
                        "project_details": {"notes": [], "projects": []},
                        "skills_topics": {"notes": [], "skills": []},
                        "automation_log": {"notes": [], "automation_id": "resume-pointers-daily", "runs": []},
                        "source_checkpoints": {"notes": [], "sources": {}}
                    }
                )
            )

            original = os.environ.get("RESUME_POINTERS_CONFIG")
            os.environ["RESUME_POINTERS_CONFIG"] = str(root / "config" / "config.json")
            reset_config_cache()
            try:
                from resume_pointers import init_project as init_module

                init_module.ROOT = root
                init_module.CONFIG_DIR = root / "config"
                init_module.CONFIG_FILE = root / "config" / "config.json"
                init_module.CONFIG_EXAMPLE_FILE = root / "config" / "config.example.json"
                init_module.DATA_DIR = root / "data"
                init_module.DOCS_DIR = root / "docs"
                init_module.GENERATED_DIR = root / "generated"
                init_module.CANONICAL_TEMPLATE = root / "data" / "canonical_store.template.json"
                init_module.CANONICAL_STORE = root / "data" / "canonical_store.json"

                changes = initialize_local_workspace()
            finally:
                if original is None:
                    os.environ.pop("RESUME_POINTERS_CONFIG", None)
                else:
                    os.environ["RESUME_POINTERS_CONFIG"] = original
                reset_config_cache()

        self.assertTrue(any("config.json" in change for change in changes))
        self.assertTrue(any("canonical_store.json" in change for change in changes))

    def test_load_config_falls_back_to_example(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_dir = Path(temp_dir) / "config"
            config_dir.mkdir()
            example = config_dir / "config.example.json"
            example.write_text(
                json.dumps(
                    {
                        "paths": {"output_dir": "generated"},
                        "sources": {"enabled": ["copilot"]},
                    }
                )
            )
            original = os.environ.get("RESUME_POINTERS_CONFIG")
            os.environ["RESUME_POINTERS_CONFIG"] = str(config_dir / "config.json")
            reset_config_cache()
            try:
                config = load_config()
            finally:
                if original is None:
                    os.environ.pop("RESUME_POINTERS_CONFIG", None)
                else:
                    os.environ["RESUME_POINTERS_CONFIG"] = original
                reset_config_cache()

        self.assertIn("copilot", config["sources"]["enabled"])

    def test_initialize_local_workspace_interactive_creates_config_from_answers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "config").mkdir()
            (root / "data").mkdir()
            (root / "config" / "config.example.json").write_text(
                json.dumps(
                    {
                        "paths": {
                            "codex_history": "~/.codex/sessions",
                            "copilot_workspace_storage": "~/Library/Application Support/Code/User/workspaceStorage",
                            "cursor_history": "~/.cursor/projects",
                            "claude_code_history": "~/.claude/projects",
                            "output_dir": "generated",
                        },
                        "sources": {
                            "enabled": ["codex", "copilot"],
                        },
                    }
                )
            )
            (root / "data" / "canonical_store.template.json").write_text(
                json.dumps(
                    {
                        "metadata": {"owner": "Your Name", "last_updated": "1970-01-01", "source": "test", "notes": []},
                        "resume": {"notes": [], "roles": []},
                        "project_details": {"notes": [], "projects": []},
                        "skills_topics": {"notes": [], "skills": []},
                        "automation_log": {"notes": [], "automation_id": "resume-pointers-daily", "runs": []},
                        "source_checkpoints": {"notes": [], "sources": {}}
                    }
                )
            )

            original = os.environ.get("RESUME_POINTERS_CONFIG")
            os.environ["RESUME_POINTERS_CONFIG"] = str(root / "config" / "config.json")
            reset_config_cache()
            try:
                from resume_pointers import init_project as init_module

                init_module.ROOT = root
                init_module.CONFIG_DIR = root / "config"
                init_module.CONFIG_FILE = root / "config" / "config.json"
                init_module.CONFIG_EXAMPLE_FILE = root / "config" / "config.example.json"
                init_module.DATA_DIR = root / "data"
                init_module.DOCS_DIR = root / "docs"
                init_module.GENERATED_DIR = root / "generated"
                init_module.CANONICAL_TEMPLATE = root / "data" / "canonical_store.template.json"
                init_module.CANONICAL_STORE = root / "data" / "canonical_store.json"

                answers = iter(
                    [
                        "custom-output",
                        "y",
                        "/tmp/codex-history",
                        "n",
                        "y",
                        "/tmp/cursor-history",
                        "n",
                    ]
                )
                changes = initialize_local_workspace(interactive=True, prompt_fn=lambda _prompt: next(answers))
                config = json.loads((root / "config" / "config.json").read_text())
            finally:
                if original is None:
                    os.environ.pop("RESUME_POINTERS_CONFIG", None)
                else:
                    os.environ["RESUME_POINTERS_CONFIG"] = original
                reset_config_cache()

        self.assertTrue(any("interactive setup" in change for change in changes))
        self.assertEqual(config["paths"]["output_dir"], "custom-output")
        self.assertEqual(config["paths"]["codex_history"], "/tmp/codex-history")
        self.assertEqual(config["paths"]["cursor_history"], "/tmp/cursor-history")
        self.assertEqual(config["sources"]["enabled"], ["codex", "cursor"])


if __name__ == "__main__":
    unittest.main()
