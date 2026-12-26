import random
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

MAX_OVERS = 20
MAX_WICKETS = 10

DEMO_MATCH_TEMPLATE: Dict[str, Any] = {
    "match_id": "demo",
    "title": "Mumbai Mavericks vs Bengaluru Challengers",
    "short_title": "MUM vs BLR",
    "series": "Krikbuzz T20 Premier Cup — Live Demo",
    "venue": "Wankhede Stadium, Mumbai",
    "format": "T20",
    "max_overs": MAX_OVERS,
    "status": "live",
    "teams": [
        {
            "id": "mum",
            "name": "Mumbai Mavericks",
            "short_name": "MUM",
            "color": "#3B82F6",
            "players": [
                "Rohan Verma",
                "Aarav Sharma",
                "Siddharth Nair",
                "Kabir Joshi",
                "Ishaan Deshmukh",
                "Pranav Kulkarni",
                "Vikram Rao",
                "Arjun Mehta",
                "Dev Patel",
                "Karan Malhotra",
                "Nikhil Iyer",
            ],
            "bowlers": [
                "Vikram Rao",
                "Arjun Mehta",
                "Dev Patel",
                "Karan Malhotra",
                "Nikhil Iyer",
            ],
        },
        {
            "id": "blr",
            "name": "Bengaluru Challengers",
            "short_name": "BLR",
            "color": "#EF4444",
            "players": [
                "Yashwant Reddy",
                "Dhruv Kapoor",
                "Aditya Menon",
                "Varun Krishnan",
                "Tanmay Shetty",
                "Rishabh Gupta",
                "Surya Prakash",
                "Harshvardhan Gowda",
                "Mohit Chawla",
                "Akash Bhatia",
                "Deepak Sen",
            ],
            "bowlers": [
                "Surya Prakash",
                "Harshvardhan Gowda",
                "Mohit Chawla",
                "Akash Bhatia",
                "Deepak Sen",
            ],
        },
    ],
}


def format_overs(legal_balls: int) -> str:
    """Format legal balls count into standard cricket overs notation (e.g. 3.2)."""
    return f"{legal_balls // 6}.{legal_balls % 6}"


def calculate_run_rate(runs: int, legal_balls: int) -> float:
    """Calculate run rate rounded to 2 decimals. Returns 0.0 if no legal balls bowled."""
    if legal_balls <= 0:
        return 0.0
    return round(runs / (legal_balls / 6.0), 2)


def get_team(match: Dict[str, Any], index: int) -> Dict[str, Any]:
    return match["teams"][index % 2]


def _init_innings_state(
    batting_team: Dict[str, Any],
    bowling_team: Dict[str, Any],
    innings_number: int,
    target: Optional[int] = None,
) -> Dict[str, Any]:
    batters = {}
    for p in batting_team["players"]:
        batters[p] = {
            "name": p,
            "runs": 0,
            "balls": 0,
            "fours": 0,
            "sixes": 0,
            "out": False,
            "dismissal": None,
            "strike_rate": 0.0,
        }
    bowlers = {}
    for b in bowling_team["bowlers"]:
        bowlers[b] = {
            "name": b,
            "legal_balls": 0,
            "overs": "0.0",
            "runs": 0,
            "wickets": 0,
            "wides": 0,
            "no_balls": 0,
            "dots": 0,
            "economy": 0.0,
        }
    return {
        "innings": innings_number,
        "batting_team": batting_team["name"],
        "batting_short": batting_team["short_name"],
        "bowling_team": bowling_team["name"],
        "bowling_short": bowling_team["short_name"],
        "target": target,
        "runs": 0,
        "wickets": 0,
        "legal_balls": 0,
        "overs": "0.0",
        "run_rate": 0.0,
        "required_run_rate": None,
        "extras": {"total": 0, "wides": 0, "no_balls": 0, "byes": 0, "leg_byes": 0},
        "fours": 0,
        "sixes": 0,
        "dots": 0,
        "completed": False,
        "striker": batting_team["players"][0],
        "non_striker": batting_team["players"][1],
        "next_batter_idx": 2,
        "current_bowler": bowling_team["bowlers"][0],
        "last_bowler": None,
        "batters": batters,
        "bowlers": bowlers,
        "fall_of_wickets": [],
        "current_partnership": {"runs": 0, "balls": 0, "batters": [batting_team["players"][0], batting_team["players"][1]]},
        "partnerships": [],
        "over_runs": {},
        "over_summaries": [],
        "recent_balls": [],
    }


