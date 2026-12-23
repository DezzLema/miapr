from __future__ import annotations

import json

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from support import start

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
def page(browser, console):
    context = browser.new_context(viewport=VIEWPORT)
    tab = context.new_page()
    tab.on("console", lambda message: console.errors.append(message.text)
           if message.type == "error" else None)
    tab.on("pageerror", lambda error: console.errors.append(str(error)))
    yield tab
    context.close()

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


@pytest.mark.case(page="html")
def test_page_ready(page, base_url):
    ShopPage(page, base_url).open()
    assert page.title().startswith("Витрина"), page.title()
    assert page.locator(".promo h1").inner_text().strip()

@pytest.mark.case(page="html")
def test_catalog_products(page, base_url):
    shop = ShopPage(page, base_url).catalog()
    expect(shop.products()).to_have_count(6)

@pytest.mark.case(page="html", defect="HTML_IMG_NO_ALT")
def test_image_alt(page, base_url):
    ShopPage(page, base_url).open()
    alts = page.locator("main img").evaluate_all(
        "images => images.map(image => image.getAttribute('alt'))")
    assert alts, "на странице нет изображений"
    missing = [alt for alt in alts if not (alt or "").strip()]
    assert not missing, f"изображения без alt: {missing}"

@pytest.mark.case(page="html", defect="HTML_BROKEN_LINK")
def test_links_alive(page, base_url):
    ShopPage(page, base_url).open()
    hrefs = page.locator("main a[href^='/']").evaluate_all(
        "links => links.map(link => link.href)")
    broken = []
    for href in hrefs:
        status = page.request.get(href).status
        if not 200 <= status < 400:
            broken.append((href, status))
    assert not broken, f"битые ссылки: {broken}"

@pytest.mark.case(page="html", defect="HTML_EMAIL_TYPE")
def test_form_validation(page, base_url):
    ShopPage(page, base_url).open()
    email = page.locator("#email")
    assert email.get_attribute("type") == "email", \
        f"тип поля e-mail: {email.get_attribute('type')}"

    email.fill("not-an-email")
    assert page.evaluate(
        "document.getElementById('email').checkValidity()") is False, \
        "браузер считает «not-an-email» валидным адресом"

@pytest.mark.case(page="html", defect="HTML_DUP_ID")
def test_unique_ids(page, base_url):
    ShopPage(page, base_url).catalog()
    duplicates = page.evaluate(
        """() => {
             const seen = {}, dup = [];
             document.querySelectorAll('[id]').forEach(el => {
               if (seen[el.id]) { dup.push(el.id); } else { seen[el.id] = 1; }
             });
             return dup;
           }""")
    assert not duplicates, f"повторяющиеся id: {duplicates}"

@pytest.mark.case(page="html", defect="HTML_DIALOG_BROKEN")
def test_dialog_opens(page, base_url):
    ShopPage(page, base_url).open()
    page.get_by_role("button", name="Условия доставки и возврата").click()
    try:
        expect(page.locator("#dlg")).to_have_attribute("open", "", timeout=2000)
        opened = True
    except AssertionError:
        opened = False
    assert opened, "модальное окно не открылось"

@pytest.mark.case(page="html", defect="HTML_SLOT_MISSING")
def test_shadow_slot(page, base_url):
    ShopPage(page, base_url).open()

    page.wait_for_function("() => !!customElements.get('shop-review')")
    text = page.locator("#review-1").inner_text()
    assert "Собрали щит" in text, f"текст отзыва не отрисован: {text!r}"

@pytest.mark.case(page="html")
def test_video_and_track(page, base_url):
    ShopPage(page, base_url).open()
    page.wait_for_function(
        """() => { const v = document.getElementById('clip');
                   return v && (v.readyState >= 1 || v.error !== null); }""",
        timeout=8000)
    duration = page.evaluate("document.getElementById('clip').duration")
    assert duration and duration > 1.0, f"длительность видео: {duration}"
    expect(page.locator("#clip track")).to_have_count(1)
    assert page.locator("#clip track").first.get_attribute("kind") == "captions"

