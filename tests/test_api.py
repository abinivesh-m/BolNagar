"""End-to-end API tests: the flow a caller actually walks through."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import normalize_spoken_ref  # noqa: E402

LETTER_WORDS = {
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
    "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
}


def spell(ref: str) -> str:
    """Say a reference the way a person would: 'B N four K seven P two'."""
    body = ref.replace("BN-", "").lower()
    words = ["B", "N"]
    for ch in body:
        words.append(LETTER_WORDS.get(ch, ch))
    return " ".join(words)


def test_health_needs_no_keys(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["keys_required"] is False


def test_meta_ships_four_languages_and_phrases(client):
    body = client.get("/api/meta").json()
    assert set(body["languages"]) == {"en", "ta", "hi", "mr"}
    assert body["keys_required"] is False
    assert "greeting" in body["phrases"]["en"]
    assert body["category_labels"]["ta"]["water"] == "குடிநீர்"


def test_parse_returns_confirm_step(client):
    r = client.post("/api/parse", json={
        "transcript": "No water in Gandhi Street for three days",
        "language": "en",
    })
    body = r.json()
    assert body["next"] == "confirm"
    assert body["fields"]["category"] == "water"
    assert body["fields"]["area"] == "Gandhi Street"
    assert "Gandhi Street" in body["reply"]


def test_parse_asks_for_category_when_unclear(client):
    body = client.post("/api/parse", json={
        "transcript": "something is wrong", "language": "en",
    }).json()
    assert body["next"] == "ask_category"
    assert body["fields"]["category"] is None


def test_parse_speaks_tamil(client):
    body = client.post("/api/parse", json={
        "transcript": "அண்ணா நகர் அருகில் மூன்று நாட்களாக தண்ணீர் இல்லை",
        "language": "ta",
    }).json()
    assert body["next"] == "confirm"
    assert "தண்ணீர்" in body["reply"] or "குடிநீர்" in body["reply"]


def test_create_complaint_files_ticket_and_sms(client):
    r = client.post("/api/complaints", json={
        "transcript": "No water in Gandhi Street for three days",
        "language": "en",
        "category": "water",
        "area": "Gandhi Street",
        "duration_hours": 72,
        "severity": "urgent",
    })
    assert r.status_code == 200
    body = r.json()
    ticket = body["ticket"]
    assert ticket["ref"].startswith("BN-")
    assert len(ticket["ref"]) == 9
    assert ticket["status"] == "filed"
    assert ticket["severity"] == "urgent"
    assert body["sla_hours"] == 24
    assert ticket["ref"] in body["reply"]
    assert ticket["ref"] in body["sms"]


def test_get_and_track_by_reference(client):
    ref = client.post("/api/complaints", json={
        "transcript": "garbage near the temple",
        "language": "en",
        "category": "garbage",
        "area": "Temple Street",
    }).json()["ticket"]["ref"]

    assert client.get(f"/api/complaints/{ref}").status_code == 200

    spoken = client.get("/api/lookup", params={"q": spell(ref), "language": "en"}).json()
    assert spoken["ticket"]["ref"] == ref
    assert "filed" in spoken["reply"].lower() or "Filed" in spoken["reply"]


def test_spoken_reference_normalisation():
    assert normalize_spoken_ref("B N four K seven P two") == "BN-4K7P2"
    assert normalize_spoken_ref("bn-4k7p2q") == "BN-4K7P2Q"
    assert normalize_spoken_ref("bee en four kay seven pee") == "BN-4K7P"


def test_track_unknown_reference_is_404(client):
    r = client.get("/api/lookup", params={"q": "BN-ZZZZZZ", "language": "en"})
    assert r.status_code == 404


def test_admin_can_move_a_ticket_to_resolved(client):
    ref = client.post("/api/complaints", json={
        "transcript": "street light not working",
        "language": "en",
        "category": "streetlight",
        "area": "Anna Nagar",
    }).json()["ticket"]["ref"]

    r = client.post(f"/api/admin/complaints/{ref}/status", json={"status": "resolved"})
    assert r.status_code == 200
    assert r.json()["ticket"]["status"] == "resolved"

    summary = client.get("/api/admin/summary").json()
    assert summary["total"] == 1
    assert summary["open"] == 0
    assert summary["voice_share"] == 100.0


def test_bad_status_is_rejected(client):
    ref = client.post("/api/complaints", json={
        "transcript": "drain overflowing",
        "language": "en",
        "category": "drainage",
        "area": "Market Road",
    }).json()["ticket"]["ref"]
    r = client.post(f"/api/admin/complaints/{ref}/status", json={"status": "lost"})
    assert r.status_code == 422


def test_unknown_category_is_rejected(client):
    r = client.post("/api/complaints", json={
        "transcript": "x", "language": "en", "category": "aliens", "area": "Mars",
    })
    assert r.status_code == 422


def test_seed_is_idempotent(client):
    first = client.post("/api/admin/seed").json()
    assert first["seeded"] == 8
    second = client.post("/api/admin/seed").json()
    assert second["seeded"] == 0
    assert client.get("/api/admin/summary").json()["total"] == 8


def test_pages_render(client):
    assert "Say it once" in client.get("/").text
    assert "Ward operations" in client.get("/admin").text
