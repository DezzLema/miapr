from __future__ import annotations

from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from framework.metrics import MetricsPlugin
from framework.server import start

SHOTS = Path(__file__).resolve().parent.parent / "results" / "screenshots"

@pytest.fixture(scope="session")
def base_url():
    stand = start()
    yield stand.url
    stand.stop()

@pytest.fixture(scope="session")
def driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1360,1000")
    options.add_argument("--autoplay-policy=no-user-gesture-required")

    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})

    browser = webdriver.Chrome(options=options)
    browser.set_page_load_timeout(20)
    browser.set_window_size(1360, 1000)
    browser.implicitly_wait(0)
    yield browser
    browser.quit()

@pytest.fixture(autouse=True)
def reset_session(request):
    if "driver" not in request.fixturenames:
        yield
        return
    browser = request.getfixturevalue("driver")
    browser.get("about:blank")
    browser.get_log("browser")
    yield

def pytest_configure(config):
    config.pluginmanager.register(MetricsPlugin(), "lab2-metrics")

@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.when == "call" and report.failed:
        driver = item.funcargs.get("driver")
        if driver is not None:
            SHOTS.mkdir(parents=True, exist_ok=True)
            name = item.nodeid.replace("::", "__").replace("/", "_")
            name = name.replace("[", "_").replace("]", "")
            try:
                driver.save_screenshot(str(SHOTS / f"{name}.png"))
            except Exception:
                pass
    return report
