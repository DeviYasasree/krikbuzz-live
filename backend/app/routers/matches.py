import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.core.security import get_current_user, get_optional_user, require_admin
from app.models.schemas import (
    AskMatchRequest,
    AskMatchResponse,
    BallsResponse,
    ChatMessageRequest,
    IQAnswerRequest,
    PredictionRequest,
    SimulateRequest,
)
from app.services.cricket_iq import submit_iq_answer
from app.services.match_stats import extract_grounded_facts
from app.services.prediction_service import get_match_leaderboard, submit_prediction
from app.services.recap_service import build_live_recap

router = APIRouter(prefix="/api/matches", tags=["matches"])


async def _ensure_match_exists(request: Request, match_id: str) -> Dict[str, Any]:
    db = request.app.state.db
    match = await db.get_match(match_id)
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Match '{match_id}' not found.",
        )
    return match


@router.get("")
async def list_matches(request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    sim = request.app.state.simulator
    hub = request.app.state.hub
    matches = await db.list_matches()
    summaries: List[Dict[str, Any]] = []
    for m in matches:
        snap = await sim.get_match_snapshot(m["match_id"])
        sb = snap["scoreboard"]
        summaries.append({
            "match_id": m["match_id"],
            "title": m["title"],
            "short_title": m["short_title"],
            "series": m.get("series"),
            "venue": m["venue"],
            "format": m.get("format", "T20"),
            "status": sb["status"],
            "cycle": sb["cycle"],
            "seq": sb["seq"],
            "current_innings": sb["current_innings"],
            "current_over": sb["current_over"],
            "next_over": sb["next_over"],
            "batting_team": sb["batting_team"],
            "batting_short": sb["batting_short"],
            "bowling_short": sb["bowling_short"],
            "runs": sb["runs"],
            "wickets": sb["wickets"],
            "overs": sb["overs"],
            "run_rate": sb["run_rate"],
            "target": sb["target"],
            "prediction_target": sb["prediction_target"],
            "viewers": hub.get_viewer_count(m["match_id"]),
        })
    return {"matches": summaries}


@router.get("/{match_id}")
async def get_match_detail(
    match_id: str,
    request: Request,
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    sim = request.app.state.simulator
    db = request.app.state.db
    hub = request.app.state.hub

    snap = await sim.get_match_snapshot(match_id)
    sb = snap["scoreboard"]
    stored_recaps = await db.get_innings_recaps(match_id, sb["cycle"])
    recap = build_live_recap(sb, snap["deliveries"], snap["pulse"], stored_recaps)
    recent_balls = await db.get_deliveries_since(match_id, since_seq=max(0, sb["seq"] - 30), limit=30)
    recent_balls.reverse()

    return {
        "match_id": match_id,
        "scoreboard": sb,
        "pulse": snap["pulse"],
        "recap": recap,
        "recent_commentary": [
            {
                "seq": d["seq"],
                "innings": d["innings"],
                "over": d["over"],
                "display_over": d.get("display_over"),
                "label": d.get("label"),
                "batter": d["batter"],
                "bowler": d["bowler"],
                "runs_bat": d.get("runs_bat", 0),
                "total_runs": d.get("total_runs", 0),
                "is_wicket": d.get("is_wicket", False),
                "is_legal": d.get("is_legal", True),
                "score_after": d.get("score_after"),
                "commentary": d.get("commentary"),
                "commentary_source": d.get("commentary_source"),
                "timestamp": d.get("timestamp"),
            }
            for d in recent_balls
        ],
        "viewers": hub.get_viewer_count(match_id),
        "authenticated": user is not None,
    }


@router.get("/{match_id}/balls", response_model=BallsResponse)
async def get_match_balls(
    match_id: str,
    request: Request,
    since: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    db = request.app.state.db
    balls = await db.get_deliveries_since(match_id, since_seq=since, limit=limit)
    return {"balls": balls}


@router.post("/{match_id}/predictions", status_code=status.HTTP_201_CREATED)
async def create_prediction(
    match_id: str,
    payload: PredictionRequest,
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    sim = request.app.state.simulator
    db = request.app.state.db
    snap = await sim.get_match_snapshot(match_id)
    sb = snap["scoreboard"]

    if sb["status"] == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This match cycle has just finished. Wait for the next cycle to begin.",
        )

    prediction = await submit_prediction(
        db=db,
        user=user,
        match_id=match_id,
        current_cycle=sb["cycle"],
        current_innings=sb["current_innings"],
        current_over=sb["current_over"],
        max_overs=sb["max_overs"],
        innings=payload.innings,
        over=payload.over,
        bucket=payload.bucket,
    )
    return {"prediction": prediction}


@router.get("/{match_id}/predictions/me")
async def get_my_predictions(
    match_id: str,
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    db = request.app.state.db
    items = await db.get_user_predictions(user["id"], match_id=match_id, limit=100)
    return {"predictions": items}


@router.get("/{match_id}/leaderboard")
async def get_leaderboard(
    match_id: str,
    request: Request,
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    db = request.app.state.db
    rows = await get_match_leaderboard(
        db=db,
        match_id=match_id,
        current_user_id=user["id"] if user else None,
    )
    return {"match_id": match_id, "leaderboard": rows}


@router.get("/{match_id}/chat")
async def get_chat_history(
    match_id: str,
    request: Request,
    limit: int = Query(default=100, ge=1, le=200),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    db = request.app.state.db
    messages = await db.get_chat_messages(match_id, limit=limit)
    return {"match_id": match_id, "messages": messages}


@router.post("/{match_id}/chat", status_code=status.HTTP_201_CREATED)
async def post_chat_message(
    match_id: str,
    payload: ChatMessageRequest,
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    limiter = request.app.state.rate_limiter
    ai = request.app.state.ai
    db = request.app.state.db
    hub = request.app.state.hub

    # Server-side rate limiting: max 5 messages per 10 seconds per user
    allowed_rate, retry_after = await limiter.check_and_record(user["id"])
    if not allowed_rate:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded (max {limiter.max_messages} messages per {limiter.window_seconds}s). Try again in {retry_after}s.",
            headers={"Retry-After": str(retry_after)},
        )

    # AI / deterministic moderation (HTTP 422 on blocked content; NEVER persisted!)
    mod_allowed, mod_reason, mod_category, mod_source = await ai.moderate_chat(payload.text)
    if not mod_allowed:
        raise HTTPException(
            status_code=422,
            detail={
                "message": mod_reason,
                "category": mod_category,
                "moderation_source": mod_source,
            },
        )

    message_doc = {
        "id": str(uuid.uuid4()),
        "match_id": match_id,
        "user_id": user["id"],
        "username": user["name"],
        "role": user.get("role", "fan"),
        "text": payload.text,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    saved = await db.insert_chat_message(message_doc)

    # Broadcast realtime message to connected fans
    await hub.publish(
        match_id,
        {
            "type": "chat",
            "match_id": match_id,
            "message": saved,
        },
    )
    return {"message": saved}


@router.post("/{match_id}/ask", response_model=AskMatchResponse)
async def ask_the_match(
    match_id: str,
    payload: AskMatchRequest,
    request: Request,
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    sim = request.app.state.simulator
    ai = request.app.state.ai

    snap = await sim.get_match_snapshot(match_id)
    has_data, facts, det_answer = extract_grounded_facts(
        question=payload.question,
        scoreboard=snap["scoreboard"],
        cycle_deliveries=snap["deliveries"],
        pulse=snap["pulse"],
    )
    answer, mode = await ai.format_grounded_answer(
        question=payload.question,
        has_data=has_data,
        facts=facts,
        deterministic_answer=det_answer,
    )
    return {
        "answer": answer,
        "grounded": has_data,
        "mode": mode,
        "facts": facts,
    }


@router.post("/{match_id}/simulate")
async def simulate_match(
    match_id: str,
    request: Request,
    payload: SimulateRequest = SimulateRequest(),
    admin: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    """Admin-only endpoint to manually advance the match by 1..12 deliveries."""
    await _ensure_match_exists(request, match_id)
    sim = request.app.state.simulator
    results = []
    for _ in range(payload.count):
        res = await sim.step_match(match_id, emit_ws=True, trigger_ai=True)
        results.append({
            "seq": res["delivery"]["seq"],
            "label": res["delivery"]["label"],
            "display_over": res["delivery"]["display_over"],
            "score_after": res["delivery"]["score_after"],
            "over_completed": res["meta"]["over_completed"],
            "scored_predictions": res["scored_predictions"],
        })
    return {
        "match_id": match_id,
        "triggered_by": admin["email"],
        "simulated_count": len(results),
        "deliveries": results,
    }


@router.get("/{match_id}/pulse")
async def get_match_pulse(match_id: str, request: Request) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    snap = await request.app.state.simulator.get_match_snapshot(match_id)
    return {"match_id": match_id, "pulse": snap["pulse"]}


@router.get("/{match_id}/recap")
async def get_match_recap(match_id: str, request: Request) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    db = request.app.state.db
    snap = await request.app.state.simulator.get_match_snapshot(match_id)
    stored_recaps = await db.get_innings_recaps(match_id, snap["scoreboard"]["cycle"])
    recap = build_live_recap(snap["scoreboard"], snap["deliveries"], snap["pulse"], stored_recaps)
    return recap


@router.get("/{match_id}/iq")
async def get_cricket_iq(
    match_id: str,
    request: Request,
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
) -> Dict[str, Any]:
    await _ensure_match_exists(request, match_id)
    db = request.app.state.db
    questions = await db.get_iq_questions(match_id, limit=10)
    user_answers_map: Dict[tuple, Dict[str, Any]] = {}
    if user:
        answers = await db.get_user_iq_answers(user["id"], match_id=match_id)
        for a in answers:
            user_answers_map[(int(a["cycle"]), int(a["innings"]), int(a["over"]))] = a

    out = []
    for q in questions:
        key = (int(q.get("cycle", 1)), int(q["innings"]), int(q["over"]))
        ua = user_answers_map.get(key)
        item = {
            "id": q["id"],
            "match_id": q["match_id"],
            "cycle": q.get("cycle", 1),
            "innings": q["innings"],
            "over": q["over"],
            "question": q["question"],
            "options": q["options"],
            "points": q["points"],
            "created_at": q["created_at"],
            "answered": ua is not None,
            "user_answer": (
                {
                    "option_index": ua["option_index"],
                    "is_correct": ua["is_correct"],
                    "points": ua["points"],
                    "correct_index": q["correct_index"],
                    "explanation": q["explanation"],
                }
                if ua
                else None
            ),
        }
        out.append(item)
    return {"match_id": match_id, "questions": out}


@router.post("/{match_id}/iq/{innings}/{over}/answer")
async def answer_cricket_iq(
    match_id: str,
    innings: int,
    over: int,
    payload: IQAnswerRequest,
    request: Request,
    cycle: Optional[int] = Query(default=None),
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    match = await _ensure_match_exists(request, match_id)
    target_cycle = cycle if cycle is not None else int(match.get("cycle", 1))
    result = await submit_iq_answer(
        db=request.app.state.db,
        user=user,
        match_id=match_id,
        cycle=target_cycle,
        innings=innings,
        over=over,
        option_index=payload.option_index,
    )
    return {"result": result}
