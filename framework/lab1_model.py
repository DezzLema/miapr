from __future__ import annotations

import heapq
from collections import Counter, deque

from framework.scoring import lab1_outcome

SPEEDS = (1.0, 0.9, 1.1, 0.95, 1.05, 1.15)

def simulate(records: list[dict], workers: int = 3, rate: float = 6.0) -> dict:
    free = list(SPEEDS[:workers])
    queue: deque[dict] = deque()
    events: list[tuple] = []
    arrivals: dict[int, float] = {}
    queue_time: list[float] = []
    queue_value: list[int] = []
    waits: list[float] = []
    outcomes: Counter = Counter()
    seq = 0

    def push(time: float, kind: str, payload) -> None:
        nonlocal seq
        seq += 1
        heapq.heappush(events, (time, seq, kind, payload))

    def assign(time: float, record: dict) -> None:
        speed = free.pop()
        service = max(0.05, record.get("service", record["duration"]))
        push(time + service / speed, "done", (record, speed, time))

    for index, record in enumerate(records):
        push(index / rate, "arrive", record)

    while events:
        time, _, kind, payload = heapq.heappop(events)
        if kind == "arrive":
            record = payload
            arrivals[id(record)] = time
            if free:
                assign(time, record)
            else:
                queue.append(record)
            continue

        record, speed, started = payload
        free.append(speed)
        waits.append(round(started - arrivals[id(record)], 3))
        outcomes[lab1_outcome(record)] += 1
        queue_time.append(round(time, 3))
        queue_value.append(len(queue))
        if queue:
            assign(time, queue.popleft())

    return {
        "workers": workers,
        "rate": rate,
        "served": sum(outcomes.values()),
        "outcomes": dict(outcomes),
        "queue_time": queue_time,
        "queue_value": queue_value,
        "max_queue": max(queue_value) if queue_value else 0,
        "avg_queue": round(sum(queue_value) / len(queue_value), 2) if queue_value else 0.0,
        "avg_wait": round(sum(waits) / len(waits), 3) if waits else 0.0,
    }

def load_curve(records: list[dict], rates=(2, 6, 12, 20, 30, 45)) -> list[dict]:
    curve = []
    for rate in rates:
        result = simulate(records, workers=3, rate=float(rate))
        curve.append({"rate": rate,
                      "max_queue": result["max_queue"],
                      "avg_queue": result["avg_queue"]})
    return curve
