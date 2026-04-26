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

from resume_pointers.config import reset_config_cache  # noqa: E402
from resume_pointers.sources import build_source_spec, iter_enabled_sources  # noqa: E402


class SourceRegistryTests(unittest.TestCase):
    def test_build_source_spec_for_generic_source_uses_convention(self) -> None:
        spec = build_source_spec("cursor")
        self.assertEqual(spec.adapter, "generic")
        self.assertEqual(spec.path_setting, "cursor_history")

    def test_iter_enabled_sources_uses_temp_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            source_dir = Path(temp_dir) / "cursor"
            source_dir.mkdir()
            config_path.write_text(
                json.dumps(
                    {
                        "paths": {
                            "cursor_history": str(source_dir),
                        },
                        "sources": {
                            "enabled": ["cursor"],
                        },
                    }
                )
            )
            original = os.environ.get("RESUME_POINTERS_CONFIG")
            os.environ["RESUME_POINTERS_CONFIG"] = str(config_path)
            reset_config_cache()
            try:
                specs = iter_enabled_sources()
            finally:
                if original is None:
                    os.environ.pop("RESUME_POINTERS_CONFIG", None)
                else:
                    os.environ["RESUME_POINTERS_CONFIG"] = original
                reset_config_cache()

        self.assertEqual(len(specs), 1)
        self.assertEqual(specs[0].name, "cursor")
        self.assertEqual(specs[0].base_dir, source_dir.resolve())


if __name__ == "__main__":
    unittest.main()
