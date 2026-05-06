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

from resume_pointers.copilot import infer_project_from_file_path, scan_copilot_transcripts  # noqa: E402


class CopilotTests(unittest.TestCase):
    def test_infer_project_from_month_grouped_projects_path(self) -> None:
        result = infer_project_from_file_path(
            "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/gpfslim/src/gpfslim/api.py"
        )
        self.assertEqual(
            result,
            (
                "gpfslim",
                "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/gpfslim",
            ),
        )

    def test_scan_copilot_transcripts_reads_transcript_activity(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            transcript_dir = Path(temp_dir) / "abc123" / "GitHub.copilot-chat" / "transcripts"
            transcript_dir.mkdir(parents=True)
            transcript_path = transcript_dir / "session.jsonl"
            transcript_path.write_text(
                "\n".join(
                    [
                        json.dumps({"type": "session.start", "data": {"startTime": "2026-04-20T10:00:00Z"}}),
                        json.dumps({"type": "user.message", "data": {"content": "Please summarize this project."}}),
                        json.dumps(
                            {
                                "type": "tool.execution_start",
                                "data": {
                                    "arguments": {
                                        "filePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/app.py"
                                    }
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            activities = scan_copilot_transcripts(Path(temp_dir))
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["project_name"], "demo")
        self.assertIn("summarize this project", activities[0]["summary"].lower())

    def test_scan_copilot_transcripts_filters_by_since_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            transcript_dir = Path(temp_dir) / "abc123" / "GitHub.copilot-chat" / "transcripts"
            transcript_dir.mkdir(parents=True)
            old_path = transcript_dir / "old.jsonl"
            new_path = transcript_dir / "new.jsonl"
            old_path.write_text(
                "\n".join(
                    [
                        json.dumps({"type": "session.start", "data": {"startTime": "2026-04-20T10:00:00Z"}}),
                        json.dumps(
                            {
                                "type": "tool.execution_start",
                                "data": {
                                    "arguments": {
                                        "filePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/old.py"
                                    }
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            new_path.write_text(
                "\n".join(
                    [
                        json.dumps({"type": "session.start", "data": {"startTime": "2026-04-21T10:00:00Z"}}),
                        json.dumps({"type": "user.message", "data": {"content": "New transcript work."}}),
                        json.dumps(
                            {
                                "type": "tool.execution_start",
                                "data": {
                                    "arguments": {
                                        "filePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/new.py"
                                    }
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
            activities = scan_copilot_transcripts(Path(temp_dir), since_timestamp="2026-04-20T12:00:00Z")
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["transcript_path"], str(new_path))

    def test_scan_copilot_transcripts_picks_up_continued_chat_in_same_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            transcript_dir = Path(temp_dir) / "abc123" / "GitHub.copilot-chat" / "transcripts"
            transcript_dir.mkdir(parents=True)
            transcript_path = transcript_dir / "continued.jsonl"
            transcript_path.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "type": "session.start",
                                "timestamp": "2026-04-20T10:00:00Z",
                                "data": {"startTime": "2026-04-20T10:00:00Z"},
                            }
                        ),
                        json.dumps(
                            {
                                "type": "user.message",
                                "timestamp": "2026-04-21T14:30:00Z",
                                "data": {"content": "Added a new feature in the same Copilot chat."},
                            }
                        ),
                        json.dumps(
                            {
                                "type": "tool.execution_start",
                                "timestamp": "2026-04-21T14:30:05Z",
                                "data": {
                                    "arguments": {
                                        "filePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/new.py"
                                    }
                                },
                            }
                        ),
                    ]
                )
                + "\n"
            )
            mtime = datetime(2026, 4, 21, 14, 30, 5, tzinfo=timezone.utc).timestamp()
            os.utime(transcript_path, (mtime, mtime))
            activities = scan_copilot_transcripts(Path(temp_dir), since_timestamp="2026-04-21T12:00:00Z")
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["transcript_path"], str(transcript_path))
        self.assertEqual(activities[0]["start_time"], "2026-04-21T14:30:05Z")


if __name__ == "__main__":
    unittest.main()
