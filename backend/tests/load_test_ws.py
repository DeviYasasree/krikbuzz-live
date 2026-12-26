"""
WebSocket Load Test Script for Krikbuzz Live
Simulates 50+ concurrent WebSocket clients, verifies strict sequence ordering,
zero missed events, reconnection replay, and measures actual delivery latency.

Usage:
  1. Start backend: uvicorn app.main:app --host 127.0.0.1 --port 8000
  2. Run: python tests/load_test_ws.py --clients 50 --duration 12
"""

import argparse
import asyncio
import json
import statistics
import time
from typing import Dict, List

import websockets


async def client_worker(
    client_id: int,
    base_ws_url: str,
    match_id: str,
    since_seq: int,
    duration_sec: float,
    reconnect_midway: bool,
    results: Dict[int, Dict],
) -> None:
    url = f"{base_ws_url}/ws?matchId={match_id}&since={since_seq}"
    received_seqs: List[int] = []
    latencies_ms: List[float] = []
    duplicates = 0
    out_of_order = 0
    last_seq = since_seq
    errors: List[str] = []
    reconnected = False

    start = time.monotonic()
    deadline = start + duration_sec

    try:
        while time.monotonic() < deadline:
            cur_url = f"{base_ws_url}/ws?matchId={match_id}&since={last_seq}"
            async with websockets.connect(cur_url, proxy=None) as ws:
                while time.monotonic() < deadline:
                    remaining = max(0.2, deadline - time.monotonic())
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=remaining)
                    except asyncio.TimeoutError:
                        break
                    msg = json.loads(raw)
                    if msg.get("type") == "ball":
                        seq = int(msg["seq"])
                        if seq in received_seqs:
                            duplicates += 1
                        if seq <= last_seq:
                            out_of_order += 1
                        else:
                            last_seq = seq
                        received_seqs.append(seq)
                        if not msg.get("replay"):
                            delivery_ts = msg.get("delivery", {}).get("timestamp")
                            if delivery_ts:
                                from datetime import datetime, timezone

                                try:
                                    dt = datetime.fromisoformat(delivery_ts)
                                    lat = (datetime.now(timezone.utc) - dt).total_seconds() * 1000.0
                                    if 0 <= lat < 10000:
                                        latencies_ms.append(lat)
                                except Exception:
                                    pass
                    # Simulate a mid-stream disconnect & replay for selected clients
                    if reconnect_midway and not reconnected and (time.monotonic() - start) > (duration_sec / 2):
                        reconnected = True
                        break
                if reconnected and time.monotonic() < deadline:
                    await asyncio.sleep(1.5)  # Deliberately miss ~1 delivery while offline
                    continue
                break
    except Exception as exc:
        errors.append(str(exc))

    results[client_id] = {
        "received_count": len(received_seqs),
        "first_seq": received_seqs[0] if received_seqs else None,
        "last_seq": received_seqs[-1] if received_seqs else None,
        "gaps": sum(
            1 for i in range(1, len(received_seqs)) if received_seqs[i] != received_seqs[i - 1] + 1
        ),
        "duplicates": duplicates,
        "out_of_order": out_of_order,
        "latencies_ms": latencies_ms,
        "reconnected": reconnected,
        "errors": errors,
    }


async def run_load_test(host: str, match_id: str, num_clients: int, duration_sec: float) -> Dict:
    results: Dict[int, Dict] = {}
    t0 = time.monotonic()
    tasks = [
        client_worker(
            client_id=i,
            base_ws_url=host,
            match_id=match_id,
            since_seq=0,
            duration_sec=duration_sec,
            reconnect_midway=(i % 5 == 0),  # 20% of clients disconnect & replay mid-stream
            results=results,
        )
        for i in range(num_clients)
    ]
    await asyncio.gather(*tasks)
    elapsed = round(time.monotonic() - t0, 2)

    all_latencies = [l for r in results.values() for l in r["latencies_ms"]]
    total_gaps = sum(r["gaps"] for r in results.values())
    total_dups = sum(r["duplicates"] for r in results.values())
    total_ooo = sum(r["out_of_order"] for r in results.values())
    total_errors = sum(len(r["errors"]) for r in results.values())
    reconnected_clients = sum(1 for r in results.values() if r["reconnected"])
    max_seq = max((r["last_seq"] or 0) for r in results.values())
    min_last_seq = min((r["last_seq"] or 0) for r in results.values())

    report = {
        "clients": num_clients,
        "duration_sec": elapsed,
        "reconnected_clients": reconnected_clients,
        "max_seq_seen": max_seq,
        "min_last_seq_seen": min_last_seq,
        "total_gaps": total_gaps,
        "total_duplicates": total_dups,
        "total_out_of_order": total_ooo,
        "total_errors": total_errors,
        "avg_latency_ms": round(statistics.mean(all_latencies), 2) if all_latencies else None,
        "p95_latency_ms": round(sorted(all_latencies)[int(len(all_latencies) * 0.95)], 2)
        if len(all_latencies) >= 2
        else None,
        "max_latency_ms": round(max(all_latencies), 2) if all_latencies else None,
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Krikbuzz Live WebSocket load test")
    parser.add_argument("--ws-url", default="ws://127.0.0.1:8000")
    parser.add_argument("--match-id", default="demo")
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--duration", type=float, default=12.0)
    args = parser.parse_args()

    report = asyncio.run(run_load_test(args.ws_url, args.match_id, args.clients, args.duration))
    print(json.dumps(report, indent=2))
    with open("loadtest_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
