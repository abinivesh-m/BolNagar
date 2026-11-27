"""SQLite persistence for BolNagar.

One file, no server, no key. Every function opens a short-lived
connection so the app is safe under uvicorn's thread pool.
"""
from __future__ import annotations

import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Optional

DB_PATH = Path(os.environ.get("BOLNAGAR_DB", Path(__file__).resolve().parent.parent / "data" / "bolnagar.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS complaints (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    ref            TEXT UNIQUE NOT NULL,
    phone          TEXT,
    language       TEXT NOT NULL DEFAULT 'en',
    transcript     TEXT NOT NULL,
    category       TEXT NOT NULL,
    area           TEXT NOT NULL,
    duration_hours INTEGER,
    severity       TEXT NOT NULL DEFAULT 'normal',
    status         TEXT NOT NULL DEFAULT 'filed',
    channel        TEXT NOT NULL DEFAULT 'voice',
    created_at     TEXT NOT NULL,
    due_at         TEXT NOT NULL,
    resolved_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_complaints_ref ON complaints(ref);
CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status);

CREATE TABLE IF NOT EXISTS sms_outbox (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_ref TEXT NOT NULL,
    phone        TEXT,
    body         TEXT NOT NULL,
    created_at   TEXT NOT NULL
);
"""

# Crockford-style alphabet: no I, L, O, U so a spoken reference is unambiguous.
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat()


def new_ref() -> str:
    body = "".join(secrets.choice(ALPHABET) for _ in range(6))
    return f"BN-{body}"


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def _row_to_dict(row: sqlite3.Row) -> dict:
    return {k: row[k] for k in row.keys()}


def create_complaint(
    *,
    transcript: str,
    category: str,
    area: str,
    language: str = "en",
    phone: str = "",
    duration_hours: Optional[int] = None,
    severity: str = "normal",
    channel: str = "voice",
    sla_hours: int = 48,
) -> dict:
    created = now()
    due = created + timedelta(hours=sla_hours)
    ref = new_ref()
    with connect() as conn:
        for _ in range(5):
            try:
                conn.execute(
                    """INSERT INTO complaints
                       (ref, phone, language, transcript, category, area, duration_hours,
                        severity, status, channel, created_at, due_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (ref, phone, language, transcript, category, area, duration_hours,
                     severity, "filed", channel, iso(created), iso(due)),
                )
                break
            except sqlite3.IntegrityError:
                ref = new_ref()
        row = conn.execute("SELECT * FROM complaints WHERE ref = ?", (ref,)).fetchone()
        return _row_to_dict(row)


def get_by_ref(ref: str) -> Optional[dict]:
    with connect() as conn:
        row = conn.execute("SELECT * FROM complaints WHERE ref = ?", (ref.strip().upper(),)).fetchone()
        return _row_to_dict(row) if row else None


def find_by_phone(phone: str) -> list[dict]:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 6:
        return []
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM complaints WHERE replace(replace(phone,' ',''),'-','') LIKE ? ORDER BY id DESC LIMIT 20",
            (f"%{digits[-6:]}%",),
        ).fetchall()
        return [_row_to_dict(r) for r in rows]


