import sqlite3
import unittest

from examples.webhook_lab import prepare_inbox, receive, signature


class WebhookTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        prepare_inbox(self.db)
        self.body = b'{"action":"opened","issue":{"number":42}}'
        self.secret = b"local-test-fixture"
        self.headers = {
            "X-Hub-Signature-256": signature(self.secret, self.body),
            "X-GitHub-Event": "issues",
            "X-GitHub-Delivery": "example-id",
        }

    def test_github_signature_vector(self):
        expected = "sha256=757107ea0eb2509fc211221cce984b8a37570b6d7586c22c46f4379c8b043e17"
        self.assertEqual(signature(b"It's a Secret to Everybody", b"Hello, World!"), expected)

    def test_redelivery_adds_one_row(self):
        self.assertEqual(receive(self.db, self.secret, self.headers, self.body), "accepted")
        self.assertEqual(receive(self.db, self.secret, self.headers, self.body), "duplicate")
        self.assertEqual(self.db.execute("SELECT * FROM inbox").fetchall(), [("example-id", 42)])

    def test_invalid_signature_leaves_inbox_empty(self):
        for supplied in ["", "invalid", self.headers["X-Hub-Signature-256"]]:
            with self.subTest(supplied=supplied):
                headers = {**self.headers, "X-Hub-Signature-256": supplied}
                self.assertEqual(receive(self.db, self.secret, headers, self.body + b" "), "invalid signature")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM inbox").fetchone(), (0,))

    def test_closed_issue_is_ignored(self):
        body = b'{"action":"closed","issue":{"number":42}}'
        headers = {**self.headers, "X-Hub-Signature-256": signature(self.secret, body)}
        self.assertEqual(receive(self.db, self.secret, headers, body), "ignored action")
