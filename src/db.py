from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class Recipient:
    id: int
    phone_number: str
    timezone_name: str
    enabled: bool


@dataclass(frozen=True)
class ScheduleRow:
    id: int
    recipient_id: int
    send_time: str
    is_active: bool


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS recipients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone_number TEXT NOT NULL UNIQUE,
                    timezone_name TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS recipient_schedules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipient_id INTEGER NOT NULL,
                    send_time TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(recipient_id, send_time),
                    FOREIGN KEY(recipient_id) REFERENCES recipients(id)
                );

                CREATE TABLE IF NOT EXISTS sent_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipient_id INTEGER NOT NULL,
                    content_hash TEXT NOT NULL,
                    twilio_sid TEXT,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(recipient_id, content_hash),
                    FOREIGN KEY(recipient_id) REFERENCES recipients(id)
                );

                CREATE TABLE IF NOT EXISTS summary_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_hash TEXT NOT NULL UNIQUE,
                    summary_text TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ai_costs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ym TEXT NOT NULL,
                    usd REAL NOT NULL,
                    tokens_in INTEGER NOT NULL,
                    tokens_out INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS command_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone_number TEXT NOT NULL,
                    command_text TEXT NOT NULL,
                    result_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(tz=timezone.utc).isoformat()

    def get_or_create_recipient(self, phone_number: str, timezone_name: str) -> Recipient:
        now = self._now_iso()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, phone_number, timezone_name, enabled FROM recipients WHERE phone_number = ?",
                (phone_number,),
            ).fetchone()
            if row:
                return Recipient(
                    id=row["id"],
                    phone_number=row["phone_number"],
                    timezone_name=row["timezone_name"],
                    enabled=bool(row["enabled"]),
                )

            cur = conn.execute(
                """
                INSERT INTO recipients(phone_number, timezone_name, enabled, created_at, updated_at)
                VALUES(?, ?, 1, ?, ?)
                """,
                (phone_number, timezone_name, now, now),
            )
            recipient_id = int(cur.lastrowid)
            return Recipient(
                id=recipient_id,
                phone_number=phone_number,
                timezone_name=timezone_name,
                enabled=True,
            )

    def list_recipients(self) -> list[Recipient]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, phone_number, timezone_name, enabled FROM recipients ORDER BY id"
            ).fetchall()
        return [
            Recipient(
                id=row["id"],
                phone_number=row["phone_number"],
                timezone_name=row["timezone_name"],
                enabled=bool(row["enabled"]),
            )
            for row in rows
        ]

    def set_recipient_timezone(self, recipient_id: int, timezone_name: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE recipients SET timezone_name = ?, updated_at = ? WHERE id = ?",
                (timezone_name, self._now_iso(), recipient_id),
            )

    def set_recipient_enabled(self, recipient_id: int, enabled: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE recipients SET enabled = ?, updated_at = ? WHERE id = ?",
                (1 if enabled else 0, self._now_iso(), recipient_id),
            )

    def get_schedules(self, recipient_id: int) -> list[ScheduleRow]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, recipient_id, send_time, is_active
                FROM recipient_schedules
                WHERE recipient_id = ? AND is_active = 1
                ORDER BY send_time
                """,
                (recipient_id,),
            ).fetchall()
        return [
            ScheduleRow(
                id=row["id"],
                recipient_id=row["recipient_id"],
                send_time=row["send_time"],
                is_active=bool(row["is_active"]),
            )
            for row in rows
        ]

    def replace_schedules(self, recipient_id: int, send_times: list[str]) -> None:
        now = self._now_iso()
        with self._connect() as conn:
            conn.execute(
                "UPDATE recipient_schedules SET is_active = 0, updated_at = ? WHERE recipient_id = ?",
                (now, recipient_id),
            )
            for send_time in send_times:
                conn.execute(
                    """
                    INSERT INTO recipient_schedules(recipient_id, send_time, is_active, created_at, updated_at)
                    VALUES(?, ?, 1, ?, ?)
                    ON CONFLICT(recipient_id, send_time) DO UPDATE SET
                        is_active = 1,
                        updated_at = excluded.updated_at
                    """,
                    (recipient_id, send_time, now, now),
                )

    def add_schedule(self, recipient_id: int, send_time: str) -> None:
        now = self._now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO recipient_schedules(recipient_id, send_time, is_active, created_at, updated_at)
                VALUES(?, ?, 1, ?, ?)
                ON CONFLICT(recipient_id, send_time) DO UPDATE SET
                    is_active = 1,
                    updated_at = excluded.updated_at
                """,
                (recipient_id, send_time, now, now),
            )

    def remove_schedule(self, recipient_id: int, send_time: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE recipient_schedules
                SET is_active = 0, updated_at = ?
                WHERE recipient_id = ? AND send_time = ? AND is_active = 1
                """,
                (self._now_iso(), recipient_id, send_time),
            )
            return cur.rowcount > 0

    def lookup_cached_summary(self, article_hash: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT summary_text FROM summary_cache WHERE article_hash = ?",
                (article_hash,),
            ).fetchone()
        if not row:
            return None
        return str(row["summary_text"])

    def save_cached_summary(self, article_hash: str, summary_text: str, model_name: str) -> None:
        now = self._now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO summary_cache(article_hash, summary_text, model_name, created_at)
                VALUES(?, ?, ?, ?)
                ON CONFLICT(article_hash) DO UPDATE SET
                    summary_text = excluded.summary_text,
                    model_name = excluded.model_name,
                    created_at = excluded.created_at
                """,
                (article_hash, summary_text, model_name, now),
            )

    def current_month_ai_spend_usd(self) -> float:
        ym = datetime.now(tz=timezone.utc).strftime("%Y-%m")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(SUM(usd), 0) AS total FROM ai_costs WHERE ym = ?",
                (ym,),
            ).fetchone()
        return float(row["total"])

    def record_ai_cost(self, usd: float, tokens_in: int, tokens_out: int) -> None:
        now = datetime.now(tz=timezone.utc)
        ym = now.strftime("%Y-%m")
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO ai_costs(ym, usd, tokens_in, tokens_out, created_at) VALUES(?, ?, ?, ?, ?)",
                (ym, usd, tokens_in, tokens_out, now.isoformat()),
            )

    def has_sent_content_hash(self, recipient_id: int, content_hash: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM sent_messages WHERE recipient_id = ? AND content_hash = ? AND status = 'sent'",
                (recipient_id, content_hash),
            ).fetchone()
        return row is not None

    def log_send_result(
        self,
        recipient_id: int,
        content_hash: str,
        status: str,
        twilio_sid: str | None = None,
        error_message: str | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sent_messages(recipient_id, content_hash, twilio_sid, status, error_message, created_at)
                VALUES(?, ?, ?, ?, ?, ?)
                ON CONFLICT(recipient_id, content_hash) DO UPDATE SET
                    twilio_sid = excluded.twilio_sid,
                    status = excluded.status,
                    error_message = excluded.error_message,
                    created_at = excluded.created_at
                """,
                (recipient_id, content_hash, twilio_sid, status, error_message, self._now_iso()),
            )

    def log_command(self, phone_number: str, command_text: str, result_text: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO command_audit(phone_number, command_text, result_text, created_at) VALUES(?, ?, ?, ?)",
                (phone_number, command_text, result_text, self._now_iso()),
            )
