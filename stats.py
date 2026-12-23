from __future__ import annotations

import heapq
import json
import os
from collections import Counter, deque
from pathlib import Path

import pytest

from stand.data import COMPLEXITY
from stand.defects import DEFECTS, PAGES, TECHS, PAGE_TECH

SLA_SECONDS = 3.0


def complexity_score(record: dict) -> float:

    info = COMPLEXITY.get(record["page"], COMPLEXITY["html"])
    points = info["dom"] + info["scripts"] + info["api"] + info["module"] * 0.2
    return round(min(2.0, max(0.8, points / 9.0)), 2)

class MetricsPlugin:
    def __init__(self) -> None:
        self.records: list[dict] = []

    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_makereport(self, item, call):
        report = yield
        if report.when != "call":
            return report
        marker = item.get_closest_marker("case")
        if marker is None:
            return report

        page = marker.kwargs.get("page", "")
        duration = float(report.duration)
        service = complexity_score({"page": page})
        self.records.append({
            "nodeid": item.nodeid,
            "test": item.name,
            "page": page,
            "tech": PAGE_TECH.get(page, page),
            "defect": marker.kwargs.get("defect") or "",
            "guard": marker.kwargs.get("defect") is None,
            "passed": bool(report.passed),
            "duration": round(duration, 3),
            "service": round(duration * service, 3),
            "sla_exceeded": duration > SLA_SECONDS,
            "engine": os.environ.get("ENGINE", "unknown"),
        })
        return report

    def pytest_sessionfinish(self, session, exitstatus) -> None:
        out = os.environ.get("METRICS_OUT")
        if not out:
            return
        with open(out, "w", encoding="utf-8") as file:
            for record in self.records:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")

def pytest_configure(config) -> None:
    config.pluginmanager.register(MetricsPlugin(), "lab2-metrics")


LAB1_OUTCOMES = ("passed", "failedCanvas", "failedJs", "failedApi",
                 "failedTimeout")

def prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3)}

def lab1_outcome(record: dict) -> str:
    if record["passed"]:
        return "passed"
    if record["sla_exceeded"]:
        return "failedTimeout"
    tech = record["tech"]
    if tech == "Canvas":
        return "failedCanvas"
    if tech == "SPA":
        return "failedJs"
    if tech == "API":
        return "failedApi"
    return "failedTimeout"

def evaluate(records: list[dict]) -> dict:
    detected = {defect.code: False for defect in DEFECTS}
    guard_pass = guard_fail = 0
    tests_pass = tests_fail = 0

    for record in records:
        tests_pass += int(record["passed"])
        tests_fail += int(not record["passed"])
        if record["defect"]:
            if not record["passed"]:
                detected[record["defect"]] = True
        elif record["passed"]:
            guard_pass += 1
        else:
            guard_fail += 1

    tp = sum(1 for value in detected.values() if value)
    fn = len(detected) - tp
    fp = guard_fail
    tn = guard_pass

    by_tech = {}
    for tech in TECHS:
        subset = [r for r in records if r["tech"] == tech]
        page = next((p for p in PAGES if PAGE_TECH[p] == tech), None)
        page_defects = [d for d in DEFECTS if d.page == page]
        page_detected = [d for d in page_defects if detected.get(d.code)]
        durations = [r["duration"] for r in subset]
        by_tech[tech] = {
            "tests": len(subset),
            "passed": sum(1 for r in subset if r["passed"]),
            "pass_rate": round(sum(1 for r in subset if r["passed"]) / len(subset), 3)
            if subset else 0.0,
            "avg_duration": round(sum(durations) / len(durations), 3) if durations else 0.0,
            "max_duration": round(max(durations), 3) if durations else 0.0,
            "defects": len(page_defects),
            "detected": len(page_detected),
            "sla_breaches": sum(1 for r in subset if r["sla_exceeded"]),
            "outcomes": _outcomes(subset),
        }

    return {
        "tests": len(records),
        "passed": tests_pass,
        "failed": tests_fail,
        "pass_rate": round(tests_pass / len(records), 3) if records else 0.0,
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        **prf(tp, fp, fn),
        "defects": [
            {"code": d.code, "page": d.page, "tech": PAGE_TECH[d.page],
             "title": d.title, "weight": d.weight,
             "detected": detected[d.code], "detected_by": d.detected_by}
            for d in DEFECTS
        ],
        "by_tech": by_tech,
        "by_page": _by_page(records, detected),
        "outcomes": _outcomes(records),
        "avg_duration": round(sum(r["duration"] for r in records) / len(records), 3)
        if records else 0.0,
    }

def _outcomes(records: list[dict]) -> dict:
    counts = {name: 0 for name in LAB1_OUTCOMES}
    for record in records:
        counts[lab1_outcome(record)] += 1
    return counts

def _by_page(records: list[dict], detected: dict) -> dict:
    result = {}
    for page in PAGES:
        subset = [r for r in records if r["page"] == page]
        if not subset:
            continue
        defects = [d for d in DEFECTS if d.page == page]
        result[page] = {
            "tech": PAGE_TECH[page],
            "tests": len(subset),
            "passed": sum(1 for r in subset if r["passed"]),
            "defects": len(defects),
            "detected": sum(1 for d in defects if detected.get(d.code)),
            "duration": round(sum(r["duration"] for r in subset) / len(subset), 3),
        }
    return result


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


def main() -> None:
    for engine in ("selenium", "playwright"):
        path = Path("results") / f"{engine}.jsonl"
        if not path.exists():
            continue
        rows = [json.loads(line) for line in
                path.read_text(encoding="utf-8").splitlines() if line.strip()]
        data = evaluate(rows)
        model_data = simulate(rows)
        print(f"{engine}: тестов {data['tests']}, прошло {data['passed']}, "
              f"TP {data['tp']}, FP {data['fp']}, TN {data['tn']}, FN {data['fn']}, "
              f"P {data['precision']:.2f}, R {data['recall']:.2f}, F1 {data['f1']:.2f}")
        for tech in TECHS:
            info = data["by_tech"][tech]
            print(f"  {tech}: тестов {info['tests']}, pass rate {info['pass_rate']:.2f}, "
                  f"среднее время {info['avg_duration']:.2f}, "
                  f"дефектов {info['defects']}, найдено {info['detected']}")
        print(f"  очередь: максимум {model_data['max_queue']}, "
              f"среднее ожидание {model_data['avg_wait']:.3f}")


if __name__ == "__main__":
    main()
