"""Understanding tests: the same sentence in four languages must produce
the same four fields a municipal ticket needs."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.extract import (  # noqa: E402
    human_duration,
    parse,
    sla_hours,
)


def test_english_water_complaint():
    r = parse("No water in Gandhi Street for three days")
    assert r["category"] == "water"
    assert r["area"] == "Gandhi Street"
    assert r["duration_hours"] == 72
    assert r["severity"] == "urgent"
    assert r["confidence"] >= 0.9


def test_tamil_water_complaint():
    r = parse("அண்ணா நகர் அருகில் மூன்று நாட்களாக தண்ணீர் இல்லை")
    assert r["category"] == "water"
    assert r["area"] == "அண்ணா நகர்"
    assert r["duration_hours"] == 72


def test_hindi_water_complaint():
    r = parse("गांधी स्ट्रीट में तीन दिन से पानी नहीं है")
    assert r["category"] == "water"
    assert r["area"] == "गांधी स्ट्रीट"
    assert r["duration_hours"] == 72


def test_marathi_water_complaint():
    r = parse("गांधी स्ट्रीट मध्ये तीन दिवसांपासून पाणी नाही")
    assert r["category"] == "water"
    assert r["area"] == "गांधी स्ट्रीट"
    assert r["duration_hours"] == 72


def test_hinglish_code_switching():
    r = parse("bijli nahi hai school ke paas do din se")
    assert r["category"] == "electricity"
    assert r["area"] == "School"
    assert r["duration_hours"] == 48
    assert r["severity"] == "urgent"


def test_categories_are_distinguished():
    cases = {
        "garbage dumped near the temple": "garbage",
        "drain overflowing on Market Road": "drainage",
        "pothole on the main road": "road",
        "street light not working": "streetlight",
        "current goes off every evening": "electricity",
    }
    for text, expected in cases.items():
        assert parse(text)["category"] == expected, text


def test_ward_reference_wins():
    r = parse("Kachra not collected in Ward 12")
    assert r["category"] == "garbage"
    assert r["area"] == "Ward 12"


def test_missing_fields_are_reported():
    r = parse("something is wrong here")
    assert r["category"] is None
    assert r["area"] is None
    assert "category" in r["missing"]
    assert "area" in r["missing"]
    assert r["confidence"] == 0.0


def test_duration_in_hours_and_days():
    assert parse("no water for 6 hours")["duration_hours"] == 6
    assert parse("no water for two days")["duration_hours"] == 48
    assert parse("garbage since yesterday")["duration_hours"] == 24


def test_urgent_keywords_and_long_durations():
    assert parse("drain overflow near the hospital")["severity"] == "urgent"
    assert parse("garbage for five days")["severity"] == "urgent"
    assert parse("street light not working")["severity"] == "normal"


def test_sla_is_halved_when_urgent():
    assert sla_hours("road", "normal") == 168
    assert sla_hours("road", "urgent") == 84
    assert sla_hours("drainage", "urgent") == 12
    assert sla_hours("drainage", "urgent") >= 6


def test_human_duration_is_localised():
    assert human_duration(48, "en") == "2 days"
    assert human_duration(6, "en") == "6 hours"
    assert "நாட்கள்" in human_duration(48, "ta")
    assert human_duration(None, "en") == "an unknown period"
