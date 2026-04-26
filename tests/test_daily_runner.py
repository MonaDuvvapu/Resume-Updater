import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from resume_pointers.daily_runner import STARTUP_SENTINEL_CHANGE, run_daily_if_needed  # noqa: E402
from resume_pointers.paths import CANONICAL_STORE  # noqa: E402
from resume_pointers.sources import SourceSpec  # noqa: E402


class DailyRunnerTests(unittest.TestCase):
    def _temp_store(self) -> Path:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        temp_store = Path(temp_dir.name) / "canonical_store.json"
        shutil.copyfile(CANONICAL_STORE, temp_store)
        return temp_store

    @patch("resume_pointers.daily_runner.today_iso", return_value="2099-01-01")
    @patch("resume_pointers.daily_runner.build_outputs")
    @patch("resume_pointers.daily_runner.scan_source_activities", return_value=[])
    @patch("resume_pointers.daily_runner.iter_enabled_sources", return_value=[])
    def test_run_daily_if_needed_records_success_once(self, _sources, _scan, _build, _today) -> None:
        store_path = self._temp_store()
        result = run_daily_if_needed(store_path)
        self.assertTrue(result.ran)
        self.assertEqual(result.status, "success")
        payload = json.loads(store_path.read_text())
        today_run = payload["automation_log"]["runs"][-1]
        self.assertIn(STARTUP_SENTINEL_CHANGE, today_run["changes"])

    @patch("resume_pointers.daily_runner.today_iso", return_value="2099-01-01")
    @patch("resume_pointers.daily_runner.build_outputs")
    @patch("resume_pointers.daily_runner.scan_source_activities", return_value=[])
    @patch("resume_pointers.daily_runner.iter_enabled_sources", return_value=[])
    def test_run_daily_if_needed_skips_second_run_same_day(self, _sources, _scan, _build, _today) -> None:
        store_path = self._temp_store()
        first = run_daily_if_needed(store_path)
        second = run_daily_if_needed(store_path)
        self.assertTrue(first.ran)
        self.assertFalse(second.ran)
        self.assertEqual(second.status, "skipped")

    @patch("resume_pointers.daily_runner.today_iso", return_value="2099-01-02")
    @patch("resume_pointers.daily_runner.build_outputs")
    @patch(
        "resume_pointers.daily_runner.scan_source_activities",
        return_value=[
            {
                "project_name": "demo",
                "project_path": "/tmp/demo",
                "transcript_path": "/tmp/demo-session.jsonl",
                "start_time": "2026-04-21T11:00:00Z",
                "summary": "Test Codex work",
                "cwd": "/tmp/demo",
            }
        ],
    )
    def test_run_daily_if_needed_updates_codex_checkpoint(self, _scan, _build, _today) -> None:
        store_path = self._temp_store()
        spec = SourceSpec(
            name="codex",
            label="Codex",
            adapter="codex",
            path_setting="codex_history",
            base_dir=Path("/tmp"),
            metadata_note="Codex session activity can be imported from local Codex session JSONL files.",
            summary_template="{project_name} includes work that was discussed or explored through Codex sessions.",
            checkpoint_note="Only session files newer than the last imported Codex timestamp are scanned.",
        )
        with patch("resume_pointers.daily_runner.iter_enabled_sources", return_value=[spec]):
            result = run_daily_if_needed(store_path)
        self.assertTrue(result.ran)
        payload = json.loads(store_path.read_text())
        checkpoint = payload["source_checkpoints"]["sources"]["codex"]
        self.assertEqual(checkpoint["last_seen_timestamp"], "2026-04-21T11:00:00Z")
        self.assertEqual(checkpoint["last_seen_path"], "/tmp/demo-session.jsonl")


if __name__ == "__main__":
    unittest.main()