@pytest.mark.case(page="html")
def test_warehouse_frame(page, base_url):
    ShopPage(page, base_url).open()
    title = page.locator("#frame").get_attribute("title")
    assert (title or "").strip(), "у iframe нет title"

    heading = page.frame_locator("#frame").locator("h2").inner_text(timeout=4000)
    assert "Склад" in heading, f"заголовок во фрейме: {heading!r}"

@pytest.mark.case(page="html")
def test_faq_details(page, base_url):
    ShopPage(page, base_url).open()
    details = page.locator("#faq-delivery")
    expect(details).not_to_have_attribute("open", "")
    details.locator("summary").click()
    expect(details).to_have_attribute("open", "")
    expect(page.locator("#stock")).to_have_attribute("value", "70")

@pytest.mark.case(page="ssr", defect="SSR_NO_LANG")
def test_ssr_lang(page, base_url):
    ReceiptPage(page, base_url).open()
    lang = page.evaluate("document.documentElement.getAttribute('lang')")
    assert lang, "у <html> нет атрибута lang"

@pytest.mark.case(page="ssr", defect="SSR_NO_H1")
def test_ssr_heading(page, base_url):
    ReceiptPage(page, base_url).open()
    expect(page.locator("main h1")).to_have_count(1)

@pytest.mark.case(page="ssr", defect="SSR_TOTAL_MISMATCH")
def test_ssr_total(page, base_url):
    order = ReceiptPage(page, base_url).open()
    assert order.total() == order.row_sum(), \
        f"итог {order.total()} ≠ сумме позиций {order.row_sum()}"

@pytest.mark.case(page="ssr", defect="SSR_SLOW_RENDER")
def test_ssr_ttfb(page, base_url):
    order = ReceiptPage(page, base_url).open()
    ttfb = order.ttfb_ms()
    assert ttfb < 200, f"TTFB {ttfb} мс при SLA 200 мс"

@pytest.mark.case(page="ssr")
def test_ssr_content(page, base_url):
    ReceiptPage(page, base_url).open()
    assert "VOL-000481" in page.locator("#page-heading").inner_text()
    expect(page.locator("#items tbody tr")).to_have_count(4)
    assert page.locator("#render-ms").inner_text().strip().isdigit()

@pytest.mark.case(page="canvas")
def test_canvas_board(page, base_url):
    CanvasPage(page, base_url).open()
    width = page.evaluate("document.getElementById('board').width")
    painted = page.evaluate(
        """() => { const c = document.getElementById('board');
                   const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
                   let n = 0;
                   for (let i = 3; i < d.length; i += 4) { if (d[i] > 0) n += 1; }
                   return n; }""")
    assert width > 0 and painted > 1000, f"планшет {width}px, пикселей {painted}"

@pytest.mark.case(page="canvas", defect="CANVAS_WRONG_COLOR")
def test_canvas_color(page, base_url):
    diagram = CanvasPage(page, base_url).open()
    pixels = [diagram.chart_pixel(x, 150) for x in (80, 92, 104)]
    assert any(p[2] > 150 and p[0] < 110 for p in pixels), \
        f"цвет столбцов не акцентный: {pixels}"

@pytest.mark.case(page="canvas", defect="CANVAS_HIT_OFFSET")
def test_canvas_hit_target(page, base_url):
    diagram = CanvasPage(page, base_url).open()
    for _ in range(3):
        diagram.click_center()

        page.wait_for_function(
            "() => window.__hits + window.__misses === window.__clicks")
    counters = diagram.counters()
    assert counters["hits"] == 3 and counters["misses"] == 0, \
        f"клики по центру мишени: {counters}"

@pytest.mark.case(page="canvas")
def test_canvas_animation(page, base_url):
    CanvasPage(page, base_url).open()
    first = page.evaluate("window.__frames || 0")
    page.wait_for_timeout(500)
    second = page.evaluate("window.__frames || 0")
    assert second > first, f"кадры не идут: {first} → {second}"

