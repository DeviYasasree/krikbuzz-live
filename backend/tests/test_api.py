"""Comprehensive pytest suite for Krikbuzz Live backend."""

import asyncio
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend root is importable
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Force clean deterministic test configuration BEFORE importing app
os.environ["ENV"] = "test"
os.environ["DB_MODE"] = "memory"
os.environ["MONGODB_URI"] = ""
os.environ["REDIS_URL"] = ""
os.environ["DEMO_SIMULATOR_ENABLED"] = "false"
os.environ["AI_PROVIDER"] = "fallback"
os.environ["JWT_SECRET"] = "test-secret-key-for-krikbuzz-live-suite-123456"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "AdminPass#2026"
os.environ["ADMIN_NAME"] = "Test Admin"

from app.config import get_settings
from app.db.memory import MemoryStore
from app.main import create_app
from app.services.ai_service import AIService
from app.services.cricket_engine import (
    DEMO_MATCH_TEMPLATE,
    calculate_run_rate,
    format_overs,
    reconstruct_scoreboard,
)
from app.services.match_pulse import compute_match_pulse
from app.services.match_stats import REFUSAL_MESSAGE, extract_grounded_facts
from app.services.prediction_service import calculate_prediction_points, runs_to_bucket
from app.services.ws_hub import WebSocketHub

get_settings.cache_clear()


@pytest.fixture
def client():
    get_settings.cache_clear()
    app = create_app()
    with TestClient(app) as tc:
        yield tc


def _signup_and_token(client: TestClient, email: str, name: str = "Fan User", password: str = "StrongPass123"):
    resp = client.post("/api/auth/signup", json={"email": email, "password": password, "name": name})
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["token"], data["user"]


def _admin_token(client: TestClient) -> str:
    resp = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass#2026"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["token"]