def duplicate_count(category: str, area: str, days: int = 7) -> int:
    """How many people already reported the same issue in the same place."""
    since = iso(now() - timedelta(days=days))
    with connect() as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS c FROM complaints
               WHERE category = ? AND lower(area) = lower(?) AND created_at >= ?""",
            (category, area.strip(), since),
        ).fetchone()
        return int(row["c"])


def hotspot_coords(area: str) -> tuple[float, float]:
    """Deterministic schematic position for an area, so the map never jumps."""
    import hashlib

    digest = hashlib.sha256(area.strip().lower().encode("utf-8")).hexdigest()
    x = 8 + (int(digest[:4], 16) % 8400) / 100.0   # 8..92 (%)
    y = 12 + (int(digest[4:8], 16) % 7600) / 100.0  # 12..88 (%)
    return round(x, 1), round(y, 1)



def set_status(ref: str, status: str) -> Optional[dict]:
    with connect() as conn:
        conn.execute(
            """UPDATE complaints
                  SET status = ?,
                      resolved_at = CASE WHEN ? = 'resolved'
                                         THEN COALESCE(resolved_at, ?)
                                         ELSE NULL END
                WHERE ref = ?""",
            (status, status, iso(now()), ref.strip().upper()),
        )
        row = conn.execute("SELECT * FROM complaints WHERE ref = ?", (ref.strip().upper(),)).fetchone()
        return _row_to_dict(row) if row else None


def list_complaints(status: Optional[str] = None, area: Optional[str] = None,
                    limit: int = 200) -> list[dict]:
    clauses, params = [], []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if area:
        clauses.append("lower(area) = lower(?)")
        params.append(area.strip())
    where = f"WHERE {' AND '.join(clauses)} " if clauses else ""
    params.append(limit)
    with connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM complaints {where}ORDER BY id DESC LIMIT ?", tuple(params)
        ).fetchall()
        return [_row_to_dict(r) for r in rows]


def add_sms(complaint_ref: str, phone: str, body: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO sms_outbox (complaint_ref, phone, body, created_at) VALUES (?,?,?,?)",
            (complaint_ref, phone, body, iso(now())),
        )


def recent_sms(limit: int = 10) -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM sms_outbox ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [_row_to_dict(r) for r in rows]


def summary() -> dict:
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) AS c FROM complaints").fetchone()["c"]
        by_status = {
            r["status"]: r["c"]
            for r in conn.execute("SELECT status, COUNT(*) AS c FROM complaints GROUP BY status").fetchall()
        }
        by_category = [
            {"category": r["category"], "count": r["c"]}
            for r in conn.execute(
                "SELECT category, COUNT(*) AS c FROM complaints GROUP BY category ORDER BY c DESC"
            ).fetchall()
        ]
        by_area = [
            {"area": r["area"], "count": r["c"]}
            for r in conn.execute(
                "SELECT area, COUNT(*) AS c FROM complaints GROUP BY area ORDER BY c DESC LIMIT 6"
            ).fetchall()
        ]
        hotspots = [
            {
                "area": r["area"],
                "count": r["c"],
                "urgent": int(r["u"] or 0),
                "x": hotspot_coords(r["area"])[0],
                "y": hotspot_coords(r["area"])[1],
            }
            for r in conn.execute(
                """SELECT area, COUNT(*) AS c,
                          SUM(CASE WHEN severity = 'urgent' AND status != 'resolved' THEN 1 ELSE 0 END) AS u
                   FROM complaints GROUP BY area ORDER BY c DESC LIMIT 14"""
            ).fetchall()
        ]
        by_language = [
            {"language": r["language"], "count": r["c"]}
            for r in conn.execute(
                "SELECT language, COUNT(*) AS c FROM complaints GROUP BY language ORDER BY c DESC"
            ).fetchall()
        ]
        voice = conn.execute(
            "SELECT COUNT(*) AS c FROM complaints WHERE channel = 'voice'"
        ).fetchone()["c"]
        resolved = conn.execute(
            """SELECT AVG(julianday(resolved_at) - julianday(created_at)) * 24 AS h
               FROM complaints WHERE resolved_at IS NOT NULL"""
        ).fetchone()["h"]
        urgent = conn.execute(
            "SELECT COUNT(*) AS c FROM complaints WHERE severity = 'urgent' AND status != 'resolved'"
        ).fetchone()["c"]
        overdue = conn.execute(
            "SELECT COUNT(*) AS c FROM complaints WHERE status != 'resolved' AND due_at < ?",
            (iso(now()),),
        ).fetchone()["c"]

    return {
        "total": total,
        "open": total - by_status.get("resolved", 0),
        "urgent_open": urgent,
        "overdue": overdue,
        "voice_share": round((voice / total) * 100, 1) if total else 0.0,
        "avg_resolution_hours": round(resolved, 1) if resolved else None,
        "by_status": by_status,
        "by_category": by_category,
        "by_area": by_area,
        "hotspots": hotspots,
        "by_language": by_language,
    }


def seed() -> int:
    """Insert a small realistic dataset for the demo dashboard."""
    samples: Iterable[dict] = [
        dict(transcript="No water in our street for three days", category="water",
             area="Gandhi Street", language="en", duration_hours=72, severity="urgent",
             channel="voice", sla_hours=24),
        dict(transcript="Street light not working near the school", category="streetlight",
             area="Anna Nagar", language="ta", duration_hours=48, severity="normal",
             channel="voice", sla_hours=72),
        dict(transcript="Kachra not collected since Monday", category="garbage",
             area="Ward 12", language="hi", duration_hours=72, severity="urgent",
             channel="voice", sla_hours=24),
        dict(transcript="Drain overflowing, water entered houses", category="drainage",
             area="Market Road", language="ta", duration_hours=24, severity="urgent",
             channel="voice", sla_hours=12),
        dict(transcript="Pothole on the main road, two wheeler skidded", category="road",
             area="Bypass Road", language="en", duration_hours=120, severity="urgent",
             channel="text", sla_hours=84),
        dict(transcript="Current goes off every evening for two hours", category="electricity",
             area="Nehru Colony", language="mr", duration_hours=6, severity="normal",
             channel="voice", sla_hours=24),
        dict(transcript="Tap has no water pressure in the morning", category="water",
             area="Gandhi Street", language="ta", duration_hours=12, severity="normal",
             channel="voice", sla_hours=48),
        dict(transcript="Garbage dumped near the temple", category="garbage",
             area="Temple Street", language="hi", duration_hours=36, severity="normal",
             channel="voice", sla_hours=48),
    ]
    made = 0
    for s in samples:
        row = create_complaint(**s)
        add_sms(row["ref"], "98XXXXXX21",
                f"BolNagar: complaint {row['ref']} filed ({s['category']}). Due {row['due_at'][:10]}.")
        made += 1
    # Resolve a couple so the dashboard shows a real resolution time.
    for ref in [r["ref"] for r in list_complaints()[:2]]:
        set_status(ref, "resolved")
    return made


if __name__ == "__main__":  # pragma: no cover
    init_db()
    print("seeded", seed(), "complaints into", DB_PATH)
