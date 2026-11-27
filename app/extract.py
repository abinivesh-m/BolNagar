"""Rule-based complaint understanding.

No model, no key, no network. Multilingual keyword matching over the
transcript returns the four fields the ticket needs: category, area,
duration and severity — plus a confidence score so the UI can ask a
targeted follow-up instead of guessing.
"""
from __future__ import annotations

import math
import re
from typing import Optional

from .i18n import CATEGORIES

# Keyword sets include English, Hinglish transliteration and native script.
KEYWORDS: dict[str, list[str]] = {
    "water": [
        "water", "paani", "pani", "paan", "thanni", "tanni", "kudineer",
        "tap", "pipeline", "pipe", "supply", "borewell", "bore well",
        "தண்ணீர்", "குடிநீர்", "நீர்", "पानी", "नल", "पाणी", "नळ",
    ],
    "electricity": [
        "electricity", "electric", "current", "power", "powercut", "power cut",
        "bijli", "bijlee", "transformer", "voltage", "short circuit", "shock",
        "மின்சாரம்", "கரண்ட்", "மின்", "बिजली", "करंट", "वीज", "वीजपुरवठा",
    ],
    "streetlight": [
        "streetlight", "street light", "street lamp", "lamp post", "lamp",
        "light not working", "light", "vilakku", "diva",
        "தெரு விளக்கு", "விளக்கு", "स्ट्रीट लाइट", "बत्ती", "पथदिवा", "दिवा",
    ],
    "road": [
        "road", "pothole", "potholes", "sadak", "rasta", "tar", "crack",
        "footpath", "speed breaker", "sarak",
        "சாலை", "சாலை சேதம்", "குழி", "सड़क", "गड्ढा", "रस्ता", "खड्डा",
    ],
    "garbage": [
        "garbage", "kachra", "kacra", "waste", "trash", "dump", "dustbin",
        "sweeping", "குப்பை", "कचरा", "घाण",
    ],
    "drainage": [
        "drain", "drainage", "sewer", "sewage", "gutter", "overflow",
        "waterlogging", "flooding", "blocked drain", "சாக்கடை", "கழிவுநீர்",
        "नाली", "गटार", "सांडपाणी",
    ],
}

URGENT = [
    "urgent", "emergency", "immediately", "hospital", "school", "children",
    "elderly", "fire", "spark", "sparking", "shock", "accident", "collapse",
    "no water", "no power", "3 days", "4 days", "5 days", "one week",
    "அவசரம்", "மருத்துவமனை", "பள்ளி", "தீ", "आपातकाल", "अस्पताल", "स्कूल",
    "तातडी", "रुग्णालय", "शाळा",
]

# Place-name markers. Postpositions come after the name ("Gandhi Street mein"),
# prepositions before it ("in Gandhi Street"), so the marker table records which.
AREA_MARKERS = {
    r"\bin\b": "before", r"\bat\b": "before", r"\bnear\b": "before",
    r"\bbehind\b": "before", r"\bopposite\b": "before", r"\baround\b": "before",
    r"\bmein\b": "before", r"\bme\b": "before", r"\bke paas\b": "after",
    r"\bke samne\b": "after", r"\bpass\b": "after",
    r"அருகில்": "before", r"அருகே": "before",
    r"के पास": "after", r"इलाके": "before",
    r"जवळ": "before",
    r"में": "after", r"मध्ये": "after", r"गली": "before",
}

# Words that are never a place name on their own.
STOP_TOKENS = {
    "a", "an", "the", "is", "are", "was", "were", "has", "have", "had", "for",
    "since", "from", "and", "in", "at", "near", "on", "of", "please", "sir",
    "madam", "problem", "issue", "complaint", "also", "very", "there", "it",
    "water", "paani", "pani", "thanni", "electricity", "current", "power",
    "light", "road", "garbage", "drain", "drainage", "tap", "pipe",
    "three", "two", "one", "four", "five", "days", "day", "hours", "hour",
    "din", "dino", "se", "ko", "hai", "nahi", "nahin", "hua", "raha", "kar",
    "bijli", "bijlee", "kachra", "sadak", "nali", "gutter", "paani",
    "தண்ணீர்", "குப்பை", "மின்சாரம்", "விளக்கு", "புகார்", "நாட்களாக", "இல்லை",
    "पानी", "बिजली", "कचरा", "नाली", "शिकायत", "समस्या", "दिन", "से", "नहीं",
    "पाणी", "वीज", "कचरा", "गटार", "तक्रार", "दिवसांपासून", "नाही", "मध्ये",
}

# A word that ends a place name is a strong signal even without a marker.
PLACE_SUFFIXES = [
    "street", "road", "nagar", "colony", "layout", "cross", "extension",
    "junction", "market", "temple", "school", "hospital", "station",
    "bus stand", "स्ट्रीट", "नगर", "कॉलोनी", "गली", "बाजार", "मार्ग", "रस्ता",
    "சாலை", "தெரு", "நகர்",
]

_WORD = r"[^\s,.;:!?]+"
_SUFFIX_RE = re.compile(
    r"(?<![^\s,.;:!?])(" + _WORD + r"(?:\s+" + _WORD + r"){0,2})\s+(" +
    "|".join(sorted((re.escape(s) for s in PLACE_SUFFIXES), key=len, reverse=True)) +
    r")(?![^\s,.;:!?])",
    re.IGNORECASE,
)

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "a": 1, "an": 1,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5,
    "panch": 5, "chhah": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5,
    "ஒரு": 1, "இரு": 2, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4,
    "ஐந்து": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10,
}

DAY_UNITS = r"(?:days?|din|dino|நாட்கள்|நாட்களாக|நாள்|दिन|दिवस|दिवसांपासून)"
HOUR_UNITS = r"(?:hours?|hrs?|மணி|घंटे|तास)"

