# Krikbuzz Live — API & WebSocket Reference

Base URL (local): `http://localhost:8000`

## Health
- `GET /api/health` → `{"status": "ok"}`
- `GET /api/health/details` → runtime DB mode, Redis status, AI mode, active viewer count.

## Authentication
- `POST /api/auth/signup`
  - Body: `{"email": "fan@example.com", "password": "password123", "name": "Rohan"}`
  - Response `201`: `{"token": "<jwt>", "user": {"id", "email", "name", "role", "created_at"}}`
  - Errors: `409` duplicate email, `422` validation failure.
- `POST /api/auth/login`
  - Body: `{"email": "fan@example.com", "password": "password123"}`
  - Response `200`: `{"token": "<jwt>", "user": {...}}`
  - Errors: `401` invalid credentials.
- `GET /api/auth/me` (Bearer) → `{"user": {...}}`
- `GET /api/profile/me` (Bearer) → user details, aggregate stats, prediction history, separate Cricket IQ stats.

## Matches & Live Feed
- `GET /api/matches` → `{"matches": [...]}` (each includes `current_innings`, `current_over`, `next_over`, `prediction_target`, `runs`, `wickets`, `overs`, `run_rate`, `seq`).
- `GET /api/matches/{id}` → full scoreboard snapshot, Match Pulse, Smart Recap, recent commentary.
- `GET /api/matches/{id}/balls?since={seq}` → `{"balls": [...]}` (strictly ordered ascending by `seq`).

## WebSocket
`WS /ws?matchId={id}&since={seq}`

Server event types:
- `replay_start` / `replay_end` — signals replay window framing.
- `ball` — `{"type": "ball", "match_id", "seq", "replay", "delivery", "scoreboard", "pulse", "commentary", "commentary_source"}`.
- `commentary` — async non-blocking commentary update for `seq`.
- `chat` — published fan chat message.
- `prediction_scored` — fired when an over finishes and predictions are scored.
- `iq` — new Cricket IQ question for the completed over.
- `recap` — AI/verified innings recap summary.
- `viewers` — real connected client count.

## Predictions & Leaderboard
- `POST /api/matches/{id}/predictions` (Bearer)
  - Body: `{"innings": 1, "over": 4, "bucket": "6-10"}` (`bucket`: `"0-5" | "6-10" | "11+"`)
  - Over numbering is **1-indexed**: over `1` covers balls `0.1–0.6`. Predictions lock as soon as `over <= current_over`.
  - Scoring: exact = `10 pts`, adjacent = `3 pts`, miss = `0 pts`.
  - Errors: `401` unauthenticated, `409` duplicate or locked over, `422` invalid bucket/over.
- `GET /api/matches/{id}/predictions/me` (Bearer) → user's predictions for this match.
- `GET /api/matches/{id}/leaderboard` → ranked rows (`rank`, `user_id`, `username`, `total_points`, `correct_predictions`, `adjacent_predictions`, `accuracy`, `iq_points`, `is_current_user`).

## Fan Zone Chat
- `GET /api/matches/{id}/chat?limit=100` → published chat history.
- `POST /api/matches/{id}/chat` (Bearer)
  - Body: `{"text": "What a shot!"}`
  - Rate limit: `5 messages / 10 seconds` per user (`429 Too Many Requests`).
  - Moderation: abusive/hateful/threatening messages rejected with `422 Unprocessable Entity` and **never** persisted.

## AI — Ask the Match
- `POST /api/matches/{id}/ask`
  - Body: `{"question": "Who is the top scorer?"}`
  - Response `200`: `{"answer": "...", "grounded": true, "mode": "ai|fallback|refusal", "facts": [...]}`
  - Unsupported questions return `grounded: false` and `"I don't have enough verified match data to answer that question."`

## Admin Simulation
- `POST /api/matches/{id}/simulate` (Bearer, `role == "admin"`)
  - Body: `{"count": 1}` (`1..12`)
  - Errors: `401` unauthenticated, `403` non-admin fan.

## Bonus Features
- `GET /api/matches/{id}/pulse` — Match Pulse momentum & pressure series.
- `GET /api/matches/{id}/iq` — Recent Cricket IQ questions.
- `POST /api/matches/{id}/iq/{innings}/{over}/answer` (Bearer) — `{"option_index": 0}` (+5 IQ pts if correct).
- `GET /api/matches/{id}/recap` — Smart Match Recap.
