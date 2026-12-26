from typing import Any, Dict, List


def compute_match_pulse(cycle_deliveries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Signature Match Pulse Engine — deterministic momentum & pressure analytics
    derived strictly from actual ball-by-ball events.

    IMPORTANT: Momentum is a recent-event swing indicator (-100 bowling to +100 batting),
    NOT a win probability prediction.
    """
    if not cycle_deliveries:
        return {
            "momentum_score": 0,
            "pressure_index": 35,
            "trend": "steady",
            "label": "Opening Stage",
            "dominant_side": "balanced",
            "explanation": "Waiting for the opening deliveries to establish momentum.",
            "timeline": [],
            "swings": [],
        }

    # Build timeline across recent deliveries (compute cumulative rolling 12-ball window)
    timeline: List[Dict[str, Any]] = []
    swings: List[Dict[str, Any]] = []
    prev_score = 0

    # Restrict to current innings for coherent pressure/momentum reading
    current_inn = int(cycle_deliveries[-1].get("innings", 1))
    inn_deliveries = [d for d in cycle_deliveries if int(d.get("innings", 1)) == current_inn]

    for idx in range(len(inn_deliveries)):
        window = inn_deliveries[max(0, idx - 11) : idx + 1]
        raw = 0.0
        dots = 0
        wkts = 0
        boundaries = 0
        runs = 0
        for d in window:
            r = int(d.get("total_runs", 0))
            runs += r
            if d.get("is_wicket"):
                raw -= 28.0
                wkts += 1
            elif int(d.get("runs_bat", 0)) == 6:
                raw += 18.0
                boundaries += 1
            elif int(d.get("runs_bat", 0)) == 4:
                raw += 12.0
                boundaries += 1
            elif r >= 2:
                raw += 4.5
            elif r == 1:
                raw += 1.0
            elif d.get("is_legal", True) and r == 0:
                raw -= 3.5
                dots += 1
            if d.get("extra_type") in ("wide", "no_ball"):
                raw += 3.0

        momentum = int(max(-100, min(100, round(raw))))
        pressure = int(max(10, min(100, round(35 + wkts * 18 + dots * 5 - boundaries * 8 - max(0, runs - 12) * 1.1))))
        cur = inn_deliveries[idx]
        timeline.append({
            "seq": int(cur["seq"]),
            "over": cur.get("display_over", f"{cur['over']}"),
            "momentum": momentum,
            "pressure": pressure,
            "label": cur.get("label", str(cur["total_runs"])),
        })

        delta = momentum - prev_score
        if abs(delta) >= 20:
            reason = (
                f"Wicket of {cur['batter']} ({cur.get('wicket_type')})"
                if cur.get("is_wicket")
                else f"{cur['batter']} hit a {cur['runs_bat']} off {cur['bowler']}"
                if int(cur.get("runs_bat", 0)) in (4, 6)
                else f"Momentum swing ({delta:+d}) after {cur.get('label')} off {cur['bowler']}"
            )
            swings.append({
                "seq": int(cur["seq"]),
                "over": cur.get("display_over", str(cur["over"])),
                "innings": current_inn,
                "delta": delta,
                "momentum_after": momentum,
                "reason": reason,
            })
        prev_score = momentum

    latest = timeline[-1]
    momentum = latest["momentum"]
    pressure = latest["pressure"]

    # Trend compares latest to 4 deliveries ago
    ref_idx = max(0, len(timeline) - 5)
    trend_delta = momentum - timeline[ref_idx]["momentum"]
    if trend_delta >= 12:
        trend = "rising"
    elif trend_delta <= -12:
        trend = "falling"
    else:
        trend = "steady"

    # Last 12 balls factual summary
    recent = inn_deliveries[-12:]
    r_runs = sum(int(d["total_runs"]) for d in recent)
    r_wkts = sum(1 for d in recent if d.get("is_wicket"))
    r_fours = sum(1 for d in recent if int(d.get("runs_bat", 0)) == 4)
    r_sixes = sum(1 for d in recent if int(d.get("runs_bat", 0)) == 6)
    r_dots = sum(1 for d in recent if d.get("is_legal", True) and int(d["total_runs"]) == 0)

    if r_wkts >= 2 or momentum <= -35:
        label = "Bowling Control" if r_wkts < 2 else "Wicket Shock"
        dominant_side = "bowling"
        explanation = f"{r_wkts} wicket(s) and {r_dots} dot ball(s) in the last {len(recent)} deliveries put the batting side under pressure."
    elif momentum >= 30:
        label = "Batting Surge"
        dominant_side = "batting"
        explanation = f"{r_runs} runs with {r_fours} four(s) and {r_sixes} six(es) in the last {len(recent)} deliveries swung momentum to the batters."
    elif pressure >= 65:
        label = "High Pressure"
        dominant_side = "bowling"
        explanation = f"Tight spell: {r_dots} dot ball(s) and {r_wkts} wicket(s) in the last {len(recent)} balls have lifted pressure."
    else:
        label = "Balanced Contest"
        dominant_side = "balanced"
        explanation = f"Even exchange over the last {len(recent)} deliveries: {r_runs} runs, {r_wkts} wicket(s), {r_fours + r_sixes} boundary/ies."

    return {
        "momentum_score": momentum,
        "pressure_index": pressure,
        "trend": trend,
        "trend_delta": trend_delta,
        "label": label,
        "dominant_side": dominant_side,
        "explanation": explanation,
        "window_balls": len(recent),
        "window_runs": r_runs,
        "window_wickets": r_wkts,
        "window_boundaries": r_fours + r_sixes,
        "window_dots": r_dots,
        "timeline": timeline[-30:],
        "swings": swings[-5:],
        "disclaimer": "Deterministic event-based momentum indicator (not a win probability).",
    }
