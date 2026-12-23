from __future__ import annotations

import json
import os

import pytest

from stand.data import COMPLEXITY
from stand.defects import PAGE_TECH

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
