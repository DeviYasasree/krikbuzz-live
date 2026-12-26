import asyncio
import json
import random
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from app.config import Settings
from app.core.logging import get_logger
from app.services.match_stats import REFUSAL_MESSAGE

logger = get_logger(__name__)

# Deterministic moderation rules (normalizes leetspeak/spacing while avoiding cricket banter false positives)
_SEVERE_PATTERNS = [
    r"\bf+[\s._*!@$-]*u+[\s._*!@$-]*c+[\s._*!@$-]*k+\b",
    r"\bsh+[\s._*!@$-]*i+[\s._*!@$-]*t+\b",
    r"\bb+[\s._*!@$-]*i+[\s._*!@$-]*t+[\s._*!@$-]*c+[\s._*!@$-]*h+\b",
    r"\ba+[\s._*!@$-]*s+[\s._*!@$-]*s+[\s._*!@$-]*h+[\s._*!@$-]*o+[\s._*!@$-]*l+[\s._*!@$-]*e+\b",
    r"\bb+[\s._*!@$-]*a+[\s._*!@$-]*s+[\s._*!@$-]*t+[\s._*!@$-]*a+[\s._*!@$-]*r+[\s._*!@$-]*d+\b",
    r"\bm+o+t+h+e+r+f+u+c+k\w*",
    r"\bc+u+n+t+\b",
    r"\bd+i+c+k+h*e*a*d*\b",
    r"\bidiot+\b",
    r"\bmoron+\b",
    r"\bretard\w*\b",
    r"\bwhore+\b",
    r"\bslut+\b",
    r"\bn+i+g+g+\w*\b",
    r"\bf+a+g+g*\w*\b",
    r"\bk+i+l+l+\s+(you|yourself|urself|him|her|them)\b",
    r"\bi\s+will\s+(hurt|beat|murder|stab|shoot|attack)\s+you\b",
    r"\bgo\s+die\b",
    r"\bkill\s+urself\b",
    r"\bkys\b",
    r"\bterrorist\w*\b",
    r"\brape\w*\b",
    r"\bmadarchod\w*\b",
    r"\bbehenchod\w*\b",
    r"\bbhosdi\w*\b",
    r"\bchutiya\w*\b",
    r"\bharami\b",
]

_COMPILED_MOD_PATTERNS = [re.compile(p, re.IGNORECASE) for p in _SEVERE_PATTERNS]


def _normalize_for_moderation(text: str) -> str:
    trans = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "@": "a", "$": "s", "!": "i"})
    lowered = text.lower().translate(trans)
    return " ".join(lowered.split())


