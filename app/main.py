"""BolNagar — voice-first civic complaint system.

Runs with zero secret keys: speech recognition and speech synthesis happen
in the browser (Web Speech API), understanding is rule-based, storage is
SQLite. Optional integrations degrade to a clear "not configured" message.
"""
from __future__ import annotations

import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import store
from .extract import human_duration, parse, sla_hours
from .i18n import CATEGORIES, LANGS, SPOKEN_UI, category_label, status_label, t

APP_VERSION = "1.0.0"
STATIC_DIR = Path(__file__).resolve().parent / "static"

SPOKEN_CHARS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "oh": "0", "double": "", "triple": "",
    "a": "A", "b": "B", "c": "C", "d": "D", "e": "E", "f": "F", "g": "G",
    "h": "H", "j": "J", "k": "K", "m": "M", "n": "N", "p": "P", "q": "Q",
    "r": "R", "s": "S", "t": "T", "v": "V", "w": "W", "x": "X", "y": "Y",
    "z": "Z",
    # Letter names, because people spell a reference out loud.
    "ay": "A", "bee": "B", "see": "C", "dee": "D", "ee": "E", "eff": "F",
    "gee": "G", "aitch": "H", "eye": "I", "jay": "J", "kay": "K", "ell": "L",
    "em": "M", "en": "N", "ohh": "O", "pee": "P", "cue": "Q", "queue": "Q",
    "are": "R", "ar": "R", "ess": "S", "tee": "T", "you": "U", "vee": "V",
    "ex": "X", "why": "Y", "zee": "Z", "zed": "Z",
}


