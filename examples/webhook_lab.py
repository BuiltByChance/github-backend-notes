"""Offline model of an issues.opened webhook consumer. Run with -m examples.webhook_lab."""

import hmac
import json
import secrets
import sqlite3
from contextlib import closing


def signature(secret, body):
    return "sha256=" + hmac.digest(secret, body, "sha256").hex()


def prepare_inbox(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS inbox "
        "(delivery_id TEXT PRIMARY KEY, issue_number INTEGER NOT NULL)"
    )


def receive(db, secret, headers, body):
    supplied = headers.get("X-Hub-Signature-256", "")
    if not supplied.isascii() or not hmac.compare_digest(signature(secret, body), supplied):
        return "invalid signature"

    if headers.get("X-GitHub-Event") != "issues":
        return "ignored event"
    payload = json.loads(body)
    if payload.get("action") != "opened":
        return "ignored action"
    with db:
        inserted = db.execute(
            "INSERT INTO inbox (delivery_id, issue_number) VALUES (?, ?) "
            "ON CONFLICT(delivery_id) DO NOTHING",
            (headers["X-GitHub-Delivery"], payload["issue"]["number"]),
        )
    return "accepted" if inserted.rowcount == 1 else "duplicate"


def main():
    body = b'{"action":"opened","issue":{"number":42}}'
    secret = secrets.token_bytes(32)
    headers = {
        "X-Hub-Signature-256": signature(secret, body),
        "X-GitHub-Event": "issues",
        "X-GitHub-Delivery": "demo-42",
    }
    with closing(sqlite3.connect(":memory:")) as db:
        prepare_inbox(db)
        print("first:", receive(db, secret, headers, body))
        print("redelivery:", receive(db, secret, headers, body))
        print("changed bytes:", receive(db, secret, headers, body + b"\n"))
        ping_body = b'{"zen":"demo"}'
        ping = {**headers, "X-GitHub-Event": "ping", "X-Hub-Signature-256": signature(secret, ping_body)}
        print("ping:", receive(db, secret, ping, ping_body))
        print("inbox:", db.execute("SELECT delivery_id, issue_number FROM inbox").fetchall())


if __name__ == "__main__":
    main()
