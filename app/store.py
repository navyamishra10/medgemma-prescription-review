from __future__ import annotations
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.schema import PrescriptionRecord, ReviewStatus


CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS records (
    record_id  TEXT PRIMARY KEY,
    source_file TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'pending',
    data       TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
"""


class ReviewStore:
    """SQLite-backed store for prescription review records.

    All records are serialised as JSON in a single `records` table.
    Uses ON CONFLICT upsert so re-running the pipeline updates existing records.
    Swap this class for a Postgres or Cosmos DB client without changing the pipeline.
    """

    def __init__(self, db_path: str | Path = "data/reviews.db"):
        """Create or open the SQLite database at db_path."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def save(self, record: PrescriptionRecord) -> None:
        """Insert or update a record (upsert by record_id)."""
        now = _now()
        with self._connect() as con:
            con.execute(
                """
                INSERT INTO records (record_id, source_file, status, data, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(record_id) DO UPDATE SET
                    data       = excluded.data,
                    status     = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (
                    record.record_id,
                    record.source_file,
                    record.review.status.value,
                    record.model_dump_json(),
                    now,
                    now,
                ),
            )

    def get(self, record_id: str) -> Optional[PrescriptionRecord]:
        """Return a record by ID, or None if not found."""
        with self._connect() as con:
            row = con.execute(
                "SELECT data FROM records WHERE record_id = ?", (record_id,)
            ).fetchone()
        if row is None:
            return None
        return PrescriptionRecord.model_validate_json(row[0])

    def update_review(
        self,
        record_id: str,
        status: ReviewStatus,
        notes: Optional[str] = None,
    ) -> bool:
        """Update review status and notes; sets reviewed_at to now. Returns False if not found."""
        record = self.get(record_id)
        if record is None:
            return False
        record.review.status = status
        record.review.reviewer_notes = notes
        record.review.reviewed_at = datetime.now(timezone.utc)
        with self._connect() as con:
            con.execute(
                "UPDATE records SET data = ?, status = ?, updated_at = ? WHERE record_id = ?",
                (record.model_dump_json(), status.value, _now(), record_id),
            )
        return True

    def list_all(self) -> list[PrescriptionRecord]:
        """Return all records ordered by creation time."""
        with self._connect() as con:
            rows = con.execute("SELECT data FROM records ORDER BY created_at").fetchall()
        return [PrescriptionRecord.model_validate_json(r[0]) for r in rows]

    def list_by_status(self, status: ReviewStatus) -> list[PrescriptionRecord]:
        """Return records filtered by review status, ordered by creation time."""
        with self._connect() as con:
            rows = con.execute(
                "SELECT data FROM records WHERE status = ? ORDER BY created_at",
                (status.value,),
            ).fetchall()
        return [PrescriptionRecord.model_validate_json(r[0]) for r in rows]

    def delete(self, record_id: str) -> bool:
        """Delete a record by ID. Returns False if not found."""
        with self._connect() as con:
            cur = con.execute("DELETE FROM records WHERE record_id = ?", (record_id,))
        return cur.rowcount > 0

    def count(self) -> int:
        """Return the total number of records in the store."""
        with self._connect() as con:
            return con.execute("SELECT COUNT(*) FROM records").fetchone()[0]

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _init(self) -> None:
        with self._connect() as con:
            con.execute(CREATE_TABLE)

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
