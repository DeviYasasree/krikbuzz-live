import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from app.db.base import DatabaseStore, DuplicateRecordError

BUCKET_ORDER = ["0-5", "6-10", "11+"]


def runs_to_bucket(runs: int) -> str:
    if runs <= 5:
        return "0-5"
    if runs <= 10:
        return "6-10"
    return "11+"


def calculate_prediction_points(predicted_bucket: str, actual_bucket: str) -> tuple[int, str]:
    """
    Score a prediction:
    - Exact bucket match: 10 points
    - Adjacent bucket: 3 points
    - Otherwise: 0 points
    """
    p_idx = BUCKET_ORDER.index(predicted_bucket)
    a_idx = BUCKET_ORDER.index(actual_bucket)
    diff = abs(p_idx - a_idx)
    if diff == 0:
        return 10, "exact"
    if diff == 1:
        return 3, "adjacent"
    return 0, "miss"


async def submit_prediction(
    db: DatabaseStore,
    user: Dict[str, Any],
    match_id: str,
    current_cycle: int,
    current_innings: int,
    current_over: int,
    max_overs: int,
    innings: int,
    over: int,
    bucket: str,
) -> Dict[str, Any]:
    """Validate lock rules and persist a unique prediction atomically."""
    if bucket not in BUCKET_ORDER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid bucket '{bucket}'. Allowed buckets: 0-5, 6-10, 11+.",
        )

    if innings < 1 or innings > 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Innings must be 1 or 2.",
        )

    if over < 1 or over > max_overs:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Over must be between 1 and {max_overs}.",
        )

    # Lock check: predictions lock as soon as the over starts!
    if innings < current_innings:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Innings {innings} has already completed. Predictions are locked.",
        )
    if innings == current_innings and over <= current_over:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Over {over} of innings {innings} has already started and is locked. "
                f"Predict over {min(max_overs, current_over + 1)} or later."
            ),
        )

    doc = {
        "id": str(uuid.uuid4()),
        "match_id": match_id,
        "cycle": current_cycle,
        "user_id": user["id"],
        "username": user["name"],
        "innings": int(innings),
        "over": int(over),
        "bucket": bucket,
        "status": "pending",
        "actual_runs": None,
        "actual_bucket": None,
        "points": 0,
        "outcome": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "scored_at": None,
    }
    try:
        return await db.create_prediction(doc)
    except DuplicateRecordError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"You have already submitted a prediction for innings {innings}, over {over}.",
        )


async def score_over_predictions(
    db: DatabaseStore,
    match_id: str,
    cycle: int,
    innings: int,
    over: int,
    actual_runs: int,
) -> List[Dict[str, Any]]:
    """Atomically score all pending predictions for a completed over."""
    pending = await db.get_pending_predictions(match_id, cycle, innings, over)
    if not pending:
        return []

    actual_bucket = runs_to_bucket(actual_runs)
    scored_at = datetime.now(timezone.utc).isoformat()
    scored_results: List[Dict[str, Any]] = []

    for pred in pending:
        points, outcome = calculate_prediction_points(pred["bucket"], actual_bucket)
        updated = await db.mark_prediction_scored(
            prediction_id=pred["id"],
            actual_runs=actual_runs,
            actual_bucket=actual_bucket,
            points=points,
            outcome=outcome,
            scored_at=scored_at,
        )
        if updated:
            scored_results.append(updated)
    return scored_results


async def get_match_leaderboard(
    db: DatabaseStore, match_id: str, current_user_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Compute ranked leaderboard from persisted predictions (IQ points kept separate)."""
    predictions = await db.get_match_predictions(match_id)
    iq_answers = await db.get_match_iq_answers(match_id)

    stats: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {
            "user_id": "",
            "username": "Fan",
            "total_points": 0,
            "correct_predictions": 0,
            "adjacent_predictions": 0,
            "scored_predictions": 0,
            "total_predictions": 0,
            "iq_points": 0,
        }
    )

    for p in predictions:
        uid = p["user_id"]
        entry = stats[uid]
        entry["user_id"] = uid
        entry["username"] = p.get("username") or entry["username"]
        entry["total_predictions"] += 1
        if p.get("status") == "scored":
            entry["scored_predictions"] += 1
            entry["total_points"] += int(p.get("points", 0))
            if p.get("outcome") == "exact":
                entry["correct_predictions"] += 1
            elif p.get("outcome") == "adjacent":
                entry["adjacent_predictions"] += 1

    # Track Cricket IQ points separately so mandatory prediction ranking rules remain pure
    for a in iq_answers:
        uid = a["user_id"]
        entry = stats[uid]
        entry["user_id"] = uid
        entry["username"] = a.get("username") or entry["username"]
        entry["iq_points"] += int(a.get("points", 0))

    rows: List[Dict[str, Any]] = []
    for entry in stats.values():
        scored = entry["scored_predictions"]
        accuracy = round((entry["correct_predictions"] / scored) * 100.0, 1) if scored > 0 else 0.0
        rows.append({
            **entry,
            "accuracy": accuracy,
            "is_current_user": bool(current_user_id and entry["user_id"] == current_user_id),
        })

    # Rank strictly by prediction points, then exact hits, then accuracy, then name
    rows.sort(
        key=lambda r: (
            -r["total_points"],
            -r["correct_predictions"],
            -r["accuracy"],
            r["username"].lower(),
        )
    )
    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
    return rows
