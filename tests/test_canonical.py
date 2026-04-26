import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from resume_pointers.canonical import (  # noqa: E402
    add_project_note,
    add_skill_topic,
    ensure_source_checkpoint,
    get_project,
    get_skill,
    get_source_checkpoint,
    load_canonical_store,
    search_resume_bullets,
    update_source_checkpoint,
)


class CanonicalHelperTests(unittest.TestCase):
    def test_get_project_returns_expected_project(self) -> None:
        store = load_canonical_store()
        project = get_project(store, "gpfslim")
        self.assertIsNotNone(project)
        self.assertEqual(project["name"], "gpfslim")

    def test_get_skill_returns_expected_skill(self) -> None:
        store = load_canonical_store()
        skill = get_skill(store, "GPFS")
        self.assertIsNotNone(skill)
        self.assertEqual(skill["name"], "GPFS")

    def test_search_resume_bullets_filters_by_role(self) -> None:
        store = load_canonical_store()
        results = search_resume_bullets(store, query="mongodb", role="Analyst")
        self.assertTrue(results)
        self.assertTrue(all(item["role"] == "Analyst" for item in results))

    def test_add_project_note_creates_new_project_when_missing(self) -> None:
        store = load_canonical_store()
        add_project_note(
            store,
            project_name="Temp Project",
            project_path="/tmp/temp-project",
            section="features",
            note="Created a safe project note through the canonical helper.",
        )
        project = get_project(store, "Temp Project")
        self.assertIsNotNone(project)
        self.assertIn("Created a safe project note", project["features"][0])

    def test_add_skill_topic_creates_new_skill_when_missing(self) -> None:
        store = load_canonical_store()
        add_skill_topic(
            store,
            skill_name="Temp Skill",
            category="fundamentals",
            topic="core concepts",
        )
        skill = get_skill(store, "Temp Skill")
        self.assertIsNotNone(skill)
        self.assertIn("core concepts", skill["categories"]["fundamentals"])

    def test_source_checkpoint_can_be_created_and_updated(self) -> None:
        store = load_canonical_store()
        checkpoint = ensure_source_checkpoint(store, "temp-source")
        self.assertEqual(checkpoint["last_seen_timestamp"], "")
        update_source_checkpoint(
            store,
            source_name="temp-source",
            last_seen_timestamp="2026-04-21T10:00:00Z",
            last_seen_path="/tmp/example.jsonl",
            imported_count=2,
            note="incremental import enabled",
        )
        updated = get_source_checkpoint(store, "temp-source")
        self.assertIsNotNone(updated)
        self.assertEqual(updated["imported_count"], 2)
        self.assertEqual(updated["last_seen_path"], "/tmp/example.jsonl")


if __name__ == "__main__":
    unittest.main()
