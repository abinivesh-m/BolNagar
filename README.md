# BolNagar

**Say it once. We file it.**

BolNagar turns a 40-second phone call in the caller's own language into a tracked
municipal complaint with a reference number, an SLA deadline and a spoken status
update. No form, no English, no ward-office queue.

Built for **Scaler × Wispr — Build for Bharat 2026**, track 01 *Civic services*.
Team **NexussAI** (solo).

---

## The problem

India has 4,000+ urban local bodies and a complaint desk that assumes literacy,
English and a working knowledge of forms. The people most affected by a broken
streetlight or a leaking drain are the least likely to file a ticket about it:

- 30–40% of households in a 2–3 million-person city are outside formal digital
  complaint channels — 600,000 to 1,000,000 people per city.
- A written form in English excludes first-generation digital users, elders and
  anyone whose working language is Tamil, Hindi, Marathi or Bengali.
- A complaint that is not written down has no reference number, no SLA and no
  audit trail — so it cannot be escalated or measured.

The result is a silent backlog: the ward office only hears from people who can
write, and the people who call a councillor's mobile number never get a receipt.

## The product

One flow, end to end, by voice:

```
caller speaks  →  language + intent  →  category / area / duration / urgency
      →  read-back confirmation  →  ticket + SMS  →  spoken status on callback
```

