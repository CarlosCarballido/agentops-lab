"""Reproduce consent and trace failures in memory without touching the live DB."""
import copy
import json
import sqlite3
import unittest

from audit_stack import audit, inspect_run, read


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE runs(id TEXT PRIMARY KEY, body TEXT)")
        self.db.execute("CREATE TABLE tickets(id TEXT, run TEXT, snapshot TEXT)")
        self.run = read("baseline/stack")["run"]
        self.snapshot = copy.deepcopy(self.run)
        self.snapshot["state"] = "confirmed"
        self.snapshot["events"] = self.snapshot["events"][:-2]
        self.snapshot.pop("ticket")

    def insert(self):
        self.db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)",
                        (self.run["id"], json.dumps(self.run)))
        self.db.execute("INSERT INTO tickets VALUES (?,?,?)",
                        (self.run["ticket"], self.run["id"], json.dumps(self.snapshot)))

    def inspect(self):
        return inspect_run(self.db, self.run["id"], self.run["ticket"])

    def test_repeat_cannot_create_a_second_row(self):
        self.insert()
        self.assertEqual(self.inspect(), self.run)
        self.insert()
        with self.assertRaisesRegex(RuntimeError, "ticket count"):
            self.inspect()

    def test_changed_approved_fields(self):
        self.snapshot["fields"]["place"] = "Different location"
        self.insert()
        with self.assertRaisesRegex(RuntimeError, "Approval mismatch"):
            self.inspect()

    def test_ack_of_another_version(self):
        self.run["events"][-1]["version"] -= 1
        self.insert()
        with self.assertRaisesRegex(RuntimeError, "confirmation sequence"):
            self.inspect()

    def test_stale_browser_evidence(self):
        evaluation = read("baseline/evaluation-stack")
        browser = read("baseline/browser-n8n")
        evaluation["start"] = browser["run"]["events"][0]["time"]
        with self.assertRaisesRegex(RuntimeError, "out of order"):
            audit(self.db, read("baseline/stack"), evaluation, browser, read("baseline/mcp-stack"))
