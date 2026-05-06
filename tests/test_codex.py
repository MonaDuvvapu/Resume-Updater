import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from resume_pointers.codex import scan_codex_sessions  # noqa: E402


class CodexTests(unittest.TestCase):
    def test_scan_codex_sessions_reads_project_activity(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            session_dir = Path(temp_dir) / "2026" / "04" / "21"
            session_dir.mkdir(parents=True)
            session_path = session_dir / "rollout-test.jsonl"
            session_path.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "type": "session_meta",
                                "payload": {
                                    "timestamp": "2026-04-21T10:00:00Z",
                                    "cwd": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src",
                                },
                            }
                        ),
                        json.dumps(
                            {
                                "type": "response_item",
                                "payload": {
                                    "type": "message",
                                    "role": "user",
                                    "content": [{"type": "input_text", "text": "Please summarize this demo project."}],
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            activities = scan_codex_sessions(Path(temp_dir))
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["project_name"], "demo")
        self.assertIn("summarize this demo project", activities[0]["summary"].lower())

    def test_scan_codex_sessions_filters_by_since_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            session_dir = Path(temp_dir) / "2026" / "04" / "21"
            session_dir.mkdir(parents=True)
            old_path = session_dir / "old.jsonl"
            new_path = session_dir / "new.jsonl"
            old_path.write_text(
                json.dumps(
                    {
                        "type": "session_meta",
                        "payload": {
                            "timestamp": "2026-04-20T10:00:00Z",
                            "cwd": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src",
                        },
                    }
                )
                + "\n"
            )
            new_path.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "type": "session_meta",
                                "payload": {
                                    "timestamp": "2026-04-21T10:00:00Z",
                                    "cwd": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src",
                                },
                            }
                        ),
                        json.dumps(
                            {
                                "type": "response_item",
                                "payload": {
                                    "type": "message",
                                    "role": "user",
                                    "content": [{"type": "input_text", "text": "Newer Codex work."}],
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            old_mtime = datetime(2026, 4, 20, 10, 0, tzinfo=timezone.utc).timestamp()
            new_mtime = datetime(2026, 4, 21, 10, 0, tzinfo=timezone.utc).timestamp()
            os.utime(old_path, (old_mtime, old_mtime))
            os.utime(new_path, (new_mtime, new_mtime))
            activities = scan_codex_sessions(Path(temp_dir), since_timestamp="2026-04-20T12:00:00Z")
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["transcript_path"], str(new_path))

    def test_scan_codex_sessions_picks_up_continued_chat_in_same_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            session_dir = Path(temp_dir) / "2026" / "04" / "21"
            session_dir.mkdir(parents=True)
            session_path = session_dir / "continued.jsonl"
            session_path.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "timestamp": "2026-04-20T10:00:00Z",
                                "type": "session_meta",
                                "payload": {
                                    "timestamp": "2026-04-20T10:00:00Z",
                                    "cwd": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src",
                                },
                            }
                        ),
                        json.dumps(
                            {
                                "timestamp": "2026-04-21T14:30:00Z",
                                "type": "event_msg",
                                "payload": {
                                    "type": "user_message",
                                    "message": "Added new feature work in a continued chat.",
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            mtime = datetime(2026, 4, 21, 14, 30, tzinfo=timezone.utc).timestamp()
            os.utime(session_path, (mtime, mtime))
            activities = scan_codex_sessions(Path(temp_dir), since_timestamp="2026-04-21T12:00:00Z")
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["transcript_path"], str(session_path))
        self.assertEqual(activities[0]["start_time"], "2026-04-21T14:30:00Z")


if __name__ == "__main__":
    unittest.main()