def _apply_delivery_to_innings(
    inn: Dict[str, Any],
    delivery: Dict[str, Any],
    batting_team: Dict[str, Any],
    bowling_team: Dict[str, Any],
    max_overs: int,
) -> Dict[str, Any]:
    """Mutate an innings state object deterministically from a single delivery record."""
    runs_bat = int(delivery.get("runs_bat", 0))
    runs_extras = int(delivery.get("runs_extras", 0))
    total_runs = int(delivery.get("total_runs", runs_bat + runs_extras))
    extra_type = delivery.get("extra_type")
    is_wide = extra_type == "wide"
    is_no_ball = extra_type == "no_ball"
    is_bye = extra_type == "bye"
    is_leg_bye = extra_type == "leg_bye"
    is_legal = bool(delivery.get("is_legal", not is_wide and not is_no_ball))
    is_wicket = bool(delivery.get("is_wicket", False))
    wicket_type = delivery.get("wicket_type")
    dismissed = delivery.get("dismissed_batter")
    batter_name = delivery["batter"]
    bowler_name = delivery["bowler"]
    over_num = int(delivery["over"])

    # Ensure player records exist
    if batter_name not in inn["batters"]:
        inn["batters"][batter_name] = {
            "name": batter_name, "runs": 0, "balls": 0, "fours": 0, "sixes": 0,
            "out": False, "dismissal": None, "strike_rate": 0.0,
        }
    if bowler_name not in inn["bowlers"]:
        inn["bowlers"][bowler_name] = {
            "name": bowler_name, "legal_balls": 0, "overs": "0.0", "runs": 0,
            "wickets": 0, "wides": 0, "no_balls": 0, "dots": 0, "economy": 0.0,
        }

    b_stat = inn["batters"][batter_name]
    bw_stat = inn["bowlers"][bowler_name]

    # Team runs & extras
    inn["runs"] += total_runs
    if runs_extras > 0:
        inn["extras"]["total"] += runs_extras
        if is_wide:
            inn["extras"]["wides"] += runs_extras
            bw_stat["wides"] += runs_extras
        elif is_no_ball:
            inn["extras"]["no_balls"] += runs_extras
            bw_stat["no_balls"] += runs_extras
        elif is_bye:
            inn["extras"]["byes"] += runs_extras
        elif is_leg_bye:
            inn["extras"]["leg_byes"] += runs_extras

    # Batter stats (wides do not count as a ball faced)
    if not is_wide:
        b_stat["balls"] += 1
    b_stat["runs"] += runs_bat
    if runs_bat == 4:
        b_stat["fours"] += 1
        inn["fours"] += 1
    elif runs_bat == 6:
        b_stat["sixes"] += 1
        inn["sixes"] += 1
    b_stat["strike_rate"] = round((b_stat["runs"] / b_stat["balls"]) * 100.0, 1) if b_stat["balls"] > 0 else 0.0

    # Bowler stats (byes & leg-byes are NOT charged to bowler)
    bowler_runs = 0 if (is_bye or is_leg_bye) else total_runs
    bw_stat["runs"] += bowler_runs
    if is_legal:
        bw_stat["legal_balls"] += 1
        inn["legal_balls"] += 1
    if is_legal and total_runs == 0:
        bw_stat["dots"] += 1
        inn["dots"] += 1
    bw_stat["overs"] = format_overs(bw_stat["legal_balls"])
    bw_stat["economy"] = calculate_run_rate(bw_stat["runs"], bw_stat["legal_balls"])

    # Over runs accumulation
    over_key = str(over_num)
    inn["over_runs"][over_key] = inn["over_runs"].get(over_key, 0) + total_runs

    # Partnership
    inn["current_partnership"]["runs"] += total_runs
    if is_legal:
        inn["current_partnership"]["balls"] += 1

    # Wicket handling
    if is_wicket:
        inn["wickets"] += 1
        target_batter = dismissed or batter_name
        if target_batter in inn["batters"]:
            inn["batters"][target_batter]["out"] = True
            inn["batters"][target_batter]["dismissal"] = wicket_type or "out"
        if wicket_type != "run out":
            bw_stat["wickets"] += 1
        inn["fall_of_wickets"].append({
            "wicket": inn["wickets"],
            "score": inn["runs"],
            "overs": format_overs(inn["legal_balls"]),
            "batter": target_batter,
            "bowler": bowler_name,
            "type": wicket_type or "out",
            "seq": delivery["seq"],
            "over": over_num,
        })
        inn["partnerships"].append(dict(inn["current_partnership"]))
        # Bring in new batter if available
        if inn["wickets"] < MAX_WICKETS and inn["next_batter_idx"] < len(batting_team["players"]):
            new_batter = batting_team["players"][inn["next_batter_idx"]]
            inn["next_batter_idx"] += 1
            if target_batter == inn["striker"]:
                inn["striker"] = new_batter
            else:
                inn["non_striker"] = new_batter
            inn["current_partnership"] = {
                "runs": 0,
                "balls": 0,
                "batters": [inn["striker"], inn["non_striker"]],
            }

    # Strike rotation on odd runs (runs scored off bat, or bye/leg-bye)
    crossing_runs = runs_bat if not (is_bye or is_leg_bye) else runs_extras
    if crossing_runs % 2 == 1 and not is_wide:
        inn["striker"], inn["non_striker"] = inn["non_striker"], inn["striker"]

    # Over completion
    over_completed = is_legal and inn["legal_balls"] > 0 and inn["legal_balls"] % 6 == 0
    if over_completed:
        inn["over_summaries"].append({
            "over": over_num,
            "runs": inn["over_runs"][over_key],
            "bowler": bowler_name,
            "score_after": f"{inn['runs']}/{inn['wickets']}",
        })
        inn["striker"], inn["non_striker"] = inn["non_striker"], inn["striker"]
        inn["last_bowler"] = bowler_name
        # Rotate bowler cleanly (avoid same bowler bowling consecutive overs)
        bowler_list = bowling_team["bowlers"]
        next_idx = (over_num) % len(bowler_list)
        if bowler_list[next_idx] == bowler_name and len(bowler_list) > 1:
            next_idx = (next_idx + 1) % len(bowler_list)
        inn["current_bowler"] = bowler_list[next_idx]
    else:
        inn["current_bowler"] = bowler_name

    # Overs and rates
    inn["overs"] = format_overs(inn["legal_balls"])
    inn["run_rate"] = calculate_run_rate(inn["runs"], inn["legal_balls"])
    if inn["target"] is not None:
        runs_needed = max(0, inn["target"] - inn["runs"])
        balls_left = max(0, max_overs * 6 - inn["legal_balls"])
        if runs_needed == 0:
            inn["required_run_rate"] = 0.0
        elif balls_left > 0:
            inn["required_run_rate"] = round(runs_needed / (balls_left / 6.0), 2)
        else:
            inn["required_run_rate"] = None

    # Recent balls window (last 18)
    inn["recent_balls"].append({
        "seq": delivery["seq"],
        "over": over_num,
        "ball_in_over": delivery.get("ball_in_over", 0),
        "label": delivery.get("label", str(total_runs)),
        "total_runs": total_runs,
        "is_wicket": is_wicket,
        "is_legal": is_legal,
        "is_boundary": runs_bat in (4, 6),
        "runs_bat": runs_bat,
    })
    if len(inn["recent_balls"]) > 18:
        inn["recent_balls"] = inn["recent_balls"][-18:]

    # Innings completion check
    if inn["wickets"] >= MAX_WICKETS or inn["legal_balls"] >= max_overs * 6:
        inn["completed"] = True
    if inn["target"] is not None and inn["runs"] >= inn["target"]:
        inn["completed"] = True

    return {
        "over_completed": over_completed,
        "completed_over": over_num if over_completed else None,
        "completed_over_runs": inn["over_runs"][over_key] if over_completed else None,
    }


