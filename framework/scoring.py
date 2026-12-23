from __future__ import annotations

from collections import defaultdict

from stand.defects import DEFECTS, PAGES, TECHS, PAGE_TECH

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
