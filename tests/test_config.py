import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from resume_pointers.config import get_path_setting, load_config, source_enabled  # noqa: E402


class ConfigTests(unittest.TestCase):
    def test_load_config_exposes_enabled_sources(self) -> None:
        config = load_config()
        self.assertIn("copilot", config["sources"]["enabled"])
        self.assertTrue(source_enabled("codex"))

    def test_output_dir_resolves_inside_repo(self) -> None:
        output_dir = get_path_setting("output_dir")
        self.assertEqual(output_dir, ROOT / "generated")


if __name__ == "__main__":
    unittest.main()