def _summarize_innings(inn: Dict[str, Any]) -> Dict[str, Any]:
    active_batters = [
        inn["batters"][inn["striker"]],
        inn["batters"][inn["non_striker"]],
    ] if inn["striker"] in inn["batters"] and inn["non_striker"] in inn["batters"] else []

    all_batters = [
        b for b in inn["batters"].values()
        if b["balls"] > 0 or b["runs"] > 0 or b["out"] or b["name"] in (inn["striker"], inn["non_striker"])
    ]
    all_batters.sort(key=lambda b: (-b["runs"], b["balls"]))

    all_bowlers = [
        bw for bw in inn["bowlers"].values()
        if bw["legal_balls"] > 0 or bw["wides"] > 0 or bw["no_balls"] > 0 or bw["name"] == inn["current_bowler"]
    ]
    all_bowlers.sort(key=lambda bw: (-bw["wickets"], bw["economy"]))

    current_bowler_stat = inn["bowlers"].get(inn["current_bowler"], {})
    return {
        "innings": inn["innings"],
        "batting_team": inn["batting_team"],
        "batting_short": inn["batting_short"],
        "bowling_team": inn["bowling_team"],
        "bowling_short": inn["bowling_short"],
        "target": inn["target"],
        "runs": inn["runs"],
        "wickets": inn["wickets"],
        "legal_balls": inn["legal_balls"],
        "overs": inn["overs"],
        "run_rate": inn["run_rate"],
        "required_run_rate": inn["required_run_rate"],
        "extras": inn["extras"],
        "fours": inn["fours"],
        "sixes": inn["sixes"],
        "dots": inn["dots"],
        "completed": inn["completed"],
        "striker": inn["striker"],
        "non_striker": inn["non_striker"],
        "current_bowler": inn["current_bowler"],
        "current_bowler_stats": current_bowler_stat,
        "active_batters": active_batters,
        "batters": all_batters,
        "bowlers": all_bowlers,
        "fall_of_wickets": inn["fall_of_wickets"],
        "current_partnership": inn["current_partnership"],
        "partnerships": inn["partnerships"],
        "over_runs": inn["over_runs"],
        "over_summaries": inn["over_summaries"],
        "recent_balls": inn["recent_balls"],
    }


