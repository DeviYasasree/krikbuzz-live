from typing import Any, Dict, List

from app.services.ai_service import AIService


def _extract_verified_highlights(inn: Dict[str, Any]) -> List[str]:
    highlights: List[str] = []
    batters = inn.get("batters", [])
    if batters:
        top = batters[0]
        highlights.append(
            f"Top scorer: {top['name']} — {top['runs']}({top['balls']}) with {top['fours']}x4 & {top['sixes']}x6."
        )
    bowlers = inn.get("bowlers", [])
    if bowlers:
        top_bw = bowlers[0]
        highlights.append(
            f"Best bowler: {top_bw['name']} — {top_bw['wickets']}/{top_bw['runs']} in {top_bw['overs']} overs."
        )
    over_summaries = inn.get("over_summaries", [])
    if over_summaries:
        big = max(over_summaries, key=lambda o: o["runs"])
        highlights.append(
            f"Biggest over: Over {big['over']} yielded {big['runs']} runs off {big['bowler']}."
        )
    else:
        highlights.append(
            f"Boundaries hit: {inn.get('fours', 0)} four(s) and {inn.get('sixes', 0)} six(es)."
        )
    return highlights[:3]


def build_live_recap(
    scoreboard: Dict[str, Any],
    cycle_deliveries: List[Dict[str, Any]],
    pulse: Dict[str, Any],
    stored_recaps: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Assemble Smart Match Recap purely from persisted match data."""
    innings_list = scoreboard.get("innings", [])
    current_inn = innings_list[-1] if innings_list else {}

    key_boundaries = [
        {
            "seq": d["seq"],
            "innings": d["innings"],
            "over": d.get("display_over", str(d["over"])),
            "batter": d["batter"],
            "bowler": d["bowler"],
            "runs": d["runs_bat"],
        }
        for d in cycle_deliveries
        if int(d.get("runs_bat", 0)) in (4, 6)
    ][-10:]
    key_boundaries.reverse()

    wickets = []
    for inn in innings_list:
        for w in inn.get("fall_of_wickets", []):
            wickets.append({**w, "innings": inn["innings"], "team": inn["batting_short"]})

    partnerships = list(current_inn.get("partnerships", []))
    if current_inn.get("current_partnership", {}).get("balls", 0) > 0:
        partnerships.append({**current_inn["current_partnership"], "active": True})
    partnerships.sort(key=lambda p: -p.get("runs", 0))

    over_summaries = list(current_inn.get("over_summaries", []))
    key_overs = sorted(over_summaries, key=lambda o: -o["runs"])[:5]

    return {
        "match_id": scoreboard["match_id"],
        "cycle": scoreboard["cycle"],
        "status": scoreboard["status"],
        "key_boundaries": key_boundaries,
        "wickets": wickets,
        "partnerships": partnerships[:5],
        "key_overs": key_overs,
        "momentum_swings": pulse.get("swings", []),
        "innings_summaries": stored_recaps,
        "live_highlights": _extract_verified_highlights(current_inn) if current_inn else [],
    }


async def generate_and_build_innings_recap(
    ai: AIService,
    match_id: str,
    cycle: int,
    innings_summary: Dict[str, Any],
) -> Dict[str, Any]:
    highlights = _extract_verified_highlights(innings_summary)
    summary_text, source = await ai.summarize_innings(innings_summary, highlights)
    return {
        "match_id": match_id,
        "cycle": cycle,
        "innings": innings_summary["innings"],
        "batting_team": innings_summary["batting_team"],
        "score": f"{innings_summary['runs']}/{innings_summary['wickets']}",
        "overs": innings_summary["overs"],
        "run_rate": innings_summary["run_rate"],
        "summary": summary_text,
        "highlights": highlights,
        "source": source,
    }
