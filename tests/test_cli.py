import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from resume_pointers.cli import build_parser, main  # noqa: E402
from resume_pointers.paths import CANONICAL_STORE  # noqa: E402


class CliTests(unittest.TestCase):
    def _temp_store(self) -> Path:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        temp_store = Path(temp_dir.name) / "canonical_store.json"
        shutil.copyfile(CANONICAL_STORE, temp_store)
        return temp_store

    def _temp_cursor_source_dir(self) -> Path:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        source_dir = Path(temp_dir.name) / "projects"
        transcript_dir = source_dir / "demo" / "agent-transcripts" / "chat-1"
        transcript_dir.mkdir(parents=True)
        transcript = transcript_dir / "chat-1.jsonl"
        transcript.write_text(
            "\n".join(
                [
                    json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "Please summarize this project work."}]}}),
                    json.dumps(
                        {
                            "role": "assistant",
                            "message": {
                                "content": [
                                    {
                                        "type": "tool_use",
                                        "name": "Read",
                                        "input": {
                                            "path": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/app.py"
                                        },
                                    }
                                ]
                            },
                        }
                    ),
                ]
            )
            + "\n"
        )
        return source_dir

    def test_validate_command_returns_success(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(["--store", str(CANONICAL_STORE), "validate"])
        self.assertEqual(exit_code, 0)
        self.assertIn("Canonical store is valid", buffer.getvalue())

    def test_summary_command_prints_counts(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(["--store", str(CANONICAL_STORE), "summary"])
        self.assertEqual(exit_code, 0)
        output = buffer.getvalue()
        self.assertIn("Resume roles:", output)
        self.assertIn("Projects:", output)
        self.assertIn("Skills:", output)
        self.assertIn("Source checkpoints:", output)

    def test_search_bullets_finds_gpfs(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(["--store", str(CANONICAL_STORE), "search-bullets", "gpfs", "--limit", "3"])
        self.assertEqual(exit_code, 0)
        self.assertIn("gpfs", buffer.getvalue().lower())

    def test_add_run_updates_store(self) -> None:
        store_path = self._temp_store()
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(
                [
                    "--store",
                    str(store_path),
                    "add-run",
                    "2026-04-21",
                    "success",
                    "Updated generated outputs",
                    "--change",
                    "Rebuilt docs",
                ]
            )
        self.assertEqual(exit_code, 0)
        payload = json.loads(store_path.read_text())
        self.assertTrue(any(run["date"] == "2026-04-21" for run in payload["automation_log"]["runs"]))

    def test_add_bullet_updates_store(self) -> None:
        store_path = self._temp_store()
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(
                [
                    "--store",
                    str(store_path),
                    "add-bullet",
                    "Systems Engineer",
                    "supporting",
                    "Temp Project",
                    "/tmp/temp-project",
                    "Added a safe bullet through the CLI.",
                ]
            )
        self.assertEqual(exit_code, 0)
        payload = json.loads(store_path.read_text())
        role = next(role for role in payload["resume"]["roles"] if role["name"] == "Systems Engineer")
        self.assertTrue(any(item["bullet"] == "Added a safe bullet through the CLI." for item in role["supporting"]))

    def test_list_checkpoints_prints_sources(self) -> None:
        store_path = self._temp_store()
        payload = json.loads(store_path.read_text())
        payload["source_checkpoints"]["sources"]["codex"] = {
            "last_seen_timestamp": "2026-04-21T10:00:00Z",
            "last_seen_path": "/tmp/demo.jsonl",
            "imported_count": 1,
            "notes": [],
        }
        store_path.write_text(json.dumps(payload))
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(["--store", str(store_path), "list-checkpoints"])
        self.assertEqual(exit_code, 0)
        output = buffer.getvalue()
        self.assertIn("codex", output)

    def test_show_source_paths_prints_configured_sources(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(["show-source-paths"])
        self.assertEqual(exit_code, 0)
        output = buffer.getvalue()
        self.assertIn("codex", output)
        self.assertIn("copilot", output)

    def test_scan_source_reads_cursor_source_activity(self) -> None:
        source_dir = self._temp_cursor_source_dir()
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(["scan-source", "cursor", "--base-dir", str(source_dir)])
        self.assertEqual(exit_code, 0)
        output = buffer.getvalue()
        self.assertIn("demo", output)
        self.assertIn("Activities: 1", output)

    def test_import_source_updates_store_for_cursor_source(self) -> None:
        source_dir = self._temp_cursor_source_dir()
        store_path = self._temp_store()
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            exit_code = main(["--store", str(store_path), "import-source", "cursor", "--base-dir", str(source_dir), "--full-scan"])
        self.assertEqual(exit_code, 0)
        payload = json.loads(store_path.read_text())
        checkpoint = payload["source_checkpoints"]["sources"]["cursor"]
        self.assertEqual(checkpoint["imported_count"], 1)
        self.assertIn("Imported Cursor activities: 1", buffer.getvalue())

    def test_root_help_mentions_source_commands(self) -> None:
        help_text = build_parser().format_help()
        self.assertIn("show-source-paths", help_text)
        self.assertIn("list-checkpoints", help_text)
        self.assertIn("scan-source", help_text)
        self.assertIn("import-source", help_text)
        self.assertIn("For help on a specific command", help_text)


if __name__ == "__main__":
    unittest.main()
