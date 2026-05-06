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

from resume_pointers.cursor import scan_cursor_transcripts  # noqa: E402


class CursorTests(unittest.TestCase):
    def test_scan_cursor_transcripts_prefers_real_workspace_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base_dir = Path(temp_dir)
            transcript_dir = base_dir / "demo" / "agent-transcripts" / "chat-1"
            transcript_dir.mkdir(parents=True)
            transcript_path = transcript_dir / "chat-1.jsonl"
            transcript_path.write_text(
                "\n".join(
                    [
                        json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "Add summary support for this project."}]}}),
                        json.dumps(
                            {
                                "role": "assistant",
                                "message": {
                                    "content": [
                                        {"type": "text", "text": "I am reading the real project file."},
                                        {
                                            "type": "tool_use",
                                            "name": "Read",
                                            "input": {
                                                "path": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/app.py"
                                            },
                                        },
                                        {
                                            "type": "tool_use",
                                            "name": "Read",
                                            "input": {"path": "/Users/sduvvapu/.cursor/projects/demo/mcps/plugin/test.json"},
                                        },
                                    ]
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            mtime = datetime(2026, 5, 4, 21, 30, tzinfo=timezone.utc).timestamp()
            os.utime(transcript_path, (mtime, mtime))
            activities = scan_cursor_transcripts(base_dir)
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["project_name"], "demo")
        self.assertIn("summary support", activities[0]["summary"].lower())
        self.assertEqual(activities[0]["start_time"], "2026-05-04T21:30:00Z")

    def test_scan_cursor_transcripts_uses_workspace_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base_dir = Path(temp_dir) / "projects"
            transcript_dir = base_dir / "empty-window" / "agent-transcripts" / "chat-1"
            transcript_dir.mkdir(parents=True)
            transcript_path = transcript_dir / "chat-1.jsonl"
            transcript_path.write_text(
                "\n".join(
                    [
                        json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "Explore plugin usage."}]}}),
                        json.dumps(
                            {
                                "role": "assistant",
                                "message": {
                                    "content": [
                                        {
                                            "type": "tool_use",
                                            "name": "Read",
                                            "input": {"path": "/Users/sduvvapu/.cursor/projects/empty-window/mcps/plugin-mongodb-mongodb/tools/list-databases.json"},
                                        }
                                    ]
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            mtime = datetime(2026, 5, 4, 22, 0, tzinfo=timezone.utc).timestamp()
            os.utime(transcript_path, (mtime, mtime))
            activities = scan_cursor_transcripts(base_dir)
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["project_name"], "empty-window")
        self.assertEqual(activities[0]["project_path"], str(base_dir / "empty-window"))


if __name__ == "__main__":
    unittest.main()