# ================= HEALTH =================
def test_health_endpoint(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# ================= AUTH & ROLES =================
def test_auth_signup_login_duplicate_and_invalid(client: TestClient):
    token, user = _signup_and_token(client, "virat@example.com", "Virat Fan")
    assert token
    assert user["email"] == "virat@example.com"
    assert user["role"] == "fan"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/signup",
        json={"email": "virat@example.com", "password": "StrongPass123", "name": "Another"},
    )
    assert dup.status_code == 409

    # Valid login
    login_ok = client.post(
        "/api/auth/login",
        json={"email": "virat@example.com", "password": "StrongPass123"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["token"]

    # Invalid password rejected
    login_bad = client.post(
        "/api/auth/login",
        json={"email": "virat@example.com", "password": "WrongPassword"},
    )
    assert login_bad.status_code == 401


def test_fan_cannot_access_admin_simulate(client: TestClient):
    fan_token, _ = _signup_and_token(client, "fan1@example.com", "Normal Fan")
    # Unauthenticated -> 401
    unauth = client.post("/api/matches/demo/simulate", json={"count": 1})
    assert unauth.status_code == 401

    # Fan -> 403
    forbidden = client.post(
        "/api/matches/demo/simulate",
        json={"count": 1},
        headers={"Authorization": f"Bearer {fan_token}"},
    )
    assert forbidden.status_code == 403

    # Admin -> 200
    admin_tok = _admin_token(client)
    ok = client.post(
        "/api/matches/demo/simulate",
        json={"count": 2},
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert ok.status_code == 200
    assert ok.json()["simulated_count"] == 2


# ================= CRICKET ENGINE =================
def test_overs_run_rate_extras_and_wickets():
    assert format_overs(0) == "0.0"
    assert format_overs(5) == "0.5"
    assert format_overs(6) == "1.0"
    assert format_overs(15) == "2.3"
    assert calculate_run_rate(0, 0) == 0.0
    assert calculate_run_rate(12, 6) == 12.0
    assert calculate_run_rate(15, 12) == 7.5

    match = {**DEMO_MATCH_TEMPLATE, "cycle": 1}
    deliveries = [
        {"match_id": "demo", "cycle": 1, "seq": 1, "innings": 1, "over": 1, "ball_in_over": 1, "batter": "Rohan Verma", "bowler": "Surya Prakash", "runs_bat": 4, "runs_extras": 0, "total_runs": 4, "extra_type": None, "is_legal": True, "is_wicket": False, "label": "4"},
        {"match_id": "demo", "cycle": 1, "seq": 2, "innings": 1, "over": 1, "ball_in_over": 1, "batter": "Rohan Verma", "bowler": "Surya Prakash", "runs_bat": 0, "runs_extras": 1, "total_runs": 1, "extra_type": "wide", "is_legal": False, "is_wicket": False, "label": "Wd"},
        {"match_id": "demo", "cycle": 1, "seq": 3, "innings": 1, "over": 1, "ball_in_over": 2, "batter": "Rohan Verma", "bowler": "Surya Prakash", "runs_bat": 0, "runs_extras": 0, "total_runs": 0, "extra_type": None, "is_legal": True, "is_wicket": True, "wicket_type": "bowled", "dismissed_batter": "Rohan Verma", "label": "W"},
        {"match_id": "demo", "cycle": 1, "seq": 4, "innings": 1, "over": 1, "ball_in_over": 2, "batter": "Siddharth Nair", "bowler": "Surya Prakash", "runs_bat": 6, "runs_extras": 1, "total_runs": 7, "extra_type": "no_ball", "is_legal": False, "is_wicket": False, "label": "Nb+6"},
    ]
    sb = reconstruct_scoreboard(match, deliveries, cycle=1)
    assert sb["runs"] == 12
    assert sb["wickets"] == 1
    assert sb["overs"] == "0.2"  # Wide + no-ball do NOT increment legal balls!
    assert sb["legal_balls"] == 2
    assert sb["run_rate"] == 36.0
    assert sb["extras"]["wides"] == 1
    assert sb["extras"]["no_balls"] == 1
    assert sb["fours"] == 1
    assert sb["sixes"] == 1


# ================= PREDICTIONS & LEADERBOARD =================
def test_prediction_rules_locking_scoring_and_leaderboard(client: TestClient):
    assert runs_to_bucket(0) == "0-5"
    assert runs_to_bucket(5) == "0-5"
    assert runs_to_bucket(6) == "6-10"
    assert runs_to_bucket(10) == "6-10"
    assert runs_to_bucket(11) == "11+"
    assert calculate_prediction_points("6-10", "6-10") == (10, "exact")
    assert calculate_prediction_points("0-5", "6-10") == (3, "adjacent")
    assert calculate_prediction_points("0-5", "11+") == (0, "miss")

    tok1, _ = _signup_and_token(client, "p1@example.com", "Alice")
    tok2, _ = _signup_and_token(client, "p2@example.com", "Bob")
    admin_tok = _admin_token(client)

    detail = client.get("/api/matches/demo").json()
    target = detail["scoreboard"]["prediction_target"]
    curr_over = detail["scoreboard"]["current_over"]

    # Locked over rejected
    locked = client.post(
        "/api/matches/demo/predictions",
        json={"innings": target["innings"], "over": curr_over, "bucket": "6-10"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert locked.status_code == 409

    # Invalid bucket rejected
    invalid = client.post(
        "/api/matches/demo/predictions",
        json={"innings": target["innings"], "over": target["over"], "bucket": "100+"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert invalid.status_code == 422

    # Valid predictions
    ok1 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": target["innings"], "over": target["over"], "bucket": "6-10"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert ok1.status_code == 201

    # Duplicate rejected
    dup = client.post(
        "/api/matches/demo/predictions",
        json={"innings": target["innings"], "over": target["over"], "bucket": "0-5"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert dup.status_code == 409

    ok2 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": target["innings"], "over": target["over"], "bucket": "0-5"},
        headers={"Authorization": f"Bearer {tok2}"},
    )
    assert ok2.status_code == 201

    # Advance match until target over completes
    for _ in range(25):
        client.post(
            "/api/matches/demo/simulate",
            json={"count": 1},
            headers={"Authorization": f"Bearer {admin_tok}"},
        )
        sb = client.get("/api/matches/demo").json()["scoreboard"]
        if sb["completed_overs"] >= target["over"] or sb["current_innings"] > target["innings"]:
            break

    # Verify scored predictions & leaderboard
    p1_hist = client.get(
        "/api/matches/demo/predictions/me",
        headers={"Authorization": f"Bearer {tok1}"},
    ).json()["predictions"]
    assert p1_hist[0]["status"] == "scored"
    assert p1_hist[0]["points"] in (0, 3, 10)

    lb = client.get("/api/matches/demo/leaderboard").json()["leaderboard"]
    assert len(lb) == 2
    assert lb[0]["rank"] == 1
    assert lb[0]["total_points"] >= lb[1]["total_points"]


# ================= CHAT, RATE LIMIT & MODERATION =================
def test_chat_persistence_moderation_and_rate_limit(client: TestClient):
    tok, _ = _signup_and_token(client, "chatter@example.com", "Chatter")
    headers = {"Authorization": f"Bearer {tok}"}

    # Clean cricket banter allowed!
    ok = client.post("/api/matches/demo/chat", json={"text": "What a killer yorker!"}, headers=headers)
    assert ok.status_code == 201

    # Abusive message blocked with HTTP 422 and NOT stored!
    bad = client.post("/api/matches/demo/chat", json={"text": "You are an idiot, go die"}, headers=headers)
    assert bad.status_code == 422

    # History contains clean message ONLY
    hist = client.get("/api/matches/demo/chat").json()["messages"]
    texts = [m["text"] for m in hist]
    assert "What a killer yorker!" in texts
    assert "You are an idiot, go die" not in texts

    # Rate limit: 5 msgs/10s (already sent 1 allowed + 1 blocked recorded = 2; send 4 more)
    statuses = []
    for i in range(6):
        r = client.post("/api/matches/demo/chat", json={"text": f"Shot {i}!"}, headers=headers)
        statuses.append(r.status_code)
    assert 429 in statuses


# ================= AI FALLBACK & GROUNDED ASK =================
def test_ai_commentary_fallback_and_grounded_ask(client: TestClient):
    settings = get_settings()
    ai = AIService(settings)
    sample_delivery = {
        "batter": "Aarav Sharma",
        "bowler": "Surya Prakash",
        "runs_bat": 6,
        "runs_extras": 0,
        "total_runs": 6,
        "extra_type": None,
        "is_wicket": False,
        "wicket_type": None,
        "score_after": "10/0",
    }
    line, src = asyncio.run(ai.generate_commentary(sample_delivery))
    assert src == "fallback"
    assert "Aarav Sharma" in line and "six" in line.lower()

    # Grounded questions succeed
    ans_top = client.post("/api/matches/demo/ask", json={"question": "Who is the top scorer?"})
    assert ans_top.status_code == 200
    assert ans_top.json()["grounded"] is True
    assert len(ans_top.json()["facts"]) >= 1

    ans_rr = client.post("/api/matches/demo/ask", json={"question": "What is the current run rate?"})
    assert ans_rr.status_code == 200
    assert ans_rr.json()["grounded"] is True

    # Unknown / ungrounded questions MUST refuse honestly!
    ans_unk = client.post("/api/matches/demo/ask", json={"question": "What is the weather and Virat Kohli's IPL salary?"})
    assert ans_unk.status_code == 200
    assert ans_unk.json()["grounded"] is False
    assert ans_unk.json()["answer"] == REFUSAL_MESSAGE


# ================= WEBSOCKET REPLAY & RACE CONDITION PROTECTION =================
def test_websocket_replay_exact_order_and_live_sync(client: TestClient):
    admin_tok = _admin_token(client)

    # Advance 5 more balls so we have seq 1..8
    client.post(
        "/api/matches/demo/simulate",
        json={"count": 5},
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    balls_all = client.get("/api/matches/demo/balls?since=0").json()["balls"]
    assert len(balls_all) >= 8
    seqs = [b["seq"] for b in balls_all]
    assert seqs == sorted(seqs) and len(seqs) == len(set(seqs))

    # Reconnect with since=3 -> MUST receive 4,5,6,7,8... in strict ascending order
    with client.websocket_connect("/ws?matchId=demo&since=3") as ws:
        received_seqs = []
        while len(received_seqs) < (len(seqs) - 3):
            msg = ws.receive_json()
            if msg.get("type") == "ball":
                received_seqs.append(msg["seq"])
        assert received_seqs == list(range(4, max(seqs) + 1))

        # Trigger live delivery while connected -> MUST arrive next with seq = max + 1
        client.post(
            "/api/matches/demo/simulate",
            json={"count": 1},
            headers={"Authorization": f"Bearer {admin_tok}"},
        )
        next_seq = None
        for _ in range(10):
            msg = ws.receive_json()
            if msg.get("type") == "ball":
                next_seq = msg["seq"]
                break
        assert next_seq == max(seqs) + 1


# ================= MATCH PULSE DETERMINISM =================
def test_match_pulse_deterministic_swings():
    deliveries = [
        {"seq": 1, "innings": 1, "over": 1, "display_over": "0.1", "batter": "A", "bowler": "B", "runs_bat": 4, "total_runs": 4, "is_legal": True, "is_wicket": False, "label": "4"},
        {"seq": 2, "innings": 1, "over": 1, "display_over": "0.2", "batter": "A", "bowler": "B", "runs_bat": 6, "total_runs": 6, "is_legal": True, "is_wicket": False, "label": "6"},
        {"seq": 3, "innings": 1, "over": 1, "display_over": "0.3", "batter": "A", "bowler": "B", "runs_bat": 6, "total_runs": 6, "is_legal": True, "is_wicket": False, "label": "6"},
    ]
    pulse_bat = compute_match_pulse(deliveries)
    assert pulse_bat["momentum_score"] > 0
    assert pulse_bat["dominant_side"] == "batting"

    # Wicket shock shifts momentum downward
    deliveries_w = deliveries + [
        {"seq": 4, "innings": 1, "over": 1, "display_over": "0.4", "batter": "A", "bowler": "B", "runs_bat": 0, "total_runs": 0, "is_legal": True, "is_wicket": True, "wicket_type": "bowled", "label": "W"},
        {"seq": 5, "innings": 1, "over": 1, "display_over": "0.5", "batter": "C", "bowler": "B", "runs_bat": 0, "total_runs": 0, "is_legal": True, "is_wicket": True, "wicket_type": "caught", "label": "W"},
    ]
    pulse_w = compute_match_pulse(deliveries_w)
    assert pulse_w["momentum_score"] < pulse_bat["momentum_score"]
    assert pulse_w["pressure_index"] > pulse_bat["pressure_index"]


# ================= CRICKET IQ & SEPARATE SCORING =================
def test_cricket_iq_generated_and_scored_separately(client: TestClient):
    tok, _ = _signup_and_token(client, "iqfan@example.com", "IQ Fan")
    admin_tok = _admin_token(client)
    # Simulate enough balls to complete at least over 1
    client.post(
        "/api/matches/demo/simulate",
        json={"count": 8},
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    iq_res = client.get("/api/matches/demo/iq", headers={"Authorization": f"Bearer {tok}"})
    assert iq_res.status_code == 200
    questions = iq_res.json()["questions"]
    assert len(questions) >= 1
    q = questions[0]
    ans = client.post(
        f"/api/matches/demo/iq/{q['innings']}/{q['over']}/answer?cycle={q['cycle']}",
        json={"option_index": 0},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert ans.status_code == 200
    # Duplicate answer rejected
    dup = client.post(
        f"/api/matches/demo/iq/{q['innings']}/{q['over']}/answer?cycle={q['cycle']}",
        json={"option_index": 0},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert dup.status_code == 409
    # Verify IQ points NEVER pollute mandatory prediction total_points
    lb = client.get("/api/matches/demo/leaderboard").json()["leaderboard"]
    row = next(r for r in lb if r["username"] == "IQ Fan")
    assert row["total_points"] == 0


# ================= REPLAY / LIVE RACE-CONDITION PROTECTION =================
def test_ws_hub_prevents_duplicates_and_out_of_order():
    async def _run():
        import json

        class FakeWS:
            def __init__(self):
                self.sent = []

            async def accept(self):
                pass

            async def send_text(self, text):
                self.sent.append(json.loads(text))

        db = MemoryStore()
        await db.connect()
        hub = WebSocketHub()
        for s in range(1, 6):
            await db.insert_delivery({"match_id": "demo", "seq": s, "cycle": 1, "innings": 1, "over": 1, "label": "1"})

        ws = FakeWS()
        session = await hub.connect_and_replay(ws, "demo", since_seq=2, db=db)

        # Concurrently publish overlapping seq 4, 5 (duplicates!) and new seq 6, 7
        await asyncio.gather(
            hub.publish("demo", {"type": "ball", "match_id": "demo", "seq": 4, "delivery": {"seq": 4}}),
            hub.publish("demo", {"type": "ball", "match_id": "demo", "seq": 5, "delivery": {"seq": 5}}),
            hub.publish("demo", {"type": "ball", "match_id": "demo", "seq": 6, "delivery": {"seq": 6}}),
            hub.publish("demo", {"type": "ball", "match_id": "demo", "seq": 7, "delivery": {"seq": 7}}),
        )
        await asyncio.sleep(0.05)
        await hub.disconnect(session)

        ball_seqs = [m["seq"] for m in ws.sent if m.get("type") == "ball"]
        assert ball_seqs == [3, 4, 5, 6, 7], f"Got unexpected seqs: {ball_seqs}"

    asyncio.run(_run())