# Default SLA in hours per category (halved when urgent).
SLA_HOURS = {
    "water": 48, "electricity": 24, "streetlight": 72,
    "road": 168, "garbage": 48, "drainage": 24,
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def detect_categories(transcript: str) -> dict[str, int]:
    """Count keyword hits per category. Longest keywords win ties."""
    text = _norm(transcript)
    scores: dict[str, int] = {}
    for category, words in KEYWORDS.items():
        hits = 0
        for word in words:
            if word in text:
                hits += 2 if len(word) > 6 else 1
        if hits:
            scores[category] = hits
    return scores


def detect_category(transcript: str) -> Optional[str]:
    scores = detect_categories(transcript)
    if not scores:
        return None
    # Prefer the strongest signal; break ties by order of CATEGORIES.
    best = max(scores.values())
    for category in CATEGORIES:
        if scores.get(category) == best:
            return category
    return None


def _to_int(token: str) -> Optional[int]:
    token = token.strip().lower()
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def detect_duration_hours(transcript: str) -> Optional[int]:
    text = _norm(transcript)

    m = re.search(r"(\d+|" + "|".join(map(re.escape, NUMBER_WORDS)) + r")\s*" + DAY_UNITS, text)
    if m:
        n = _to_int(m.group(1))
        if n is not None:
            return max(n, 0) * 24

    m = re.search(r"(\d+|" + "|".join(map(re.escape, NUMBER_WORDS)) + r")\s*" + HOUR_UNITS, text)
    if m:
        n = _to_int(m.group(1))
        if n is not None:
            return max(n, 0)

    if re.search(r"\b(yesterday|நேற்று|कल|काल)\b", text):
        return 24
    if re.search(r"\b(today|இன்று|आज|आज)\b", text):
        return 2
    if re.search(r"\b(week|வாரம்|हफ्ते|आठवडा)\b", text):
        return 24 * 7
    return None


def _clean_area(text: str) -> Optional[str]:
    tokens = [tok.strip(" .,;:!?") for tok in text.split()]
    tokens = [tok for tok in tokens if tok and tok.lower() not in STOP_TOKENS]
    if not tokens:
        return None
    candidate = " ".join(tokens[:4]).strip()
    if len(candidate) < 3:
        return None
    return candidate.title() if candidate.isascii() else candidate


def detect_area(transcript: str) -> Optional[str]:
    raw = (transcript or "").strip()
    if not raw:
        return None

    # "Ward 12" style references are unambiguous.
    m = re.search(r"\bward\s*(\d{1,3})\b", raw, re.IGNORECASE)
    if m:
        return f"Ward {m.group(1)}"

    # A place suffix ("Gandhi Street", "Anna Nagar") is the strongest signal.
    pos = 0
    while True:
        m = _SUFFIX_RE.search(raw, pos)
        if not m:
            break
        pos = m.start() + 1
        head = m.group(1)
        if any(tok.lower().strip(".,") in STOP_TOKENS for tok in head.split()):
            continue
        cleaned = _clean_area(head)
        if cleaned:
            return f"{cleaned} {m.group(2)}".strip()

    for marker, side in AREA_MARKERS.items():
        m = re.search(marker, raw, re.IGNORECASE)
        if not m:
            continue
        if side == "after":
            window = raw[max(0, m.start() - 60):m.start()]
            tokens = [tok for tok in window.replace(",", " ").split() if tok][-4:]
        else:
            window = raw[m.end():m.end() + 60]
            tokens = [tok for tok in window.replace(",", " ").split() if tok][:4]
        candidate = _clean_area(" ".join(tokens))
        if candidate:
            return candidate
    return None


def detect_severity(transcript: str, duration_hours: Optional[int]) -> str:
    text = _norm(transcript)
    if any(word in text for word in URGENT):
        return "urgent"
    if duration_hours is not None and duration_hours >= 72:
        return "urgent"
    return "normal"


def parse(transcript: str) -> dict:
    """Turn free speech into the structured fields a ticket needs."""
    text = _norm(transcript)
    category = detect_category(text)
    area = detect_area(transcript)
    duration_hours = detect_duration_hours(text)
    severity = detect_severity(text, duration_hours)

    confidence = 0.0
    confidence += 0.5 if category else 0.0
    confidence += 0.25 if area else 0.0
    confidence += 0.15 if duration_hours is not None else 0.0
    confidence += 0.10 if severity == "urgent" else 0.0

    missing = []
    if not category:
        missing.append("category")
    if not area:
        missing.append("area")

    return {
        "category": category,
        "area": area,
        "duration_hours": duration_hours,
        "severity": severity,
        "confidence": round(min(confidence, 1.0), 2),
        "missing": missing,
        "scores": detect_categories(text),
    }


def sla_hours(category: str, severity: str) -> int:
    base = SLA_HOURS.get(category, 72)
    return max(6, int(base / 2)) if severity == "urgent" else base


def human_duration(hours: Optional[int], lang: str = "en") -> str:
    if hours is None:
        return {"en": "an unknown period", "ta": "தெரியாத காலம்",
                "hi": "अज्ञात समय", "mr": "अज्ञात कालावधी"}.get(lang, "an unknown period")
    if hours < 24:
        return {"en": f"{hours} hours", "ta": f"{hours} மணி நேரம்",
                "hi": f"{hours} घंटे", "mr": f"{hours} तास"}.get(lang, f"{hours} hours")
    days = math.ceil(hours / 24)
    return {"en": f"{days} days", "ta": f"{days} நாட்கள்",
            "hi": f"{days} दिन", "mr": f"{days} दिवस"}.get(lang, f"{days} days")
