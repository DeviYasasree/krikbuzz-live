# Krikbuzz Live — System Architecture

## 1. High-Level System Architecture

```mermaid
flowchart LR
    subgraph Clients["Clients (React + Vite + TS)"]
        Web["Browser / Mobile Web"]
    end

    subgraph API["FastAPI Backend Instance(s)"]
        REST["REST Routers\n/api/auth, /api/matches"]
        WS["WebSocket Endpoint\n/ws?matchId=...&since=..."]
        Hub["WebSocketHub\nPer-match lock + ordered writer"]
        Sim["MatchSimulator\nasyncio background task (3s)"]
        Stats["MatchStats & MatchPulse\nDeterministic Engines"]
        AI["AIService\nGemini API + Fallbacks"]
    end

    subgraph Data["Persistence & Scaling"]
        Mongo["MongoDB Atlas (Motor)\nUnique Indexes & Counters"]
        Redis["Redis Pub/Sub (Optional)\nkrikbuzz:match:*"]
    end

    Web <-->|HTTPS REST / JWT| REST
    Web <-->|WSS| WS
    REST --> Mongo
    Sim -->|1. Persist seq BEFORE broadcast| Mongo
    Sim -->|2. Publish ball immediately| Hub
    Sim -.->|3. Async commentary / recap| AI
    AI -.->|4. Persist & emit commentary| Mongo
    AI -.-> Hub
    Hub <-->|Optional fanout| Redis
    Hub <--> WS
    REST --> Stats
    Stats --> AI
```

## 2. Database Schema & Indexes (MongoDB Atlas)

All collections use explicit string UUID `id` fields and compound unique indexes to guarantee invariants under concurrent load.

| Collection | Key Fields | Indexes | Purpose |
| --- | --- | --- | --- |
| `users` | `id`, `email`, `name`, `role` (`fan`\|`admin`), `password_hash`, `created_at` | `email` (unique), `id` (unique) | Auth & RBAC |
| `matches` | `match_id`, `title`, `teams`, `cycle`, `seq`, `status`, `max_overs` | `match_id` (unique) | Match metadata & current cycle |
| `counters` | `_id` (`delivery_seq:{match_id}`), `seq` | `_id` (PK) | Atomic monotonic `seq` via `$inc` |
| `deliveries` | `match_id`, `cycle`, `seq`, `innings`, `over`, `ball_in_over`, `batter`, `bowler`, `runs_bat`, `runs_extras`, `extra_type`, `is_legal`, `is_wicket`, `commentary`, `commentary_source`, `scoreboard_snapshot`, `timestamp` | `(match_id, seq)` (unique), `(match_id, cycle, innings, over)` | Immutable event log & replay source |
| `predictions` | `id`, `match_id`, `cycle`, `user_id`, `username`, `innings`, `over`, `bucket`, `status`, `actual_runs`, `actual_bucket`, `points`, `outcome` | `(match_id, user_id, cycle, innings, over)` (unique), `(match_id, cycle, innings, over, status)` | One prediction per fan per over |
| `chat_messages` | `id`, `match_id`, `user_id`, `username`, `role`, `text`, `created_at` | `(match_id, created_at desc)` | Published fan chat (blocked msgs never saved) |
| `iq_questions` | `id`, `match_id`, `cycle`, `innings`, `over`, `question`, `options`, `correct_index`, `explanation`, `points` | `(match_id, cycle, innings, over)` (unique) | Post-over Cricket IQ trivia |
| `iq_answers` | `id`, `match_id`, `user_id`, `cycle`, `innings`, `over`, `option_index`, `is_correct`, `points` | `(match_id, user_id, cycle, innings, over)` (unique) | Separate IQ scoring |
| `innings_recaps` | `match_id`, `cycle`, `innings`, `summary`, `highlights`, `source` | `(match_id, cycle, innings)` (unique) | Verified AI innings summaries |

## 3. WebSocket Architecture & Race-Condition-Free Replay

Classic naive replay has a race condition: if a client reads missed rows `26..32` from the DB and *then* subscribes to live broadcasts, delivery `33` can either be lost (emitted between read and subscribe) or arrive before `32` (out of order).

Krikbuzz Live eliminates this with a **per-match `asyncio.Lock` and per-connection ordered writer queue**:

1. Client connects to `/ws?matchId=demo&since=25`.
2. Inside `async with match_lock`:
   - Register `ClientSession(last_sent_seq=25, queue=asyncio.Queue())` into the hub **before** querying MongoDB.
   - Start a single dedicated `_writer_loop` task for this socket so concurrent coroutines never interleave sends.
   - Query persisted deliveries where `seq > 25` sorted ascending.
   - Enqueue `replay_start`, then each missed `ball` strictly in ascending `seq` order, updating `session.last_sent_seq = seq`, then `replay_end`.
3. Only after `match_lock` is released can `broadcast_local()` run for this session.
4. `broadcast_local()` acquires the same `match_lock` and **strictly skips** any `ball` event with `seq <= session.last_sent_seq` (deduplication + monotonic guarantee).

