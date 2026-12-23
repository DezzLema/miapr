from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from framework.metrics import MetricsPlugin
from framework.server import start

RESULTS = Path(__file__).resolve().parent.parent / "results"
SHOTS = RESULTS / "screenshots"
TRACES = RESULTS / "traces"

VIEWPORT = {"width": 1280, "height": 900}

class ConsoleLog:
    def __init__(self) -> None:
        self.errors: list[str] = []

@pytest.fixture(scope="session")
def base_url():
    stand = start()
    yield stand.url
    stand.stop()

@pytest.fixture(scope="session")
def pw():
    with sync_playwright() as playwright:
        yield playwright

@pytest.fixture(scope="session")
def browser(pw):
    try:
        browser = pw.chromium.launch(channel="chrome", headless=True)
    except Exception:
        browser = pw.chromium.launch(headless=True)
    yield browser
    browser.close()

@pytest.fixture
def console():
    return ConsoleLog()

@pytest.fixture
def page(browser, console, request):
    context = browser.new_context(viewport=VIEWPORT)
    context.tracing.start(screenshots=False, snapshots=True)
    tab = context.new_page()

    tab.on("console", lambda message: console.errors.append(message.text)
          if message.type == "error" else None)
    tab.on("pageerror", lambda error: console.errors.append(str(error)))

    yield tab

    failed = bool(getattr(request.node, "rep_call", None)
                  and request.node.rep_call.failed)
    if failed:
        SHOTS.mkdir(parents=True, exist_ok=True)
        TRACES.mkdir(parents=True, exist_ok=True)
        name = request.node.nodeid.replace("::", "__").replace("/", "_")
        name = name.replace("[", "_").replace("]", "")
        try:
            tab.screenshot(path=str(SHOTS / f"pw__{name}.png"))
            context.tracing.stop(path=str(TRACES / f"{name}.zip"))
        except Exception:
            pass
    else:
        try:
            context.tracing.stop()
        except Exception:
            pass
    context.close()

def pytest_configure(config):
    config.pluginmanager.register(MetricsPlugin(), "lab3-metrics")

@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.when == "call":
        item.rep_call = report
    return report
