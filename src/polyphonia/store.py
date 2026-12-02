"""SQLite 调度账本 / SQLite dispatch ledger."""

import json
import os
import sqlite3
from contextlib import contextmanager
from dataclasses import fields
from pathlib import Path
from threading import RLock

from .models import DispatchRecord

FIELDS = tuple(field.name for field in fields(DispatchRecord))
JSON_FIELDS = {"policy", "metadata", "error"}


class DispatchStore:
    """以独立事务保护每次写入 / Protect each write with a dedicated transaction."""

    def __init__(self, db_path=None):
        self.path = Path(db_path or os.getenv("POLYPHONIA_DB") or "~/.local/share/polyphonia/ledger.sqlite").expanduser()
        self._lock = RLock()

    @contextmanager
    def _connect(self, write=False):
        with self._lock:
            if write:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                # 新账本包含任务内容，默认仅允许所有者读写 / New ledgers contain task content and are private to the owner.
                if not self.path.exists():
                    try:
                        fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                    except FileExistsError:
                        pass
                    else:
                        os.close(fd)
            elif not self.path.is_file():
                yield None
                return
            db = sqlite3.connect(self.path, timeout=10)
            db.row_factory = sqlite3.Row
            try:
                with db:
                    if write:
                        columns = ", ".join(f"{key} TEXT" for key in FIELDS[1:])
                        db.execute(f"CREATE TABLE IF NOT EXISTS dispatches (dispatch_id TEXT PRIMARY KEY, {columns})")
                    if write or db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dispatches'"
                    ).fetchone():
                        yield db
                    else:
                        yield None
            finally:
                db.close()

    @staticmethod
    def _decode(row) -> DispatchRecord | None:
        if row is None:
            return None
        data = dict(row)
        for field in JSON_FIELDS:
            data[field] = json.loads(data[field])
        return DispatchRecord.from_dict(data)

    @staticmethod
    def _encode(record: DispatchRecord) -> dict:
        data = record.to_dict()
        for field in JSON_FIELDS:
            data[field] = json.dumps(data[field], ensure_ascii=False)
        return data

    def create(self, record: DispatchRecord) -> DispatchRecord:
        with self._connect(write=True) as db:
            values = ", ".join(f":{key}" for key in FIELDS)
            db.execute(f"INSERT INTO dispatches ({', '.join(FIELDS)}) VALUES ({values})", self._encode(record))
        return record

    def update(self, record: DispatchRecord, expected_status: str | None = None) -> DispatchRecord:
        with self._connect(write=True) as db:
            assignments = ", ".join(f"{key} = :{key}" for key in FIELDS[1:])
            data = {**self._encode(record), "expected": expected_status}
            db.execute(
                f"UPDATE dispatches SET {assignments} WHERE dispatch_id = :dispatch_id "
                "AND (:expected IS NULL OR status = :expected)", data,
            )
            updated = self._decode(db.execute(
                "SELECT * FROM dispatches WHERE dispatch_id = ?", (record.dispatch_id,),
            ).fetchone())
            if updated is None:
                raise KeyError(record.dispatch_id)
            return updated

    def get(self, dispatch_id: str) -> DispatchRecord | None:
        with self._connect() as db:
            if db is None:
                return None
            return self._decode(db.execute(
                "SELECT * FROM dispatches WHERE dispatch_id = ?", (dispatch_id,),
            ).fetchone())

    def list_recent(self, limit: int = 50) -> list[DispatchRecord]:
        if type(limit) is not int or limit < 0:
            raise ValueError("limit must be a non-negative integer")
        with self._connect() as db:
            if db is None:
                return []
            return [self._decode(row) for row in db.execute(
                "SELECT * FROM dispatches ORDER BY created_at DESC, dispatch_id DESC LIMIT ?", (limit,),
            )]