Result: **Zero lost balls, zero duplicates, strict ascending sequence order.**

## 4. Event-Driven Match Pipeline & Scoreboard Determinism

1. `MatchSimulator.step_match()` acquires a per-match lock.
2. Allocates the next monotonic `seq` via atomic `next_delivery_seq`.
3. Generates the next cricket delivery (phase-weighted T20 outcomes: powerplay, middle, death).
4. Reconstructs the updated scoreboard purely from persisted cycle deliveries (`reconstruct_scoreboard`).
5. **Persists the delivery to MongoDB BEFORE any WebSocket broadcast.**
6. Broadcasts `{"type": "ball", "seq": seq, ...}` immediately (never waits on Gemini!).
7. Computes and attaches deterministic **Match Pulse** momentum state.
8. If an over just ended, atomically scores all pending predictions for `(match_id, cycle, innings, over)` and generates the **Cricket IQ** question for that over.
9. Schedules an asynchronous background task to generate commentary via Gemini (or deterministic fallback), persist it on the delivery, and emit `{"type": "commentary", "seq": seq, ...}`.

## 5. Prediction Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Open: Next over (over > current_over)
    Open --> Pending: POST /predictions (unique index check)
    Open --> Locked: Current over starts (over <= current_over)
    Pending --> Locked: Over starts (immutable)
    Locked --> Scored: 6th legal ball completes over
    Scored --> LeaderboardUpdated: Exact (+10) / Adjacent (+3) / Miss (0)
```

- Concurrency safety: duplicate or simultaneous submissions from the same user hit MongoDB's unique compound index and cleanly return HTTP `409`.
- Atomic scoring: `mark_prediction_scored()` filters on `status == "pending"` via `find_one_and_update`, preventing double-scoring even under retries.

## 6. AI Grounding Strategy

| Feature | Grounding Mechanism | Fallback if Gemini Unavailable |
| --- | --- | --- |
| Ball Commentary | Minimal JSON of verified delivery only; prompt forbids extra names/stats | Varied deterministic broadcast templates |
| Chat Moderation | Deterministic regex/leetspeak filter runs first; Gemini evaluates remaining banter | Deterministic policy + spam filter (returns HTTP `422`) |
| Ask the Match | `match_stats.py` retrieves verified facts first; unsupported questions return exact refusal message before LLM is even called | Returns deterministic fact-grounded answer directly |
| Innings Recap | Passes 3 pre-computed factual highlights only | Structured factual summary |

## 7. Security Model

- Passwords hashed with `bcrypt` (12 salt rounds).
- Stateless HS256 JWTs with expiration (`JWT_EXPIRE_MINUTES`).
- Public signup hardcodes `role = "fan"`. Admin accounts are provisioned strictly via environment variables (`ADMIN_EMAIL`, `ADMIN_PASSWORD`).
- `POST /api/matches/{id}/simulate` guarded by `require_admin` dependency (`401` unauthenticated, `403` fan).
- CORS restricted via `FRONTEND_ORIGINS`.
- Chat rate limited server-side (5 messages / 10 seconds per user → HTTP `429`).

## 8. Scaling Strategy & Bottlenecks at 100,000 Concurrent Users

If traffic scales to **100,000 concurrent fans on a single live match**:

1. **WebSocket Connection Fanout**: A single Python/Uvicorn process handles ~5k–15k idle WebSockets comfortably before memory/event-loop contention rises. **Solution**: run 10–20 stateless API/WS pods behind an L7 load balancer (ALB/Cloudflare) using Redis Pub/Sub (or NATS JetStream / Kafka for higher durability) so a single simulator worker publishes once and every pod fans out to its local sockets.
2. **Thundering Herd Reconnects**: After a momentary network blip, tens of thousands of clients hitting MongoDB `get_deliveries_since` simultaneously would saturate DB IOPS. **Solution**: serve recent deliveries (e.g., last 300 balls / full innings) from a **Redis Sorted Set / ring buffer cache** (`ZRANGEBYSCORE`), hitting MongoDB only for cold/deep replays; add client-side jittered exponential backoff (already implemented in `useMatchWebSocket.ts`).
3. **Simulator Single-Leader Election**: Running multiple backend replicas must NOT run multiple simulators for `demo`. **Solution**: separate the simulator into a dedicated singleton worker process or acquire a Redis distributed lease (`SET lock:sim:demo token NX EX 10`).
4. **Leaderboard & Chat Write Pressure**: Full in-memory scans of `predictions` don't scale past ~100k records. **Solution**: maintain incremental **Redis Sorted Sets** (`ZINCRBY leaderboard:demo pts user_id`) updated atomically on over scoring, backed by periodic MongoDB aggregation snapshots.
5. **Distributed Rate Limiting**: Replace the in-memory sliding window deque with a Redis Lua script or `INCR`/`EXPIRE` key per `(user_id, window)` so rate limits stay consistent across pods.
6. **AI Rate Limits & Cost**: Commentary is already generated **once per ball** (not per fan!). Keep Ask-the-Match cached per normalized `(match_id, seq, intent)` and rate-limit per user IP/token to control LLM latency and cost.
