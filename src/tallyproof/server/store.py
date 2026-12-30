"""SQLite storage. Uploads are never changed; review actions are appended to a log.

Each log entry carries the hash of the one before it, so an edit or a removal in
the middle of the log is detected. Removing the newest entries is not detected,
and the log is not signed: someone who can write the database file can also
rebuild the whole chain.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

Action = Literal["upload", "confirm", "correct"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    pdf BLOB NOT NULL,
    extraction TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    at TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    action TEXT NOT NULL,
    field TEXT,
    old TEXT,
    new TEXT,
    hash TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
    BEGIN SELECT RAISE(ABORT, 'the audit log is append only'); END;
CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
    BEGIN SELECT RAISE(ABORT, 'the audit log is append only'); END;
CREATE TRIGGER IF NOT EXISTS documents_no_update BEFORE UPDATE ON documents
    BEGIN SELECT RAISE(ABORT, 'uploads are never changed'); END;
"""


@dataclass(frozen=True)
class Stored:
    id: int
    name: str
    created_at: str
    extraction: str


@dataclass(frozen=True)
class Event:
    id: int
    at: str
    reviewer: str
    action: Action
    field: str | None
    old: str | None
    new: str | None
    hash: str


def _digest(previous: str, *parts: object) -> str:
    payload = json.dumps([previous, *parts], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        with self._connect() as db:
            db.executescript(_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, name: str, pdf: bytes, extraction: str) -> int:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute(
                "INSERT INTO documents (name, created_at, pdf, extraction) VALUES (?, ?, ?, ?)",
                (name, _now(), pdf, extraction),
            )
            document_id = cursor.lastrowid
            assert document_id is not None
            fingerprint = hashlib.sha256(pdf + extraction.encode()).hexdigest()
            self._append(db, document_id, "", "upload", None, None, fingerprint)
        return document_id

    def documents(self) -> list[Stored]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT id, name, created_at, extraction FROM documents ORDER BY id DESC"
            ).fetchall()
        return [Stored(*row) for row in rows]

    def get(self, document_id: int) -> Stored | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT id, name, created_at, extraction FROM documents WHERE id = ?",
                (document_id,),
            ).fetchone()
        return Stored(*row) if row else None

    def pdf(self, document_id: int) -> bytes | None:
        with self._connect() as db:
            row = db.execute("SELECT pdf FROM documents WHERE id = ?", (document_id,)).fetchone()
        return bytes(row[0]) if row else None

    def record(
        self,
        document_id: int,
        reviewer: str,
        action: Action,
        field: str,
        decide: Callable[[list[Event]], tuple[str, str]],
    ) -> None:
        """Append an action. ``decide`` returns the old and new value.

        It sees the log inside the same write transaction, so two reviewers cannot
        both act on the same value. Whatever it raises leaves the log unchanged.
        """
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            old, new = decide(self._events(db, document_id))
            self._append(db, document_id, reviewer, action, field, old, new)

    def events(self, document_id: int) -> list[Event]:
        with self._connect() as db:
            return self._events(db, document_id)

    def _events(self, db: sqlite3.Connection, document_id: int) -> list[Event]:
        rows = db.execute(
            "SELECT id, at, reviewer, action, field, old, new, hash FROM events "
            "WHERE document_id = ? ORDER BY id",
            (document_id,),
        ).fetchall()
        return [Event(*row) for row in rows]

    def intact(self, document_id: int) -> bool:
        """Whether every log entry still matches the chain of hashes."""
        previous = ""
        events = self.events(document_id)
        for e in events:
            expected = _digest(
                previous, document_id, e.at, e.reviewer, e.action, e.field, e.old, e.new
            )
            if e.hash != expected:
                return False
            previous = e.hash
        stored, pdf = self.get(document_id), self.pdf(document_id)
        if not events or stored is None or pdf is None:
            return False
        return events[0].new == hashlib.sha256(pdf + stored.extraction.encode()).hexdigest()

    def _append(
        self,
        db: sqlite3.Connection,
        document_id: int,
        reviewer: str,
        action: Action,
        field: str | None,
        old: str | None,
        new: str | None,
    ) -> None:
        row = db.execute(
            "SELECT hash FROM events WHERE document_id = ? ORDER BY id DESC LIMIT 1",
            (document_id,),
        ).fetchone()
        at = _now()
        digest = _digest(row[0] if row else "", document_id, at, reviewer, action, field, old, new)
        db.execute(
            "INSERT INTO events (document_id, at, reviewer, action, field, old, new, hash) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (document_id, at, reviewer, action, field, old, new, digest),
        )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
