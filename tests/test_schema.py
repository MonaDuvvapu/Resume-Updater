import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from resume_pointers.paths import CANONICAL_STORE  # noqa: E402
from resume_pointers.schema import SchemaValidationError, validate_canonical_store  # noqa: E402
from resume_pointers.store import load_json  # noqa: E402


class SchemaValidationTests(unittest.TestCase):
    def test_canonical_store_validates(self) -> None:
        payload = load_json(CANONICAL_STORE)
        result = validate_canonical_store(payload)
        self.assertEqual(result["metadata"]["owner"], "Sai Mona Duvvapu")
        self.assertIn("source_checkpoints", result)

    def test_missing_resume_fails_validation(self) -> None:
        payload = load_json(CANONICAL_STORE)
        del payload["resume"]
        with self.assertRaises(SchemaValidationError):
            validate_canonical_store(payload)


if __name__ == "__main__":
    unittest.main()
