import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from app.db.base import DatabaseStore, DuplicateRecordError

IQ_POINTS_CORRECT = 5


def _build_numeric_options(correct: int, min_val: int = 0) -> tuple[List[str], int]:
    candidates = {correct}
    for offset in [2, 1, 3, 4, -1, -2, -3]:
        val = correct + offset
        if val >= min_val:
            candidates.add(val)
        if len(candidates) >= 4:
            break
    opts = sorted(candidates)[:4]
    return [str(o) for o in opts], opts.index(correct)


async def generate_iq_question_for_over(
    db: DatabaseStore,
    match_id: str,
    cycle: int,
    innings: int,
    over: int,
    cycle_deliveries: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """
    Generate a verified, deterministic Cricket IQ question from a completed over.
    Stored separately from mandatory prediction scoring.
    """
    over_balls = [
        d for d in cycle_deliveries if int(d["innings"]) == innings and int(d["over"]) == over
    ]
    if not over_balls:
        return None

    batter_runs: Dict[str, int] = defaultdict(int)
    dots = 0
    total_runs = 0
    boundaries = 0
    for d in over_balls:
        total_runs += int(d["total_runs"])
        batter_runs[d["batter"]] += int(d.get("runs_bat", 0))
        if d.get("is_legal", True) and int(d["total_runs"]) == 0:
            dots += 1
        if int(d.get("runs_bat", 0)) in (4, 6):
            boundaries += 1

    # Rotate question style deterministically by over number
    style = over % 3
    if style == 0:
        options, correct_idx = _build_numeric_options(dots, min_val=0)
        prompt = f"How many legal dot balls were bowled in Innings {innings}, Over {over}?"
        explanation = f"Over {over} featured {dots} legal dot ball(s) out of {len(over_balls)} total deliveries."
    elif style == 1:
        options, correct_idx = _build_numeric_options(total_runs, min_val=0)
        prompt = f"How many total runs (including extras) were scored in Innings {innings}, Over {over}?"
        explanation = f"The batting side collected {total_runs} run(s) in Over {over}."
    else:
        options, correct_idx = _build_numeric_options(boundaries, min_val=0)
        prompt = f"How many boundaries (4s and 6s) were hit in Innings {innings}, Over {over}?"
        explanation = f"Over {over} produced {boundaries} boundary/ies."

    # Pick top batter fact as bonus context
    top_batter = max(batter_runs.items(), key=lambda x: x[1]) if batter_runs else ("", 0)
    question = {
        "id": str(uuid.uuid4()),
        "match_id": match_id,
        "cycle": cycle,
        "innings": innings,
        "over": over,
        "question": prompt,
        "options": options,
        "correct_index": correct_idx,
        "explanation": f"{explanation} Top batter in the over: {top_batter[0]} ({top_batter[1]} runs).",
        "points": IQ_POINTS_CORRECT,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return await db.upsert_iq_question(question)


async def submit_iq_answer(
    db: DatabaseStore,
    user: Dict[str, Any],
    match_id: str,
    cycle: int,
    innings: int,
    over: int,
    option_index: int,
) -> Dict[str, Any]:
    q = await db.get_iq_question(match_id, cycle, innings, over)
    if not q:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No Cricket IQ question found for innings {innings}, over {over}.",
        )
    if option_index < 0 or option_index >= len(q["options"]):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid answer option.",
        )

    is_correct = option_index == int(q["correct_index"])
    points = IQ_POINTS_CORRECT if is_correct else 0
    doc = {
        "id": str(uuid.uuid4()),
        "match_id": match_id,
        "cycle": cycle,
        "innings": innings,
        "over": over,
        "user_id": user["id"],
        "username": user["name"],
        "option_index": option_index,
        "is_correct": is_correct,
        "points": points,
        "answered_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        saved = await db.create_iq_answer(doc)
    except DuplicateRecordError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already answered this Cricket IQ question.",
        )
    return {
        **saved,
        "correct_index": q["correct_index"],
        "explanation": q["explanation"],
    }