class AIService:
    """
    Configurable AI integration (Gemini primary) with deterministic fallbacks for:
    1. Ball-by-ball commentary (strictly delivery-grounded)
    2. Chat moderation (blocks abuse, hate, threats; returns HTTP 422 downstream)
    3. Grounded Ask the Match phrasing (never invents stats; refuses unsupported queries)
    4. Innings recap highlights
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.provider = settings.ai_provider
        self.api_key = settings.gemini_api_key.strip()
        self.model = settings.gemini_model.strip() or "gemini-2.5-flash"

    @property
    def is_gemini_active(self) -> bool:
        return self.provider == "gemini" and bool(self.api_key)

    def _call_gemini_sync(self, system_prompt: str, user_prompt: str, max_tokens: int = 180) -> Optional[str]:
        if not self.is_gemini_active:
            return None
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.35,
                "maxOutputTokens": max_tokens,
            },
        }
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=6.0) as resp:
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw)
                candidates = parsed.get("candidates") or []
                if not candidates:
                    return None
                parts = candidates[0].get("content", {}).get("parts") or []
                text = "".join(p.get("text", "") for p in parts).strip()
                return text or None
        except urllib.error.HTTPError as exc:
            logger.warning(f"Gemini API HTTP error {exc.code}; falling back to deterministic logic.")
            return None
        except Exception as exc:
            logger.warning(f"Gemini API unavailable ({exc}); falling back to deterministic logic.")
            return None

    async def _call_gemini(self, system_prompt: str, user_prompt: str, max_tokens: int = 180) -> Optional[str]:
        if not self.is_gemini_active:
            return None
        return await asyncio.to_thread(self._call_gemini_sync, system_prompt, user_prompt, max_tokens)

    # ---------- 1. Commentary ----------
    def _fallback_commentary(self, delivery: Dict[str, Any]) -> str:
        batter = delivery["batter"]
        bowler = delivery["bowler"]
        runs_bat = int(delivery.get("runs_bat", 0))
        extra_type = delivery.get("extra_type")
        is_wicket = bool(delivery.get("is_wicket", False))
        wicket_type = delivery.get("wicket_type") or "out"
        score_after = delivery.get("score_after", "")

        if is_wicket:
            options = [
                f"WICKET! {bowler} strikes — {batter} is dismissed ({wicket_type}). Score moves to {score_after}.",
                f"A crucial breakthrough! {batter} departs ({wicket_type}) off {bowler}.",
                f"Huge moment in the over! {bowler} gets {batter} ({wicket_type}), {score_after}.",
            ]
            return random.choice(options)
        if extra_type == "wide":
            return f"Wide from {bowler} to {batter}. Extra run added to the total ({score_after})."
        if extra_type == "no_ball":
            if runs_bat >= 4:
                return f"No-ball and hammered for {runs_bat} by {batter}! {bowler} concedes big runs."
            return f"Overstepped by {bowler}! No-ball called, {batter} collects {delivery['total_runs']} total run(s)."
        if extra_type == "bye":
            return f"Missed by {batter}, they sneak {delivery['runs_extras']} bye off {bowler}."
        if extra_type == "leg_bye":
            return f"Off the pads of {batter} — {delivery['runs_extras']} leg-bye taken."
        if runs_bat == 6:
            options = [
                f"MAXIMUM! {batter} launches {bowler} high over the ropes for six!",
                f"Clean strike! {batter} sends {bowler} all the way for a massive six.",
                f"Boom! Effortless timing from {batter}, six runs off {bowler}!",
            ]
            return random.choice(options)
        if runs_bat == 4:
            options = [
                f"FOUR! Crisp timing from {batter}, finding the gap off {bowler}.",
                f"Cracked to the boundary! {batter} picks up four off {bowler}.",
                f"Sweetly struck by {batter} — races away for four runs.",
            ]
            return random.choice(options)
        if runs_bat == 3:
            return f"Placed into the deep by {batter}, excellent running for three off {bowler}."
        if runs_bat == 2:
            return f"Good hustle between the wickets — {batter} collects two off {bowler}."
        if runs_bat == 1:
            options = [
                f"{batter} works {bowler} for a quick single to keep the strike rotating.",
                f"Tapped into space by {batter} for one run.",
                f"Easy single taken by {batter} off {bowler}.",
            ]
            return random.choice(options)
        options = [
            f"Dot ball! Tight line from {bowler} keeps {batter} quiet.",
            f"No run. {bowler} hits a disciplined length against {batter}.",
            f"Solid defence from {batter} off {bowler}, dot ball.",
        ]
        return random.choice(options)

    async def generate_commentary(self, delivery: Dict[str, Any]) -> Tuple[str, str]:
        """Generate one short, strictly delivery-grounded commentary line."""
        if self.is_gemini_active:
            system_prompt = (
                "You are a concise cricket broadcast commentator. Write EXACTLY ONE vivid, "
                "natural sentence (max 20 words) describing ONLY the provided delivery JSON. "
                "NEVER invent player names, venues, crowd details, shot directions not implied, "
                "or extra statistics."
            )
            minimal_fact = {
                "over": delivery.get("display_over"),
                "batter": delivery.get("batter"),
                "bowler": delivery.get("bowler"),
                "runs_bat": delivery.get("runs_bat"),
                "runs_extras": delivery.get("runs_extras"),
                "extra_type": delivery.get("extra_type"),
                "is_wicket": delivery.get("is_wicket"),
                "wicket_type": delivery.get("wicket_type"),
                "score_after": delivery.get("score_after"),
            }
            text = await self._call_gemini(system_prompt, json.dumps(minimal_fact), max_tokens=60)
            if text:
                one_line = " ".join(text.strip().strip('"').splitlines())
                return one_line[:220], "gemini"
        return self._fallback_commentary(delivery), "fallback"

    # ---------- 2. Moderation ----------
    def _fallback_moderation(self, text: str) -> Tuple[bool, str, str]:
        normalized = _normalize_for_moderation(text)
        for pattern in _COMPILED_MOD_PATTERNS:
            if pattern.search(normalized) or pattern.search(text):
                return (
                    False,
                    "Message blocked by safety moderation (abusive, hateful, or threatening content).",
                    "policy_violation",
                )
        # Excessive spam (same char repeated 12+ times)
        if re.search(r"(.)\1{11,}", text):
            return False, "Message blocked as spam.", "spam"
        return True, "", "clean"

    async def moderate_chat(self, text: str) -> Tuple[bool, str, str, str]:
        """
        Moderate a fan chat message.
        Returns (allowed, reason, category, source).
        Always runs deterministic filter first as a guaranteed safety net.
        """
        allowed, reason, category = self._fallback_moderation(text)
        if not allowed:
            return False, reason, category, "fallback"

        if self.is_gemini_active:
            system_prompt = (
                "You are a sports fan chat moderator. Allow enthusiastic cricket banter "
                "(e.g., 'what a killer yorker!', 'smashed him!', 'destroy the bowling!'). "
                "Block ONLY abusive, hateful, slurs, harassment, threats, sexual, or seriously "
                "inappropriate messages targeting people. Respond strictly with JSON: "
                '{"allowed": true/false, "reason": "short reason", "category": "clean|abuse|hate|threat|harassment"}'
            )
            raw = await self._call_gemini(system_prompt, f"Message: {text}", max_tokens=80)
            if raw:
                try:
                    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                    parsed = json.loads(cleaned)
                    if isinstance(parsed, dict) and "allowed" in parsed:
                        if not parsed["allowed"]:
                            return (
                                False,
                                str(parsed.get("reason") or "Message violates community guidelines."),
                                str(parsed.get("category") or "policy_violation"),
                                "gemini",
                            )
                        return True, "", "clean", "gemini"
                except Exception:
                    pass
        return True, "", "clean", "fallback"

    # ---------- 3. Ask the Match ----------
    async def format_grounded_answer(
        self,
        question: str,
        has_data: bool,
        facts: List[str],
        deterministic_answer: str,
    ) -> Tuple[str, str]:
        """
        Format verified facts naturally with Gemini when available.
        Refuses honestly when has_data is False — NEVER lets the LLM invent stats!
        """
        if not has_data or not facts:
            return REFUSAL_MESSAGE, "refusal"

        if self.is_gemini_active:
            system_prompt = (
                "You are Krikbuzz Live's grounded match assistant. Answer the user's question "
                "in 1-2 clear sentences using ONLY the VERIFIED FACTS provided below. "
                "Do NOT invent any numbers, names, history, or opinions. If the facts do not "
                f"answer the question, reply strictly with: {REFUSAL_MESSAGE}"
            )
            user_prompt = f"VERIFIED FACTS:\n" + "\n".join(f"- {f}" for f in facts) + f"\n\nQUESTION: {question}"
            text = await self._call_gemini(system_prompt, user_prompt, max_tokens=120)
            if text:
                return text.strip(), "ai"
        return deterministic_answer, "fallback"

    # ---------- 4. Innings Recap Summary ----------
    async def summarize_innings(
        self,
        innings_summary: Dict[str, Any],
        verified_highlights: List[str],
    ) -> Tuple[str, str]:
        fallback = (
            f"{innings_summary['batting_team']} finished on {innings_summary['runs']}/{innings_summary['wickets']} "
            f"in {innings_summary['overs']} overs (run rate {innings_summary['run_rate']})."
        )
        if self.is_gemini_active and verified_highlights:
            system_prompt = (
                "Write a crisp 2-sentence cricket innings recap using ONLY the verified summary "
                "and highlights below. Do NOT invent any players, numbers, or events."
            )
            payload = {
                "batting_team": innings_summary["batting_team"],
                "score": f"{innings_summary['runs']}/{innings_summary['wickets']}",
                "overs": innings_summary["overs"],
                "run_rate": innings_summary["run_rate"],
                "highlights": verified_highlights[:3],
            }
            text = await self._call_gemini(system_prompt, json.dumps(payload), max_tokens=120)
            if text:
                return text.strip(), "gemini"
        return fallback, "fallback"
