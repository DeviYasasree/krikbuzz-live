import re
from typing import Any, Dict, List, Optional, Tuple

REFUSAL_MESSAGE = "I don't have enough verified match data to answer that question."


def _format_over_balls(deliveries: List[Dict[str, Any]], innings: int, over: int) -> Dict[str, Any]:
    balls = [d for d in deliveries if int(d["innings"]) == innings and int(d["over"]) == over]
    runs = sum(int(d["total_runs"]) for d in balls)
    wickets = sum(1 for d in balls if d.get("is_wicket"))
    fours = sum(1 for d in balls if int(d.get("runs_bat", 0)) == 4)
    sixes = sum(1 for d in balls if int(d.get("runs_bat", 0)) == 6)
    dots = sum(1 for d in balls if d.get("is_legal", True) and int(d["total_runs"]) == 0)
    labels = [d.get("label", str(d["total_runs"])) for d in balls]
    bowler = balls[0]["bowler"] if balls else None
    return {
        "innings": innings,
        "over": over,
        "bowler": bowler,
        "runs": runs,
        "wickets": wickets,
        "fours": fours,
        "sixes": sixes,
        "dots": dots,
        "labels": labels,
        "ball_count": len(balls),
    }


def extract_grounded_facts(
    question: str,
    scoreboard: Dict[str, Any],
    cycle_deliveries: List[Dict[str, Any]],
    pulse: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, List[str], str]:
    """
    Deterministically retrieve verified match facts for a user question.
    Returns (has_verified_data, fact_lines, deterministic_answer).
    NEVER invents stats — returns REFUSAL_MESSAGE when data is unavailable.
    """
    q = question.strip().lower()

    if not cycle_deliveries:
        return False, [], REFUSAL_MESSAGE

    innings_list = scoreboard.get("innings", [])
    current_inn = innings_list[-1] if innings_list else {}
    all_batters: List[Dict[str, Any]] = []
    all_bowlers: List[Dict[str, Any]] = []
    for inn in innings_list:
        all_batters.extend([{**b, "team": inn["batting_short"]} for b in inn.get("batters", [])])
        all_bowlers.extend([{**bw, "team": inn["bowling_short"]} for bw in inn.get("bowlers", [])])

    # Explicit unsupported / out-of-scope keywords (never hallucinate external trivia!)
    unsupported_patterns = [
        r"\bweather\b", r"\brain\b", r"\btemperature\b", r"\bhumidity\b", r"\bpitch report\b",
        r"\bsalary\b", r"\bauction\b", r"\bprice\b", r"\bcontract\b", r"\bcoach\b",
        r"\bowner\b", r"\bnet worth\b", r"\bcareer\b", r"\btest match\b", r"\bodi\b",
        r"\bworld cup\b", r"\bbirthday\b", r"\bage\b", r"\bwife\b", r"\bfamily\b",
        r"\bwho will win\b", r"\bwin probability\b", r"\bforecast\b", r"\bpredict the winner\b",
        r"\bbreakfast\b", r"\bdinner\b", r"\bjersey\b", r"\battendance\b", r"\bcrowd\b",
        r"\bumpire\b", r"\btoss\b", r"\bpresident\b", r"\bprime minister\b", r"\bcrypto\b",
        r"\bstock\b", r"\bbitcoin\b",
    ]
    if any(re.search(p, q) for p in unsupported_patterns):
        return False, [], REFUSAL_MESSAGE

    facts: List[str] = []

    # 1. Specific over query (e.g., "over 3", "in the 2nd over")
    over_match = re.search(r"\bover\s+(\d+)\b", q) or re.search(r"\b(\d+)(?:st|nd|rd|th)\s+over\b", q)
    if over_match:
        target_over = int(over_match.group(1))
        inn_num = current_inn.get("innings", 1)
        if "first innings" in q or "1st innings" in q:
            inn_num = 1
        elif "second innings" in q or "2nd innings" in q:
            inn_num = 2
        info = _format_over_balls(cycle_deliveries, inn_num, target_over)
        if info["ball_count"] == 0:
            return False, [], REFUSAL_MESSAGE
        seq_str = " ".join(info["labels"])
        facts.append(f"Innings {inn_num}, Over {target_over}: {info['runs']} runs, {info['wickets']} wicket(s), bowled by {info['bowler']}.")
        facts.append(f"Ball sequence: {seq_str} ({info['fours']} four(s), {info['sixes']} six(es), {info['dots']} dot ball(s)).")
        ans = (
            f"In Over {target_over} of innings {inn_num}, {info['bowler']} conceded {info['runs']} run(s) "
            f"and took {info['wickets']} wicket(s). Sequence: {seq_str}."
        )
        return True, facts, ans

    # 2. Last / previous over
    if any(kw in q for kw in ("last over", "previous over", "recent over", "latest over")):
        inn_num = current_inn.get("innings", 1)
        completed_overs = scoreboard.get("completed_overs", 0)
        target_over = completed_overs if completed_overs >= 1 else scoreboard.get("current_over", 1)
        info = _format_over_balls(cycle_deliveries, inn_num, target_over)
        if info["ball_count"] == 0:
            return False, [], REFUSAL_MESSAGE
        seq_str = " ".join(info["labels"])
        facts.append(f"Last over (Innings {inn_num}, Over {target_over}): {info['runs']} runs, {info['wickets']} wicket(s).")
        facts.append(f"Bowler: {info['bowler']}. Balls: {seq_str}.")
        label = "the last completed over" if completed_overs >= 1 else "the ongoing opening over"
        ans = (
            f"In {label} (Over {target_over}), {info['runs']} run(s) were scored off {info['bowler']} "
            f"with {info['wickets']} wicket(s). Sequence: {seq_str}."
        )
        return True, facts, ans

    # 3. Top scorer / highest run scorer / leading batter
    if any(kw in q for kw in ("top scorer", "highest scorer", "most runs", "leading batter", "leading scorer", "best batter")):
        if not all_batters:
            return False, [], REFUSAL_MESSAGE
        top = max(all_batters, key=lambda b: (b["runs"], -b["balls"]))
        facts.append(f"Top scorer: {top['name']} ({top['team']}) with {top['runs']} runs off {top['balls']} balls ({top['fours']}x4, {top['sixes']}x6, SR {top['strike_rate']}).")
        ans = (
            f"{top['name']} ({top['team']}) is the top scorer with {top['runs']} runs off "
            f"{top['balls']} balls, including {top['fours']} four(s) and {top['sixes']} six(es) "
            f"(strike rate {top['strike_rate']})."
        )
        return True, facts, ans

    # 4. Top wicket-taker / best bowler / most wickets
    if any(kw in q for kw in ("most wickets", "top bowler", "best bowler", "highest wicket", "leading wicket")):
        if not all_bowlers:
            return False, [], REFUSAL_MESSAGE
        top_bw = max(all_bowlers, key=lambda bw: (bw["wickets"], -bw["economy"]))
        facts.append(f"Leading bowler: {top_bw['name']} ({top_bw['team']}) — {top_bw['wickets']} wicket(s) for {top_bw['runs']} runs in {top_bw['overs']} overs (economy {top_bw['economy']}).")
        ans = (
            f"{top_bw['name']} ({top_bw['team']}) leads the bowling with {top_bw['wickets']} wicket(s) "
            f"in {top_bw['overs']} overs, conceding {top_bw['runs']} runs (economy {top_bw['economy']})."
        )
        return True, facts, ans

    # 5. Current batter / striker
    if any(kw in q for kw in ("current batter", "current batsman", "on strike", "striker", "batting now")):
        striker = current_inn.get("striker")
        active = current_inn.get("active_batters", [])
        s_stat = next((b for b in active if b["name"] == striker), None)
        ns_stat = next((b for b in active if b["name"] != striker), None)
        if not s_stat:
            return False, [], REFUSAL_MESSAGE
        facts.append(f"Striker: {s_stat['name']} — {s_stat['runs']}({s_stat['balls']}), {s_stat['fours']}x4, {s_stat['sixes']}x6, SR {s_stat['strike_rate']}.")
        if ns_stat:
            facts.append(f"Non-striker: {ns_stat['name']} — {ns_stat['runs']}({ns_stat['balls']}), SR {ns_stat['strike_rate']}.")
        ans = (
            f"{s_stat['name']} is currently on strike with {s_stat['runs']} runs off {s_stat['balls']} balls "
            f"({s_stat['fours']} four(s), {s_stat['sixes']} six(es), SR {s_stat['strike_rate']})."
        )
        if ns_stat:
            ans += f" {ns_stat['name']} is at the other end on {ns_stat['runs']}({ns_stat['balls']})."
        return True, facts, ans

    # 6. Current bowler
    if any(kw in q for kw in ("current bowler", "bowling now", "who is bowling")):
        bw = current_inn.get("current_bowler_stats", {})
        if not bw or not bw.get("name"):
            return False, [], REFUSAL_MESSAGE
        facts.append(f"Current bowler: {bw['name']} — {bw['wickets']}/{bw['runs']} in {bw['overs']} overs (economy {bw['economy']}).")
        ans = (
            f"{bw['name']} is currently bowling with figures of {bw['wickets']}/{bw['runs']} "
            f"in {bw['overs']} overs (economy {bw['economy']})."
        )
        return True, facts, ans

    # 7. Boundaries / fours / sixes
    if any(kw in q for kw in ("boundar", "four", "six", "4s", "6s")):
        total_fours = sum(int(i.get("fours", 0)) for i in innings_list)
        total_sixes = sum(int(i.get("sixes", 0)) for i in innings_list)
        curr_fours = int(current_inn.get("fours", 0))
        curr_sixes = int(current_inn.get("sixes", 0))
        facts.append(f"Match boundaries so far: {total_fours + total_sixes} total ({total_fours} fours, {total_sixes} sixes).")
        facts.append(f"Current innings ({current_inn.get('batting_short', '')}): {curr_fours} fours, {curr_sixes} sixes.")
        ans = (
            f"There have been {total_fours + total_sixes} boundaries in the match so far: "
            f"{total_fours} four(s) and {total_sixes} six(es). "
            f"In the current innings, {current_inn.get('batting_short', 'the batting side')} "
            f"has hit {curr_fours} four(s) and {curr_sixes} six(es)."
        )
        return True, facts, ans

    # 8. Wickets / fall of wickets
    if any(kw in q for kw in ("wicket", "dismiss", "out so far", "fall of")):
        curr_wkts = current_inn.get("wickets", 0)
        fow = current_inn.get("fall_of_wickets", [])
        total_wkts = sum(int(i.get("wickets", 0)) for i in innings_list)
        facts.append(f"Current innings wickets fallen: {curr_wkts} ({current_inn.get('batting_short', '')} {current_inn.get('runs', 0)}/{curr_wkts}). Total match wickets: {total_wkts}.")
        if fow:
            fow_str = ", ".join(f"{w['batter']} ({w['score']}/{w['wicket']} in {w['overs']})" for w in fow[-5:])
            facts.append(f"Recent wickets: {fow_str}.")
        ans = f"{curr_wkts} wicket(s) have fallen in the current innings ({current_inn.get('runs', 0)}/{curr_wkts} in {current_inn.get('overs', '0.0')} overs)."
        if fow:
            last_w = fow[-1]
            ans += f" Most recent: {last_w['batter']} ({last_w['type']} off {last_w['bowler']}) at {last_w['score']}/{last_w['wicket']}."
        return True, facts, ans

    # 9. Run rate / required run rate / target
    if any(kw in q for kw in ("run rate", "crr", "rrr", "required", "target")):
        crr = scoreboard.get("run_rate", 0.0)
        target = scoreboard.get("target")
        rrr = scoreboard.get("required_run_rate")
        facts.append(f"Current score: {scoreboard.get('batting_short')} {scoreboard.get('runs')}/{scoreboard.get('wickets')} in {scoreboard.get('overs')} overs. Current run rate: {crr}.")
        ans = f"The current run rate is {crr} ({scoreboard.get('batting_short')} {scoreboard.get('runs')}/{scoreboard.get('wickets')} in {scoreboard.get('overs')} overs)."
        if target is not None:
            facts.append(f"Target: {target}. Runs needed: {scoreboard.get('runs_needed')} in {scoreboard.get('balls_remaining')} balls (RRR {rrr}).")
            ans += f" Chasing {target}, they need {scoreboard.get('runs_needed')} runs off {scoreboard.get('balls_remaining')} balls (required run rate: {rrr})."
        return True, facts, ans

    # 10. Extras / dot balls / partnership
    if any(kw in q for kw in ("extra", "wide", "no ball", "bye")):
        ex = current_inn.get("extras", {})
        facts.append(f"Extras in current innings: {ex.get('total', 0)} (wides: {ex.get('wides', 0)}, no-balls: {ex.get('no_balls', 0)}, byes: {ex.get('byes', 0)}, leg-byes: {ex.get('leg_byes', 0)}).")
        ans = (
            f"There are {ex.get('total', 0)} extra(s) in the current innings: "
            f"{ex.get('wides', 0)} wide(s), {ex.get('no_balls', 0)} no-ball(s), "
            f"{ex.get('byes', 0)} bye(s), and {ex.get('leg_byes', 0)} leg-bye(s)."
        )
        return True, facts, ans

    if "dot" in q:
        dots = int(current_inn.get("dots", 0))
        facts.append(f"Dot balls in current innings: {dots} out of {current_inn.get('legal_balls', 0)} legal deliveries.")
        ans = f"There have been {dots} dot ball(s) in the current innings out of {current_inn.get('legal_balls', 0)} legal deliveries."
        return True, facts, ans

    if "partnership" in q:
        cp = current_inn.get("current_partnership", {})
        b_names = " & ".join(cp.get("batters", []))
        facts.append(f"Current partnership: {cp.get('runs', 0)} runs off {cp.get('balls', 0)} balls ({b_names}).")
        ans = f"The current partnership between {b_names} is worth {cp.get('runs', 0)} run(s) off {cp.get('balls', 0)} legal ball(s)."
        return True, facts, ans

    # 11. Momentum / Match Pulse
    if any(kw in q for kw in ("momentum", "pulse", "pressure", "who is on top")):
        if not pulse:
            return False, [], REFUSAL_MESSAGE
        facts.append(f"Match Pulse: {pulse.get('label')} (momentum {pulse.get('momentum_score')}, pressure {pulse.get('pressure_index')}/100, trend: {pulse.get('trend')}).")
        facts.append(pulse.get("explanation", ""))
        return True, [f for f in facts if f], f"{pulse.get('label')}: {pulse.get('explanation')}"

    # 12. Specific player lookup by name
    matched_batter = next((b for b in all_batters if b["name"].lower().split()[0] in q or b["name"].lower() in q), None)
    if matched_batter:
        status_str = f"out ({matched_batter['dismissal']})" if matched_batter["out"] else "not out"
        facts.append(f"{matched_batter['name']} ({matched_batter['team']}): {matched_batter['runs']}({matched_batter['balls']}), {matched_batter['fours']}x4, {matched_batter['sixes']}x6, SR {matched_batter['strike_rate']}, {status_str}.")
        ans = (
            f"{matched_batter['name']} ({matched_batter['team']}) has scored {matched_batter['runs']} run(s) "
            f"off {matched_batter['balls']} ball(s) ({matched_batter['fours']} four(s), {matched_batter['sixes']} six(es), "
            f"strike rate {matched_batter['strike_rate']}) — {status_str}."
        )
        return True, facts, ans

    matched_bowler = next((bw for bw in all_bowlers if bw["name"].lower().split()[0] in q or bw["name"].lower() in q), None)
    if matched_bowler:
        facts.append(f"{matched_bowler['name']} ({matched_bowler['team']}): {matched_bowler['wickets']}/{matched_bowler['runs']} in {matched_bowler['overs']} overs, econ {matched_bowler['economy']}.")
        ans = (
            f"{matched_bowler['name']} ({matched_bowler['team']}) has bowling figures of "
            f"{matched_bowler['wickets']}/{matched_bowler['runs']} in {matched_bowler['overs']} overs "
            f"(economy {matched_bowler['economy']})."
        )
        return True, facts, ans

    # 13. General score / match status
    if any(kw in q for kw in ("score", "status", "summary", "how is the match", "what is happening", "innings")):
        facts.append(f"{scoreboard.get('title')} — {scoreboard.get('batting_team')} {scoreboard.get('runs')}/{scoreboard.get('wickets')} in {scoreboard.get('overs')} overs (CRR {scoreboard.get('run_rate')}).")
        ans = (
            f"{scoreboard.get('batting_team')} are {scoreboard.get('runs')}/{scoreboard.get('wickets')} "
            f"in {scoreboard.get('overs')} overs (run rate {scoreboard.get('run_rate')}). "
            f"{scoreboard.get('striker')} and {scoreboard.get('non_striker')} are at the crease, "
            f"with {scoreboard.get('current_bowler')} bowling."
        )
        if scoreboard.get("target") is not None:
            ans += f" Target is {scoreboard.get('target')} ({scoreboard.get('runs_needed')} needed off {scoreboard.get('balls_remaining')} balls)."
        return True, facts, ans

    # Unknown / ungrounded question -> honest refusal!
    return False, [], REFUSAL_MESSAGE
