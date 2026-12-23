from __future__ import annotations

import json

from playwright.sync_api import Page

class PageObject:
    path = "/"

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url

    def open(self, path: str | None = None) -> "PageObject":
        self.page.goto(self.base_url + (path or self.path), wait_until="load")
        return self

    def text(self, selector: str) -> str:
        return self.page.locator(selector).inner_text().strip()

    def api_json(self, path: str) -> tuple[int, dict, dict]:
        response = self.page.request.get(self.base_url + path)
        try:
            return response.status, dict(response.headers), response.json()
        except Exception:
            return response.status, dict(response.headers), {}

class ShopPage(PageObject):
    path = "/pages/html"

    def catalog(self) -> "ShopPage":
        return self.open("/pages/html/catalog")

    def products(self):
        return self.page.locator(".product")

class ReceiptPage(PageObject):
    path = "/pages/ssr"

    def total(self) -> int:
        raw = self.text("#total").replace("₽", "").replace(" ", "").replace("\u00a0", "")
        return int(raw)

    def row_sum(self) -> int:
        values = self.page.locator("#items tbody td.price").all_inner_texts()
        return sum(int(v.replace("₽", "").replace(" ", "").replace("\u00a0", ""))
                   for v in values)

    def ttfb_ms(self) -> int:
        return int(self.page.evaluate(
            "() => { const n = performance.getEntriesByType('navigation')[0];"
            " return Math.round(n.responseStart - n.requestStart); }"))

class CanvasPage(PageObject):
    path = "/pages/canvas"

    def counters(self) -> dict:
        return self.page.evaluate(
            "() => ({hits: window.__hits || 0, misses: window.__misses || 0})")

    def click_center(self) -> None:
        self.page.locator("#target").click()

    def chart_pixel(self, x: int, y: int) -> list[int]:
        return self.page.evaluate(
            "([x, y]) => {"
            "  const c = document.getElementById('chart');"
            "  const d = c.getContext('2d').getImageData(x, y, 1, 1).data;"
            "  return Array.from(d);"
            "}", [x, y])

class DashboardPage(PageObject):
    path = "/pages/spa"

    def orders(self):
        return self.page.locator("[data-testid='order-card']")

    def recommendations(self):
        return self.page.locator("[data-testid='reco-card']")

    def wait_orders(self) -> None:
        self.page.locator("[data-testid='order-card']").first.wait_for(timeout=6000)

class ApiPage(PageObject):
    path = "/pages/api"

    def get(self, path: str):
        return self.page.request.get(self.base_url + path)

    def json(self, path: str) -> tuple[int, dict, dict]:
        response = self.get(path)
        try:
            return response.status, dict(response.headers), response.json()
        except Exception:
            return response.status, dict(response.headers), {}