@pytest.mark.case(page="spa", defect="SPA_ITEM_DUP")
def test_spa_orders(page, base_url):
    status, _, payload = ApiPage(page, base_url).json("/api/orders?seed=0")
    expected = [order["id"] for order in payload.get("orders", [])]

    dashboard = DashboardPage(page, base_url).open()
    dashboard.wait_orders()
    ids = page.locator("[data-testid='order-card'] .order-id").evaluate_all(
        "nodes => nodes.map(node => node.firstChild.textContent.trim())")
    assert status == 200, f"/api/orders: HTTP {status}"
    assert ids == expected, f"список заказов {ids} не совпадает с API {expected}"

@pytest.mark.case(page="spa", defect="SPA_RECOMMENDATIONS_500")
def test_spa_recommendations(page, base_url):
    dashboard = DashboardPage(page, base_url).open()
    expect(dashboard.recommendations().first).to_be_visible(timeout=6000)
    expect(page.locator("#reco-error")).to_be_hidden()

@pytest.mark.case(page="spa", defect="SPA_STUCK_SKELETON")
def test_spa_skeleton(page, base_url):
    DashboardPage(page, base_url).open()
    try:
        expect(page.locator("#skeleton")).to_be_hidden(timeout=4000)
        hidden = True
    except AssertionError:
        hidden = False
    assert hidden, "заглушка загрузки осталась на экране"

@pytest.mark.case(page="spa", defect="SPA_CONSOLE_ERROR")
def test_spa_console(page, base_url, console):
    dashboard = DashboardPage(page, base_url).open()
    dashboard.wait_orders()
    page.wait_for_timeout(600)
    assert not console.errors, f"ошибки консоли: {console.errors[:2]}"

@pytest.mark.case(page="spa", defect="SPA_SEARCH_BROKEN")
def test_spa_search(page, base_url):
    dashboard = DashboardPage(page, base_url).open()
    dashboard.wait_orders()
    before = dashboard.orders().count()

    page.get_by_label("Найти заказ").fill("000467")
    page.wait_for_timeout(400)

    ids = [card.locator(".order-id").inner_text() for card in dashboard.orders().all()]
    assert ids, "после фильтра заказов не осталось"
    assert len(ids) < before and all("000467" in text for text in ids), \
        f"фильтр не применился: {ids}"

@pytest.mark.case(page="spa")
def test_spa_tabs(page, base_url):
    dashboard = DashboardPage(page, base_url).open()
    dashboard.wait_orders()
    page.get_by_role("button", name="Профиль").click()
    expect(page.locator("#view-profile")).to_be_visible(timeout=3000)
    assert "Контакты" in page.locator("#view-profile").inner_text()

@pytest.mark.case(page="api")
def test_api_status(page, base_url):
    api = ApiPage(page, base_url)
    status, _, body = api.json("/api/v1/status")
    assert status == 200, f"/api/v1/status: HTTP {status}"
    assert body.get("status") == "ok"

@pytest.mark.case(page="api", defect="API_ITEM_500")
def test_api_item(page, base_url):
    response = ApiPage(page, base_url).get("/api/v1/products/2")
    assert response.status == 200, \
        f"карточка 2: HTTP {response.status}, {response.text()[:120]}"

@pytest.mark.case(page="api", defect="API_SCHEMA_MISSING")
def test_api_schema(page, base_url):
    _, _, body = ApiPage(page, base_url).json("/api/v1/products/3")
    assert body.get("name"), f"в карточке нет поля name: {body}"

@pytest.mark.case(page="api", defect="API_CONTENT_TYPE")
def test_api_content_type(page, base_url):
    response = ApiPage(page, base_url).get("/api/v1/products")
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("application/json"), \
        f"Content-Type списка: {content_type}"

@pytest.mark.case(page="api", defect="API_NO_PAGINATION")
def test_api_pagination(page, base_url):
    _, _, body = ApiPage(page, base_url).json("/api/v1/products")
    meta = body.get("meta") or {}
    assert meta.get("total") == 6 and "limit" in meta and "offset" in meta, \
        f"метаданные пагинации: {json.dumps(meta, ensure_ascii=False)}"
