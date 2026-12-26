from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

PredictionBucket = Literal["0-5", "6-10", "11+"]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    name: str = Field(min_length=2, max_length=80)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: EmailStr) -> str:
        return str(v).strip().lower()

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: EmailStr) -> str:
        return str(v).strip().lower()


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    role: Literal["fan", "admin"] = "fan"
    created_at: Optional[str] = None


class AuthResponse(BaseModel):
    token: str
    user: UserOut


class PredictionRequest(BaseModel):
    innings: int = Field(ge=1, le=2)
    over: int = Field(ge=1, le=20)
    bucket: PredictionBucket


class ChatMessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=400)

    @field_validator("text")
    @classmethod
    def clean_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Message text cannot be empty.")
        return cleaned


class AskMatchRequest(BaseModel):
    question: str = Field(min_length=2, max_length=400)

    @field_validator("question")
    @classmethod
    def clean_question(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Question is too short.")
        return cleaned


class AskMatchResponse(BaseModel):
    answer: str
    grounded: bool = True
    mode: Literal["ai", "fallback", "refusal"] = "fallback"
    facts: List[str] = Field(default_factory=list)


class SimulateRequest(BaseModel):
    count: int = Field(default=1, ge=1, le=12)


class IQAnswerRequest(BaseModel):
    option_index: int = Field(ge=0, le=3)


class BallsResponse(BaseModel):
    balls: List[Dict[str, Any]]
