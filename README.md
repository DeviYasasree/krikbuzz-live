# Krikbuzz Live

**An intelligent, real-time cricket match centre engineered for zero-loss live delivery, over predictions, moderated fan chat, and grounded match AI.**

Built from scratch with **FastAPI + WebSockets + MongoDB Atlas (Motor) + Optional Redis Pub/Sub + Gemini AI + React/Vite/TypeScript/Tailwind CSS**.

---

## Screenshots

> Add captured screenshots after deploying your live URL:
> - `docs/screenshots/landing.png` — Landing page & featured `demo` match card
> - `docs/screenshots/match-centre.png` — Live Match Centre with Match Pulse sparkline & ball-by-ball commentary
> - `docs/screenshots/predictions.png` — Next-over predictions & live leaderboard
> - `docs/screenshots/ask-match.png` — Grounded Ask the Match assistant with verified facts

---

## Key Features

- **Always-Running Demo Match (`demo`)**: Generates realistic T20 deliveries (dots, singles, boundaries, wickets, wides, no-balls, byes, leg-byes) every 3 seconds on the backend with zero browser dependency. Automatically cycles through innings 1 → innings 2 → fresh match cycle while keeping delivery `seq` strictly monotonic.
- **Race-Condition-Free WebSocket Replay**: Reconnecting clients connect via `/ws?matchId=demo&since={lastSeq}`. A per-match synchronization lock ensures every missed delivery is replayed strictly in ascending order before live events resume—zero gaps, zero duplicates, zero out-of-order deliveries.
- **Over Predictions & Live Leaderboard**: One prediction per fan per innings/over across `0-5`, `6-10`, and `11+`. Locks when the over begins. Exact match = `10 pts`, adjacent bucket = `3 pts`, miss = `0 pts`. Enforced via DB unique constraints and atomic scoring.
- **Moderated Fan Zone Chat**: Persistent match-specific realtime chat with sliding-window server-side rate limiting (`5 messages / 10s / user`) and AI moderation with deterministic safety fallback (blocked messages return HTTP `422` and are never persisted).
- **Grounded AI Features (Gemini + Deterministic Fallbacks)**:
  - Asynchronous non-blocking ball-by-ball commentary strictly grounded in delivery facts.
  - **Ask the Match** backed by a deterministic match-statistics service; refuses unknown/external questions honestly with `"I don't have enough verified match data to answer that question."`
  - AI innings summary with 3 verified highlights.
- **Signature Differentiators**:
  - **Match Pulse**: Deterministic rolling-window momentum & pressure engine with sparkline chart and swing explanations (explicitly labeled as momentum—not win probability).
  - **Cricket IQ**: Post-over event-based trivia card awarding separate IQ points (`+5` per correct answer) so mandatory prediction scoring remains pure.
  - **Smart Match Recap**: Live Fall of Wickets, Partnerships, Key Overs, Momentum Swings, and verified innings summaries.
- **Role-Based Security**: Bcrypt password hashing, expiring JWTs, strict `fan` vs `admin` access control, env-based admin bootstrap (no hardcoded admin password).

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, Vite, TypeScript, Tailwind CSS, Lucide Icons, React Router |
| Backend | Python FastAPI, asyncio, native WebSockets, PyJWT, bcrypt, Pydantic v2 |
| Database | MongoDB Atlas (`motor` async driver) with compound unique indexes + local in-memory fallback |
| Scaling | Optional Redis Pub/Sub (`REDIS_URL`) for multi-instance WebSocket broadcast |
| AI | Google Gemini REST API (`gemini-2.5-flash`, configurable) + deterministic fallbacks |
| Deployment | Frontend: Vercel (`frontend/vercel.json`) · Backend: Render (`render.yaml`) / Docker |

---

## Project Structure

```
krikbuzz-live/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI entrypoint & lifespan manager
│   │   ├── config.py              # Environment-driven settings
│   │   ├── core/                  # Security (JWT/bcrypt) & JSON logging
│   │   ├── db/                    # Base interface, MongoStore, MemoryStore, factory
│   │   ├── models/                # Pydantic request/response schemas
│   │   ├── routers/               # auth.py, matches.py, ws.py
│   │   └── services/              # cricket_engine, ws_hub, simulator, prediction_service,
│   │                              # rate_limiter, match_stats, ai_service, match_pulse,
│   │                              # cricket_iq, recap_service
│   ├── tests/
│   │   ├── test_api.py            # Automated pytest suite
│   │   └── load_test_ws.py        # 50+ concurrent WebSocket load test
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/            # ScoreboardHeader, MatchPulsePanel, CommentaryFeed,
│   │   │                          # PredictionsPanel, LeaderboardPanel, FanZoneChat,
│   │   │                          # AskMatchPanel, CricketIQCard, RecapPanel, Navbar
│   │   ├── context/               # AuthContext
│   │   ├── hooks/                 # useMatchWebSocket (auto-reconnect + replay)
│   │   ├── lib/                   # API client & WS URL builder
│   │   ├── pages/                 # LandingPage, AuthPage, MatchCentrePage, ProfilePage
│   │   └── types/
│   ├── vercel.json
│   └── .env.example
├── docs/
│   └── API.md                     # Complete API & WebSocket contract
├── ARCHITECTURE.md                # Deep-dive system architecture & 100k scaling plan
├── render.yaml
├── .env.example
└── README.md
```

