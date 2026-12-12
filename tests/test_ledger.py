import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import ledger  # noqa: E402


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "ledger.json")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *argv):
        with redirect_stdout(io.StringIO()):
            ledger.main(list(argv))

    def load(self):
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def test_init_creates_slots(self):
        self.run_cli("init", self.path, "--campaign", "demo", "--slots", "build,audit")
        data = self.load()
        self.assertEqual(data["campaign"], "demo")
        self.assertEqual([s["id"] for s in data["slots"]], ["build", "audit"])

    def test_add_claim_done_cycle(self):
        self.run_cli("init", self.path, "--campaign", "demo", "--slots", "build")
        self.run_cli("add", self.path, "build", "--goal", "port foo", "--gate", "T2 green")
        self.run_cli("claim", self.path, "build", "b1", "--agent", "ses_1")
        baton = self.load()["slots"][0]["batons"][0]
        self.assertEqual(baton["status"], "in_progress")
        self.assertEqual(baton["agent"], "ses_1")
        self.run_cli("done", self.path, "build", "b1", "--evidence", "commit abc")
        baton = self.load()["slots"][0]["batons"][0]
        self.assertEqual(baton["status"], "done")
        self.assertEqual(baton["evidence"], "commit abc")

    def test_one_live_agent_per_slot(self):
        self.run_cli("init", self.path, "--campaign", "demo", "--slots", "build")
        self.run_cli("add", self.path, "build", "--goal", "a")
        self.run_cli("add", self.path, "build", "--goal", "b")
        self.run_cli("claim", self.path, "build", "b1")
        with self.assertRaises(SystemExit):
            self.run_cli("claim", self.path, "build", "b2")

    def test_validate_flags_done_without_evidence(self):
        data = {"slots": [{"id": "s", "batons": [{"id": "b1", "status": "done"}]}]}
        errors = ledger.validate_ledger(data)
        self.assertTrue(any("done without evidence" in e for e in errors))

    def test_validate_flags_pruned_without_reason(self):
        data = {"slots": [{"id": "s", "batons": [{"id": "b1", "status": "pruned"}]}]}
        errors = ledger.validate_ledger(data)
        self.assertTrue(any("pruned without reason" in e for e in errors))

    def test_validate_flags_two_live_agents(self):
        data = {"slots": [{"id": "s", "batons": [
            {"id": "b1", "status": "in_progress"},
            {"id": "b2", "status": "in_progress"},
        ]}]}
        errors = ledger.validate_ledger(data)
        self.assertTrue(any("live agents" in e for e in errors))

    def test_next_lists_queued_baton(self):
        self.run_cli("init", self.path, "--campaign", "demo", "--slots", "build")
        self.run_cli("add", self.path, "build", "--goal", "port foo")
        out = io.StringIO()
        with redirect_stdout(out):
            ledger.main(["next", self.path])
        self.assertIn("b1: port foo", out.getvalue())

    def test_valid_ledger_passes_validation(self):
        self.run_cli("init", self.path, "--campaign", "demo", "--slots", "build")
        self.run_cli("add", self.path, "build", "--goal", "port foo")
        self.run_cli("claim", self.path, "build", "b1")
        self.run_cli("done", self.path, "build", "b1", "--evidence", "commit abc")
        self.assertEqual(ledger.validate_ledger(self.load()), [])


if __name__ == "__main__":
    unittest.main()