def normalize_spoken_ref(raw: str) -> str:
    """Turn 'B N four K seven P two' or 'bn 4k7p2q' into 'BN-4K7P2Q'."""
    text = (raw or "").lower()
    text = text.replace("double you", " w ").replace("double u", " w ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [SPOKEN_CHARS.get(tok, tok) for tok in text.split()]
    compact = "".join(tokens).upper()
    compact = re.sub(r"[^A-Z0-9]", "", compact)
    if compact.startswith("BN"):
        compact = compact[2:]
    compact = compact[:6]
    return f"BN-{compact}" if compact else ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.init_db()
    yield


app = FastAPI(title="BolNagar API", version=APP_VERSION, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://bolnagar.vercel.app",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------------------------------------- models
class ParseIn(BaseModel):
    transcript: str = Field(min_length=1, max_length=2000)
    language: str = "en"


class ComplaintIn(BaseModel):
    transcript: str = Field(min_length=1, max_length=2000)
    language: str = "en"
    category: str
    area: str = Field(min_length=1, max_length=120)
    phone: str = ""
    duration_hours: Optional[int] = None
    severity: str = "normal"
    channel: str = "voice"


class StatusIn(BaseModel):
    status: str


# ----------------------------------------------------------------- helpers
def _lang(language: str) -> str:
    return language if language in LANGS else "en"


def _ticket_payload(row: dict, language: str) -> dict:
    lang = _lang(language)
    return {
        "ref": row["ref"],
        "category": row["category"],
        "category_label": category_label(lang, row["category"]),
        "area": row["area"],
        "status": row["status"],
        "status_label": status_label(lang, row["status"]),
        "severity": row["severity"],
        "language": row["language"],
        "created_at": row["created_at"],
        "due_at": row["due_at"],
        "resolved_at": row["resolved_at"],
        "transcript": row["transcript"],
        "duration_hours": row["duration_hours"],
        "channel": row["channel"],
    }


def _status_reply(row: dict, language: str) -> str:
    lang = _lang(language)
    due = (row.get("due_at") or "")[:10]
    base = t(lang, "status",
             ref=row["ref"],
             status=status_label(lang, row["status"]),
             due=due)
    if row["status"] == "resolved" and row.get("resolved_at"):
        base += " " + t(lang, "resolved_note", date=row["resolved_at"][:10])
    return base


# ----------------------------------------------------------------- routes
@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "version": APP_VERSION,
        "keys_required": False,
        "db": str(store.DB_PATH),
        "time": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }


@app.get("/health")
def health_alias() -> dict:
    """Some hosts probe /health; keep it identical to the versioned endpoint."""
    return health()


@app.get("/api/meta")
def meta() -> dict:
    return {
        "languages": LANGS,
        "categories": CATEGORIES,
        "category_labels": {lang: {c: category_label(lang, c) for c in CATEGORIES} for lang in LANGS},
        "phrases": SPOKEN_UI,
        "version": APP_VERSION,
        "keys_required": False,
    }


@app.post("/api/parse")
def parse_speech(payload: ParseIn) -> dict:
    lang = _lang(payload.language)
    result = parse(payload.transcript)

    reply_key = "ask_category" if not result["category"] else (
        "ask_area" if not result["area"] else "confirm")
    if reply_key == "confirm":
        reply = t(lang, "confirm",
                  category=category_label(lang, result["category"]),
                  area=result["area"],
                  duration=human_duration(result["duration_hours"], lang))
        if result["severity"] == "urgent":
            reply += " " + t(lang, "urgent_note")
    else:
        reply = t(lang, reply_key)

    return {
        "fields": result,
        "reply": reply,
        "next": reply_key,
        "category_label": category_label(lang, result["category"]) if result["category"] else None,
    }


@app.post("/api/complaints")
def create_complaint(payload: ComplaintIn) -> dict:
    lang = _lang(payload.language)
    if payload.category not in CATEGORIES:
        raise HTTPException(422, f"unknown category: {payload.category}")
    if not payload.area.strip():
        raise HTTPException(422, "area is required")

    hours = sla_hours(payload.category, payload.severity)
    prior = store.duplicate_count(payload.category, payload.area.strip())
    row = store.create_complaint(
        transcript=payload.transcript.strip(),
        category=payload.category,
        area=payload.area.strip(),
        language=lang,
        phone=payload.phone.strip(),
        duration_hours=payload.duration_hours,
        severity="urgent" if payload.severity == "urgent" else "normal",
        channel=payload.channel if payload.channel in ("voice", "text") else "voice",
        sla_hours=hours,
    )

    due = row["due_at"][:10]
    sms = (f"BolNagar: complaint {row['ref']} filed for {row['area']} "
           f"({category_label('en', row['category'])}). Expected resolution {due}. "
           f"Call and say 'status {row['ref']}' to hear updates.")
    store.add_sms(row["ref"], row["phone"] or "self", sms)

    reply = t(lang, "filed", ref=row["ref"], due=due)
    if prior:
        reply += " " + t(lang, "cluster_note", n=prior + 1, area=row["area"])

    return {
        "ticket": _ticket_payload(row, lang),
        "sms": sms,
        "reply": reply,
        "sla_hours": hours,
        "neighbours": prior,
        "cluster": t(lang, "cluster_note", n=prior + 1, area=row["area"]) if prior else "",
    }


@app.get("/api/complaints/{ref}")
def get_complaint(ref: str, language: str = "en") -> dict:
    lang = _lang(language)
    row = store.get_by_ref(ref)
    if not row:
        raise HTTPException(404, t(lang, "not_found", ref=ref.upper()))
    return {
        "ticket": _ticket_payload(row, lang),
        "reply": _status_reply(row, lang),
    }


@app.get("/api/lookup")
def lookup(q: str = Query(min_length=1), language: str = "en") -> dict:
    """Resolve a spoken reference like 'B N four K seven P two' or a phone number."""
    lang = _lang(language)
    ref = normalize_spoken_ref(q)
    row = store.get_by_ref(ref) if ref else None
    if row:
        return {"ticket": _ticket_payload(row, lang), "reply": _status_reply(row, lang), "ref": ref}

    matches = store.find_by_phone(q)
    if len(matches) == 1:
        row = matches[0]
        return {"ticket": _ticket_payload(row, lang), "reply": _status_reply(row, lang), "ref": row["ref"]}
    if len(matches) > 1:
        return {
            "ticket": None,
            "ref": None,
            "reply": t(lang, "multiple"),
            "candidates": [_ticket_payload(m, lang) for m in matches[:5]],
        }
    raise HTTPException(404, t(lang, "not_found", ref=ref or q))


# ----------------------------------------------------------------- admin
@app.get("/api/admin/summary")
def admin_summary() -> dict:
    return store.summary()


@app.get("/api/admin/complaints")
def admin_complaints(status: Optional[str] = None, area: Optional[str] = None,
                     limit: int = 200) -> dict:
    rows = store.list_complaints(status=status, area=area, limit=min(limit, 500))
    return {"items": [_ticket_payload(r, r["language"]) for r in rows], "count": len(rows)}


@app.post("/api/admin/complaints/{ref}/status")
def admin_set_status(ref: str, payload: StatusIn) -> dict:
    if payload.status not in ("filed", "assigned", "in_progress", "resolved"):
        raise HTTPException(422, "bad status")
    row = store.set_status(ref, payload.status)
    if not row:
        raise HTTPException(404, "no such complaint")
    return {"ticket": _ticket_payload(row, row["language"])}


@app.get("/api/admin/sms")
def admin_sms() -> dict:
    return {"items": store.recent_sms(20)}


@app.post("/api/admin/seed")
def admin_seed() -> dict:
    """Load a small demo dataset. Safe to press twice: skips when data exists."""
    existing = store.summary()["total"]
    if existing:
        return {"seeded": 0, "total": existing, "note": "already has complaints"}
    made = store.seed()
    return {"seeded": made, "total": store.summary()["total"]}


# ----------------------------------------------------------------- pages
@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/admin")
def admin_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "admin.html")
