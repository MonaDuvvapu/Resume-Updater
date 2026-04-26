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

from resume_pointers.mcp_server import handle_request  # noqa: E402
from resume_pointers.paths import CANONICAL_STORE  # noqa: E402


class McpServerTests(unittest.TestCase):
    def _temp_store(self) -> Path:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        temp_store = Path(temp_dir.name) / "canonical_store.json"
        shutil.copyfile(CANONICAL_STORE, temp_store)
        return temp_store

    def test_initialize_returns_tool_capability(self) -> None:
        response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, self._temp_store())
        self.assertIsNotNone(response)
        self.assertEqual(response["result"]["serverInfo"]["name"], "resume-pointers")
        self.assertIn("tools", response["result"]["capabilities"])

    def test_tools_list_includes_expected_tools(self) -> None:
        response = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, self._temp_store())
        tool_names = {tool["name"] for tool in response["result"]["tools"]}
        self.assertIn("list_projects", tool_names)
        self.assertIn("search_evidence", tool_names)

    def test_get_project_tool_returns_project(self) -> None:
        response = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "get_project", "arguments": {"name": "gpfslim"}},
            },
            self._temp_store(),
        )
        payload = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual(payload["name"], "gpfslim")

    def test_search_evidence_returns_matches(self) -> None:
        response = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "search_evidence", "arguments": {"query": "kubernetes", "limit": 5}},
            },
            self._temp_store(),
        )
        payload = json.loads(response["result"]["content"][0]["text"])
        self.assertTrue(payload)

    def test_unknown_tool_returns_error(self) -> None:
        response = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "missing_tool", "arguments": {}},
            },
            self._temp_store(),
        )
        self.assertEqual(response["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
