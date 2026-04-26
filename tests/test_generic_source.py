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

from resume_pointers.generic_source import scan_generic_transcripts  # noqa: E402


class GenericSourceTests(unittest.TestCase):
    def test_scan_generic_transcripts_extracts_project_activity(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            transcript_path = Path(temp_dir) / "session.json"
            transcript_path.write_text(
                json.dumps(
                    {
                        "timestamp": "2026-04-21T12:00:00Z",
                        "messages": [{"role": "user", "content": "Please summarize this project work."}],
                        "workspacePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo",
                        "filePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/app.py",
                    }
                )
            )
            activities = scan_generic_transcripts(Path(temp_dir))
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["project_name"], "demo")
        self.assertIn("summarize this project work", activities[0]["summary"].lower())

    def test_scan_generic_transcripts_respects_since_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            old_path = Path(temp_dir) / "old.json"
            new_path = Path(temp_dir) / "new.json"
            old_path.write_text(
                json.dumps(
                    {
                        "timestamp": "2026-04-20T12:00:00Z",
                        "filePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/old.py",
                    }
                )
            )
            new_path.write_text(
                json.dumps(
                    {
                        "timestamp": "2026-04-21T12:00:00Z",
                        "message": "Newer work.",
                        "filePath": "/Users/sduvvapu/Library/CloudStorage/OneDrive-St.JudeChildren'sResearchHospital/Desktop/Projects/Dec 2025/demo/src/new.py",
                    }
                )
            )
            old_mtime = datetime(2026, 4, 20, 12, 0, tzinfo=timezone.utc).timestamp()
            new_mtime = datetime(2026, 4, 21, 12, 0, tzinfo=timezone.utc).timestamp()
            os.utime(old_path, (old_mtime, old_mtime))
            os.utime(new_path, (new_mtime, new_mtime))
            activities = scan_generic_transcripts(Path(temp_dir), since_timestamp="2026-04-20T18:00:00Z")
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]["transcript_path"], str(new_path))


if __name__ == "__main__":
    unittest.main()