---

## Local Setup & Run

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Optional: set MONGODB_URI, GEMINI_API_KEY, ADMIN_EMAIL, ADMIN_PASSWORD in .env
uvicorn app.main:app --reload --port 8000
```

> **Note:** When `MONGODB_URI` is empty and `DB_MODE=auto`, the backend automatically runs with an async in-memory store mirroring every unique index so you can test locally with zero external setup. Set `MONGODB_URI` (and `DB_MODE=mongo` in production) for MongoDB Atlas persistence.

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` and `/ws` directly to `http://127.0.0.1:8000`.

### 3. Admin Bootstrap (Secure, No Hardcoded Password)

Set these environment variables before starting the backend to create or update the admin account:

```env
ADMIN_EMAIL=admin@yourdomain.com
ADMIN_PASSWORD=UseAStrongUniquePassword123!
ADMIN_NAME=Match Admin
```

Public `/api/auth/signup` **always** assigns `role: "fan"`.

---

## Running Tests & Load Test

```bash
cd backend
pytest -v
```

With the backend running on port `8000`, execute the 50-client WebSocket load test (20% of clients disconnect midway and replay missed deliveries):

```bash
cd backend
python tests/load_test_ws.py --clients 50 --duration 12
```

---

## Mandatory API Summary

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Returns `{"status":"ok"}` |
| `POST` | `/api/auth/signup` | Public | `{email, password, name}` → `{token, user}` |
| `POST` | `/api/auth/login` | Public | `{email, password}` → `{token, user}` |
| `GET` | `/api/matches` | Public | List matches with live scoreboard summary |
| `GET` | `/api/matches/{id}/balls?since={seq}` | Public | Fetch missed deliveries (`{"balls":[...]}`) |
| `WS` | `/ws?matchId={id}&since={seq}` | Public | Race-free replay + live delivery stream |
| `POST` | `/api/matches/{id}/predictions` | Bearer | `{innings, over, bucket}` (`0-5`, `6-10`, `11+`) |
| `GET` | `/api/matches/{id}/leaderboard` | Public/Opt | Ranked prediction leaderboard |
| `POST` | `/api/matches/{id}/chat` | Bearer | `{text}` — rate-limited & AI-moderated (`422` block) |
| `POST` | `/api/matches/{id}/ask` | Public | `{question}` — grounded match Q&A (`{"answer":"..."}`) |
| `POST` | `/api/matches/{id}/simulate` | Admin | Manually simulate 1–12 deliveries (`403` for fans) |

Full payload examples live in [docs/API.md](docs/API.md).

---

## Cloud Deployment

### MongoDB Atlas
1. Create a free M0 cluster on [MongoDB Atlas](https://www.mongodb.com/atlas).
2. Create a database user and allow Render egress IPs (or `0.0.0.0/0` for hackathon demos).
3. Copy the SRV connection string into `MONGODB_URI`.

### Backend (Render)
1. Push this repo to GitHub.
2. In Render, choose **New → Blueprint** and select this repository (`render.yaml` auto-configures the service).
3. Provide `MONGODB_URI`, `FRONTEND_ORIGINS` (your Vercel URL), `GEMINI_API_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`.
4. Note: Render's **Free** web tier spins down after ~15 minutes of inactivity, which pauses the in-process background simulator until woken by an HTTP request. For 24/7 uninterrupted simulation, upgrade to a Starter instance or run a lightweight uptime ping against `/api/health`.

### Frontend (Vercel)
1. Import the repo into Vercel with **Root Directory** set to `frontend`.
2. Set environment variables:
   - `VITE_API_BASE_URL=https://your-render-service.onrender.com`
   - `VITE_WS_BASE_URL=wss://your-render-service.onrender.com`
3. Deploy. `frontend/vercel.json` handles SPA client-side routing.

### Optional Redis Pub/Sub
Add an Upstash Redis or Render Redis URL to `REDIS_URL`. The backend automatically enables `krikbuzz:match:*` Pub/Sub fanout across multiple Uvicorn instances.
