import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    serialize_user,
    verify_password,
)
from app.db.base import DuplicateRecordError
from app.models.schemas import AuthResponse, LoginRequest, SignupRequest

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    existing = await db.get_user_by_email(payload.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user_doc = {
        "id": str(uuid.uuid4()),
        "email": payload.email,
        "name": payload.name,
        "role": "fan",  # Always assign fan role on public signup
        "password_hash": hash_password(payload.password),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        saved = await db.create_user(user_doc)
    except DuplicateRecordError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    token = create_access_token(
        user_id=saved["id"],
        email=saved["email"],
        role=saved["role"],
        name=saved["name"],
    )
    return {"token": token, "user": serialize_user(saved)}


@router.post("/auth/login", response_model=AuthResponse)
async def login(payload: LoginRequest, request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    user = await db.get_user_by_email(payload.email)
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(
        user_id=user["id"],
        email=user["email"],
        role=user.get("role", "fan"),
        name=user["name"],
    )
    return {"token": token, "user": serialize_user(user)}


@router.get("/auth/me")
async def auth_me(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {"user": user}


@router.get("/profile/me")
async def profile_me(
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    db = request.app.state.db
    predictions = await db.get_user_predictions(user["id"], limit=200)
    iq_answers = await db.get_user_iq_answers(user["id"])

    scored = [p for p in predictions if p.get("status") == "scored"]
    exact_hits = sum(1 for p in scored if p.get("outcome") == "exact")
    adjacent_hits = sum(1 for p in scored if p.get("outcome") == "adjacent")
    total_points = sum(int(p.get("points", 0)) for p in scored)
    accuracy = round((exact_hits / len(scored)) * 100.0, 1) if scored else 0.0
    iq_points = sum(int(a.get("points", 0)) for a in iq_answers)
    iq_correct = sum(1 for a in iq_answers if a.get("is_correct"))
    matches_participated = sorted({p["match_id"] for p in predictions} | {a["match_id"] for a in iq_answers})

    return {
        "user": user,
        "stats": {
            "total_points": total_points,
            "total_predictions": len(predictions),
            "scored_predictions": len(scored),
            "exact_hits": exact_hits,
            "adjacent_hits": adjacent_hits,
            "accuracy": accuracy,
            "iq_points": iq_points,
            "iq_answered": len(iq_answers),
            "iq_correct": iq_correct,
            "matches_participated": matches_participated,
            "matches_count": len(matches_participated),
        },
        "predictions": predictions,
    }
