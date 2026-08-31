'''SQLite ledger for JSON formatting backups.'''
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS backups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    backup TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    recorded_at TEXT NOT NULL
)
'''


class BackupLedger:
    def __init__(self, db_path: str | Path):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(SCHEMA)
        self._conn.commit()

    def record(self, source: str | Path, backup: str | Path, byte_count: int) -> None:
        self._conn.execute(
            'INSERT INTO backups (source, backup, bytes, recorded_at) VALUES (?, ?, ?, ?)',
            (str(source), str(backup), byte_count, datetime.now(timezone.utc).isoformat(timespec='seconds')),
        )
        self._conn.commit()

    def recent(self, limit: int = 10) -> list[tuple[str, str, int, str]]:
        if limit < 1:
            return []
        rows = self._conn.execute(
            'SELECT source, backup, bytes, recorded_at FROM backups ORDER BY id DESC LIMIT ?',
            (limit,),
        ).fetchall()
        return [(str(source), str(backup), int(byte_count), str(recorded_at)) for source, backup, byte_count, recorded_at in rows]

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> 'BackupLedger':
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