1. **Speak.** The caller says the problem in their own words, in Tamil, Hindi,
   Marathi or English — including code-switched speech ("bijli nahi hai, current
   gone", "அண்ணா நகர் அருகில் தண்ணீர் இல்லை").
2. **Understand.** Rule-based extraction pulls out the category (water,
   electricity, streetlight, road, garbage, drainage), the area or landmark, how
   long it has been going on, and whether it is urgent.
3. **Verify.** BolNagar reads the four fields back and asks for a spoken yes.
   If the category or area is missing, it asks for that one field only.
4. **File.** A ticket is created with a spoken-friendly reference (`BN-4K7P2Q`,
   no I/L/O/U), an SLA deadline derived from category and urgency, and an SMS
   receipt in the SMS outbox.
5. **Track.** Calling back and saying "status" plus the reference — spelled
   aloud, "B N four K seven P two" — plays the current status and expected
   resolution date.

The ward side gets a dashboard: queue with SLA clock, urgent filter, one-click
status changes, category and language breakdowns, SMS log, a ward map with
complaint hotspots, and area-based filtering.

### Standout features

- **3D voice orb** — animated listening/speaking orb with real microphone waveform, live waveform bars, and a depth-tilt hero stack.
- **Duplicate clustering** — when several people report the same issue in the same area, BolNagar groups them ("this is report 4 of 4 in Gandhi Street") so the ward sees the scale, not just one ticket.
- **Ward hotspot map** — schematic ward map where dot size = report count and coral = urgent open; click an area to filter the queue.
- **Live SLA clock** — each ticket counts down to its due date and flags overdue items; the dashboard shows "past SLA" as a KPI.
- **WhatsApp share + copy receipt** — one-tap share of the ticket reference and details, or copy to clipboard.
- **Voice picker** — the clearest device voice for Tamil, Hindi, Marathi or English is auto-selected; you can test it before filing.
- **Spoken reference** — spell "B N four K seven P two" to look up a ticket by voice or phone number; letter names normalise to `BN-4K7P2Q`.

## Why it fits the brief

- **Voice is the way in, not a feature.** The whole flow can run hands-free:
  mic toggle, spoken confirmations, spoken status, spoken language switching
  ("hindi", "தமிழ்"), spoken navigation ("admin", "file a complaint").
- **Built for how India actually talks.** Four languages, native script and
  transliteration, mixed-language sentences, landmark-based locations ("near the
  school", "Market Road", "Ward 12") instead of requiring a door number.
- **Runs with zero secret keys.** Speech recognition and synthesis use the
  browser's Web Speech API; understanding is deterministic Python; storage is
  SQLite. Nothing to configure, nothing to pay per minute, no key to leak.
- **Degrades instead of failing.** No mic? Type instead. No speech engine?
  The typed path is the same pipeline. Server unreachable? The complaint is
  queued on the device and sent when the network returns.

## Run it

One command, no keys:

```bash
docker compose up --build
```

Open <http://localhost:8000>. The dashboard is at `/admin`.

### Voice note
Speech synthesis uses the browser's built-in voices. Tamil and Marathi voices are not
pre-installed on every device — if your system lacks them, the app automatically
falls back to the clearest available voice (usually English) and shows a clear
notice in the voice picker. The app works fully regardless. To get native
pronunciation, install the language pack in Windows/Android settings.

Without Docker:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

Tests:

```bash
python -m pytest -q
```

No `.env`, no API keys, no external services. `BOLNAGAR_DB` is the only optional
environment variable (path to the SQLite file).

## How it is built

```
browser (Chrome / Edge)
├── Web Speech API ......... speech → text, text → speech   (no key, no cost)
├── app.js ................. hands-free state machine, intents, spoken replies
└── fetch
     │
FastAPI (app/main.py)
├── extract.py ............. category / area / duration / urgency + confidence
├── i18n.py ................ copy, labels and spoken lines in 4 languages
├── store.py ............... SQLite: complaints, SMS outbox, summary queries
└── static/ ................ voice console, ward dashboard, Scaler-blue theme
```

| Layer | Choice | Why |
|---|---|---|
| Speech in / out | Web Speech API | Zero keys, zero cost, works on a basic Android phone |
| Understanding | Deterministic rules + multilingual keywords | Explainable, testable, no hallucinated categories |
| Storage | SQLite | One file, no server, survives a restart |
| UI | Plain HTML/CSS/JS | No build step, no CDN, loads on a slow connection |

### API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Liveness, version, `keys_required: false` |
| `GET` | `/api/meta` | Languages, categories, localised labels, spoken phrases |
| `POST` | `/api/parse` | Transcript → fields, spoken reply, next step |
| `POST` | `/api/complaints` | Create ticket + SMS receipt |
| `GET` | `/api/complaints/{ref}` | Ticket + spoken status |
| `GET` | `/api/lookup?q=` | Spoken reference ("B N four K...") or phone number |
| `GET` | `/api/admin/summary` | KPIs and breakdowns |
| `GET` | `/api/admin/complaints` | Queue, optional status filter |
| `POST` | `/api/admin/complaints/{ref}/status` | Move a ticket |
| `POST` | `/api/admin/seed` | Load demo data (idempotent) |

## Edge cases the prototype handles

| Case | Behaviour |
|---|---|
| Noisy line / unclear speech | Confidence shown per ticket; missing field triggers a single targeted question |
| Mixed language ("bijli nahi hai") | Keyword sets include transliteration and native script |
| Missing location | Asks for a landmark, then re-parses the merged sentence |
| Spoken reference | Letter names and digits normalised: "bee en four kay" → `BN-4K7` |
| Unknown reference | Spoken "not found" reply, no crash |
| Server offline | Complaint queued in `localStorage`, flushed on `online` |
| Mic blocked / unsupported browser | "Type instead" keeps the same flow |
| Urgency | Hospital/school/children/sparking keywords, or 72h+ duration, halve the SLA |

## Tests

26 tests cover the four languages, category separation, duration parsing, area
extraction, SLA rules, spoken-reference normalisation, ticket creation, status
changes, seeding and page rendering:

```
$ python -m pytest -q
26 passed
```

## What is deliberately not built yet

This is one flow done properly, not a product catalogue. Not in the prototype:
real telephony (IVR/SIP), a real SMS gateway, authentication for ward staff,
municipal ERP integration, and dialect-specific acoustic models. Each is a
known next step, not a hidden gap.

## Pilot plan

- **One ward, six months.** 20 households per ward worker, target 1 complaint per
  20 households, resolution under 7 days, repeat-call rate under 15%, 40% of
  complainants filing digitally for the first time.
- **Human in the loop.** Low-confidence tickets go to a review queue instead of
  being auto-filed.
- **Measure what the ward can act on.** Publish SLA compliance per category, not
  ticket counts.

## Team

**NexussAI** — Abinivesh M, solo. Built for Scaler × Wispr *Build for Bharat*
Round 2, November 2026.

MIT licensed. Speech stays on the device; the server stores only what the ticket
needs.
