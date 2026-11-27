# BolNagar Demo Script (≤ 3 minutes) — Build for Bharat Round 2
**Record on a real mic + browser (Chrome/Edge). Upload to YouTube (public or unlisted).**

Product: **BolNagar** — "Say it once. We file it." Voice-first municipal complaints.
Team: **NexussAI** (solo). Theme: Public infrastructure & civic services.

---

## Setup (before recording)
- Open http://localhost:8000 in Chrome/Edge (run `python -m uvicorn app.main:app --port 8000`).
- Have two tabs open: voice console (`/`) and ward dashboard (`/admin`).
- Set system language to English first; switch to Hindi/Tamil mid-demo.
- Have a notepad with the reference number that gets generated.

---

## Script with timestamps

### 0:00–0:20 — Intro + the voice console (English)
*Show the home page, the 3D orb, the hero.*
> "This is BolNagar. A 40-second voice call in your own language becomes a tracked municipal ticket — no forms, no English, no ward-office queue."

Click the orb / press Space. Start listening.
> Speak: *"There is no water in Gandhi Street for three days, it's urgent."*

Watch the live transcript appear and the waveform move. The extract panel shows:
- Issue: Water supply
- Area: Gandhi Street
- Since: 3 days
- Priority: Urgent
- Confidence: 100%

Click **Confirm & file**.

### 0:20–0:45 — Ticket filed, SMS, reference
*Ticket card appears with reference BN-XXXXXX.*
> "Your complaint is registered. Reference number B N [chars]. It should be resolved by [date]. An SMS has been sent."

Show:
- Reference number (spoken-friendly, no I/L/O/U)
- SLA deadline ("Due in 24 hours")
- Cluster banner ("This is report N of the same issue in Gandhi Street")
- SMS receipt box

Click **Copy receipt**, then **Send on WhatsApp** (shows the share link).

### 0:45–1:05 — Track by voice (spoken reference)
Switch to the Track card. Click **Speak it**.
> "B N four K seven P two Q"   *(spell the actual reference aloud)*

Show the status reply:
> "Complaint BN-XXXXXX is Filed. Expected resolution: [date]."

Click **Hear it again** to hear the spoken status.

### 1:05–1:25 — Language switch (Hindi / Tamil)
Click the **हिन्दी** (or தமிழ்) button. The whole UI re-renders in that language.
> "भाषा हिन्दी कर दी गई।" / "மொழி தமிழ் ஆக அமைக்கப்பட்டது."

Click a Hindi/Tamil sample chip. Show the extract in that script (e.g., पानी की आपूर्ति / Gandhi Street).

### 1:25–1:50 — Ward dashboard (the staff side)
Switch to `/admin`. Show live KPIs: total, urgent open, past SLA, voice share, avg resolution.
> "Every voice complaint lands here with an SLA clock, a hotspot map and one-click status changes."

Show:
- Ward map with complaint dots (coral = urgent)
- Category + language bar charts
- SMS outbox
- Change a ticket status from Filed → Resolved; watch the KPI update in ~10 seconds

### 1:50–2:10 — Fallback: type instead
Click **Type instead**. Type: *"Street light not working near the school for a week."*
Run parse → confirm → file. Show the same ticket flow works by text.

### 2:10–2:30 — Closing
Back on the home page.
> "BolNagar runs with zero secret keys — speech stays in the browser, understanding is rule-based, storage is SQLite. One complaint, one reference, one SLA, traceable by voice."

Show the footer: "Scaler × Wispr · Build for Bharat 2026 · 0 keys to start."

Stop recording.

---

## Tips for a clean take
- Speak clearly, pause after each sentence so ASR finalizes.
- If ASR mishears, click **Speak again** and re-say — that's a real edge case, keep it in.
- Keep total under 3 minutes; aim for ~2:30.
- Upload to YouTube as **public or unlisted**, copy the link into the submission.

---

## What the video proves (judging criteria)
- [x] Core task done **by speaking** (file + track by voice)
- [x] Theme: **Public infrastructure and civic services**
- [x] One core flow end-to-end: speak → parse → confirm → ticket → track
- [x] Voice everywhere (not just the form): spoken confirmations, spoken status, spoken language switch, spoken navigation
- [x] Attractive UI: Scaler blue + cream + terracotta, 3D orb, tilted cards, waveform
- [x] Works without keys (demo needs no .env/API key)
