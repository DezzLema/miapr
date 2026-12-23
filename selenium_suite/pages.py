from __future__ import annotations

import json

from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from framework.http import get

def http_json(url: str) -> tuple[int, dict, dict]:
    status, headers, body = get(url)
    try:
        return status, headers, json.loads(body)
    except json.JSONDecodeError:
        return status, headers, {}

class Page:
    path = "/"

    def __init__(self, driver, base_url: str) -> None:
        self.driver = driver
        self.base_url = base_url

    def open(self, path: str | None = None) -> "Page":
        self.driver.get(self.base_url + (path or self.path))
        return self

    def wait(self, timeout: float = 6) -> WebDriverWait:
        return WebDriverWait(self.driver, timeout)

    def js(self, script: str, *args):
        return self.driver.execute_script(script, *args)

    def console_errors(self) -> list[dict]:
        return [m for m in self.driver.get_log("browser") if m["level"] == "SEVERE"]

class ShopPage(Page):
    path = "/pages/html"

    def catalog(self) -> "ShopPage":
        return self.open("/pages/html/catalog")

    def products(self):
        return self.driver.find_elements(By.CSS_SELECTOR, ".product")

    def cart_total(self) -> str:
        return self.driver.find_element(By.CSS_SELECTOR, "#cart + .totals #total").text

class ReceiptPage(Page):
    path = "/pages/ssr"

    def rows(self):
        return self.driver.find_elements(By.CSS_SELECTOR, "#items tbody tr")

    def total(self) -> int:
        return int(self.driver.find_element(By.ID, "total").text
                   .replace("₽", "").replace(" ", "").replace("\u00a0", ""))

    def row_sum(self) -> int:
        values = self.driver.find_elements(By.CSS_SELECTOR, "#items tbody td.price")
        return sum(int(v.text.replace("₽", "").replace(" ", "")
                       .replace("\u00a0", "")) for v in values)

    def ttfb_ms(self) -> int:
        return int(self.js(
            "const n = performance.getEntriesByType('navigation')[0];"
            "return Math.round(n.responseStart - n.requestStart);"))

class CanvasPage(Page):
    path = "/pages/canvas"

    def counters(self) -> dict:
        return self.js("return {hits: window.__hits || 0,"
                       " misses: window.__misses || 0};")

    def click_target_center(self) -> None:
        target = self.driver.find_element(By.ID, "target")
        ActionChains(self.driver).move_to_element(target).click().perform()

    def chart_pixel(self, x: int, y: int) -> list[int]:
        return self.js(
            "const c = document.getElementById('chart');"
            "return Array.from(c.getContext('2d').getImageData(arguments[0],"
            " arguments[1], 1, 1).data);", x, y)

class DashboardPage(Page):
    path = "/pages/spa"

    def order_cards(self):
        return self.driver.find_elements(By.CSS_SELECTOR, "[data-testid='order-card']")

    def recommendations(self):
        return self.driver.find_elements(By.CSS_SELECTOR, "[data-testid='reco-card']")

    def wait_orders(self, count: int) -> None:
        self.wait(6).until(lambda d: len(self.order_cards()) == count)

def http_get(url: str) -> tuple[int, dict, str]:
    return get(url)