def reconstruct_scoreboard(
    match: Dict[str, Any], deliveries: List[Dict[str, Any]], cycle: Optional[int] = None
) -> Dict[str, Any]:
    """
    Rebuild the entire match scoreboard purely from persisted delivery records.
    Guarantees scoreboard determinism across restarts and replays.
    """
    max_overs = int(match.get("max_overs", MAX_OVERS))
    target_cycle = cycle if cycle is not None else int(match.get("cycle", 1))
    cycle_deliveries = [d for d in deliveries if int(d.get("cycle", 1)) == target_cycle]
    cycle_deliveries.sort(key=lambda d: int(d["seq"]))

    team0 = get_team(match, 0)
    team1 = get_team(match, 1)

    inn1 = _init_innings_state(team0, team1, innings_number=1, target=None)
    inn2: Optional[Dict[str, Any]] = None
    last_seq = max((int(d["seq"]) for d in deliveries), default=0)

    for d in cycle_deliveries:
        inn_num = int(d.get("innings", 1))
        if inn_num == 1:
            _apply_delivery_to_innings(inn1, d, team0, team1, max_overs)
        else:
            if inn2 is None:
                inn2 = _init_innings_state(team1, team0, innings_number=2, target=inn1["runs"] + 1)
            _apply_delivery_to_innings(inn2, d, team1, team0, max_overs)

    active = inn2 if inn2 is not None else (
        inn1 if not inn1["completed"] else _init_innings_state(team1, team0, innings_number=2, target=inn1["runs"] + 1)
    )
    current_innings = active["innings"]
    completed_overs = active["legal_balls"] // 6
    balls_in_current_over = active["legal_balls"] % 6
    # 1-indexed over currently being bowled (locked for predictions!)
    current_over = min(max_overs, completed_overs + 1)
    # Next upcoming over open for predictions
    next_over = current_over + 1 if (not active["completed"] and current_over < max_overs) else None

    result_text = None
    match_completed = False
    if inn2 is not None and inn2["completed"]:
        match_completed = True
        if inn2["runs"] >= inn2["target"]:
            wkts_left = MAX_WICKETS - inn2["wickets"]
            result_text = f"{team1['short_name']} won by {wkts_left} wickets"
        elif inn2["runs"] == inn1["runs"]:
            result_text = "Match tied"
        else:
            margin = inn1["runs"] - inn2["runs"]
            result_text = f"{team0['short_name']} won by {margin} runs"

    innings_list = [_summarize_innings(inn1)]
    if inn2 is not None:
        innings_list.append(_summarize_innings(inn2))

    active_summary = _summarize_innings(active)
    runs_needed = None
    balls_remaining = None
    if active["target"] is not None:
        runs_needed = max(0, active["target"] - active["runs"])
        balls_remaining = max(0, max_overs * 6 - active["legal_balls"])

    return {
        "match_id": match["match_id"],
        "title": match["title"],
        "short_title": match["short_title"],
        "venue": match["venue"],
        "status": "completed" if match_completed else "live",
        "cycle": target_cycle,
        "seq": last_seq,
        "max_overs": max_overs,
        "current_innings": current_innings,
        "current_over": current_over,
        "next_over": next_over,
        "completed_overs": completed_overs,
        "balls_in_current_over": balls_in_current_over,
        "balls_until_lock": max(0, 6 - balls_in_current_over),
        "batting_team": active_summary["batting_team"],
        "batting_short": active_summary["batting_short"],
        "bowling_team": active_summary["bowling_team"],
        "bowling_short": active_summary["bowling_short"],
        "runs": active_summary["runs"],
        "wickets": active_summary["wickets"],
        "overs": active_summary["overs"],
        "legal_balls": active_summary["legal_balls"],
        "run_rate": active_summary["run_rate"],
        "target": active_summary["target"],
        "required_run_rate": active_summary["required_run_rate"],
        "runs_needed": runs_needed,
        "balls_remaining": balls_remaining,
        "extras": active_summary["extras"],
        "fours": active_summary["fours"],
        "sixes": active_summary["sixes"],
        "dots": active_summary["dots"],
        "striker": active_summary["striker"],
        "non_striker": active_summary["non_striker"],
        "current_bowler": active_summary["current_bowler"],
        "current_bowler_stats": active_summary["current_bowler_stats"],
        "active_batters": active_summary["active_batters"],
        "current_partnership": active_summary["current_partnership"],
        "recent_balls": active_summary["recent_balls"],
        "over_summaries": active_summary["over_summaries"],
        "result_text": result_text,
        "innings": innings_list,
        "prediction_target": (
            {"cycle": target_cycle, "innings": current_innings, "over": next_over}
            if next_over is not None
            else None
        ),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def _choose_outcome(over_num: int, wickets: int, is_chase: bool, rrr: Optional[float]) -> Dict[str, Any]:
    """Generate a realistic T20 ball outcome based on match phase and pressure."""
    # Phase weights: (label, runs_bat, runs_extras, extra_type, is_wicket, wicket_type, weight)
    if over_num <= 6:  # Powerplay
        outcomes = [
            ("0", 0, 0, None, False, None, 28),
            ("1", 1, 0, None, False, None, 31),
            ("2", 2, 0, None, False, None, 8),
            ("3", 3, 0, None, False, None, 1),
            ("4", 4, 0, None, False, None, 15),
            ("6", 6, 0, None, False, None, 6),
            ("W", 0, 0, None, True, random.choice(["caught", "bowled", "lbw"]), 4.5),
            ("Wd", 0, 1, "wide", False, None, 3.5),
            ("Nb", 1, 1, "no_ball", False, None, 1.5),
            ("Lb", 0, 1, "leg_bye", False, None, 1.5),
        ]
    elif over_num >= 16:  # Death overs
        outcomes = [
            ("0", 0, 0, None, False, None, 20),
            ("1", 1, 0, None, False, None, 29),
            ("2", 2, 0, None, False, None, 11),
            ("3", 3, 0, None, False, None, 2),
            ("4", 4, 0, None, False, None, 15),
            ("6", 6, 0, None, False, None, 10),
            ("W", 0, 0, None, True, random.choice(["caught", "bowled", "run out"]), 6.5),
            ("Wd", 0, 1, "wide", False, None, 4),
            ("Nb", 0, 1, "no_ball", False, None, 1.5),
            ("B", 0, 1, "bye", False, None, 1),
        ]
    else:  # Middle overs
        outcomes = [
            ("0", 0, 0, None, False, None, 30),
            ("1", 1, 0, None, False, None, 36),
            ("2", 2, 0, None, False, None, 9),
            ("3", 3, 0, None, False, None, 1.5),
            ("4", 4, 0, None, False, None, 9.5),
            ("6", 6, 0, None, False, None, 4),
            ("W", 0, 0, None, True, random.choice(["caught", "bowled", "lbw", "stumped"]), 4.5),
            ("Wd", 0, 1, "wide", False, None, 2.5),
            ("Nb", 0, 1, "no_ball", False, None, 1),
            ("Lb", 0, 1, "leg_bye", False, None, 2),
        ]

    # Slightly increase aggression if chasing a steep RRR
    if is_chase and rrr and rrr > 10.5 and wickets < 8:
        outcomes = [
            (lbl, rb, re, et, iw, wt, w * (1.25 if rb in (4, 6) or iw else 1.0))
            for lbl, rb, re, et, iw, wt, w in outcomes
        ]

    weights = [o[6] for o in outcomes]
    lbl, rb, re, et, iw, wt, _ = random.choices(outcomes, weights=weights, k=1)[0]
    if et == "no_ball" and rb > 0:
        lbl = f"Nb+{rb}"
    return {
        "label": lbl,
        "runs_bat": rb,
        "runs_extras": re,
        "extra_type": et,
        "is_legal": et not in ("wide", "no_ball"),
        "is_wicket": iw,
        "wicket_type": wt,
    }


def generate_next_delivery(
    match: Dict[str, Any],
    cycle_deliveries: List[Dict[str, Any]],
    next_seq: int,
    current_cycle: int,
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """
    Generate the next realistic delivery for a match.
    Returns (delivery_doc, new_scoreboard, meta_events).
    Automatically transitions from innings 1 -> innings 2 and restarts a fresh
    match cycle after innings 2 completes so `demo` runs forever.
    """
    max_overs = int(match.get("max_overs", MAX_OVERS))
    sb = reconstruct_scoreboard(match, cycle_deliveries, cycle=current_cycle)
    new_cycle_started = False
    innings_transition = False
    completed_innings_num: Optional[int] = None

    if sb["status"] == "completed":
        current_cycle += 1
        cycle_deliveries = []
        new_cycle_started = True
        sb = reconstruct_scoreboard(match, [], cycle=current_cycle)

    team0 = get_team(match, 0)
    team1 = get_team(match, 1)

    inn_num = sb["current_innings"]
    inn_state_list = sb["innings"]
    active_inn = inn_state_list[-1]
    batting_team = team0 if inn_num == 1 else team1
    bowling_team = team1 if inn_num == 1 else team0

    legal_balls_before = active_inn["legal_balls"]
    over_num = (legal_balls_before // 6) + 1
    ball_in_over = (legal_balls_before % 6) + 1

    outcome = _choose_outcome(
        over_num=over_num,
        wickets=active_inn["wickets"],
        is_chase=(inn_num == 2),
        rrr=active_inn.get("required_run_rate"),
    )

    batter = active_inn["striker"]
    bowler = active_inn["current_bowler"]
    is_legal = outcome["is_legal"]
    total_runs = outcome["runs_bat"] + outcome["runs_extras"]
    display_over = f"{over_num - 1}.{ball_in_over}" if is_legal else f"{over_num - 1}.{legal_balls_before % 6}"

    delivery: Dict[str, Any] = {
        "match_id": match["match_id"],
        "cycle": current_cycle,
        "seq": next_seq,
        "innings": inn_num,
        "over": over_num,
        "ball_in_over": ball_in_over if is_legal else (legal_balls_before % 6),
        "display_over": display_over,
        "batting_team": batting_team["short_name"],
        "bowling_team": bowling_team["short_name"],
        "batter": batter,
        "non_striker": active_inn["non_striker"],
        "bowler": bowler,
        "runs_bat": outcome["runs_bat"],
        "runs_extras": outcome["runs_extras"],
        "total_runs": total_runs,
        "extra_type": outcome["extra_type"],
        "is_legal": is_legal,
        "is_wicket": outcome["is_wicket"],
        "wicket_type": outcome["wicket_type"],
        "dismissed_batter": batter if outcome["is_wicket"] else None,
        "label": outcome["label"],
        "commentary": None,
        "commentary_source": None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    updated_deliveries = cycle_deliveries + [delivery]
    new_sb = reconstruct_scoreboard(match, updated_deliveries, cycle=current_cycle)

    # Check transitions
    new_active = new_sb["innings"][inn_num - 1]
    over_completed = (
        is_legal
        and new_active["legal_balls"] > legal_balls_before
        and new_active["legal_balls"] % 6 == 0
    )
    completed_over_runs = None
    if over_completed:
        over_summary = next(
            (o for o in new_active["over_summaries"] if o["over"] == over_num),
            None,
        )
        completed_over_runs = over_summary["runs"] if over_summary else sum(
            d["total_runs"]
            for d in updated_deliveries
            if d["innings"] == inn_num and d["over"] == over_num
        )

    if new_active["completed"]:
        completed_innings_num = inn_num
        if inn_num == 1:
            innings_transition = True

    meta = {
        "cycle": current_cycle,
        "new_cycle_started": new_cycle_started,
        "innings_transition": innings_transition,
        "completed_innings": completed_innings_num,
        "over_completed": over_completed,
        "completed_over": over_num if over_completed else None,
        "completed_over_innings": inn_num if over_completed else None,
        "completed_over_runs": completed_over_runs,
        "match_completed": new_sb["status"] == "completed",
    }
    delivery["score_after"] = f"{new_active['runs']}/{new_active['wickets']}"
    delivery["overs_after"] = new_active["overs"]
    return delivery, new_sb, meta
