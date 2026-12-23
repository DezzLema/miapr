from __future__ import annotations

import json
import time

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from support import get, start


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


@pytest.mark.case(page="html")
def test_page_ready(driver, base_url):
    ShopPage(driver, base_url).open()
    assert driver.title.startswith("Витрина"), driver.title
    assert driver.find_element(By.CSS_SELECTOR, ".promo h1").text.strip()

@pytest.mark.case(page="html")
def test_catalog_products(driver, base_url):
    page = ShopPage(driver, base_url).catalog()
    assert len(page.products()) == 6, f"карточек товара: {len(page.products())}"
    assert "с НДС" in page.cart_total() or page.cart_total()

@pytest.mark.case(page="html", defect="HTML_IMG_NO_ALT")
def test_image_alt(driver, base_url):
    ShopPage(driver, base_url).open()
    images = driver.find_elements(By.CSS_SELECTOR, "main img")
    assert images, "на странице нет изображений"
    missing = [img.get_attribute("src") for img in images
               if not (img.get_attribute("alt") or "").strip()]
    assert not missing, f"изображения без alt: {missing}"

@pytest.mark.case(page="html", defect="HTML_BROKEN_LINK")
def test_links_alive(driver, base_url):
    ShopPage(driver, base_url).open()
    broken = []
    for link in driver.find_elements(By.CSS_SELECTOR, "main a[href^='/']"):
        href = link.get_attribute("href")
        status = http_get(href)[0]
        if not 200 <= status < 400:
            broken.append((href, status))
    assert not broken, f"битые ссылки: {broken}"

@pytest.mark.case(page="html", defect="HTML_EMAIL_TYPE")
def test_form_validation(driver, base_url):
    ShopPage(driver, base_url).open()
    email = driver.find_element(By.ID, "email")
    assert email.get_attribute("type") == "email", \
        f"тип поля e-mail: {email.get_attribute('type')}"

    email.clear()
    email.send_keys("not-an-email")
    assert driver.execute_script(
        "return document.getElementById('email').checkValidity();") is False, \
        "браузер считает «not-an-email» валидным адресом"

@pytest.mark.case(page="html", defect="HTML_DUP_ID")
def test_unique_ids(driver, base_url):
    ShopPage(driver, base_url).catalog()
    duplicates = driver.execute_script(
        "const seen = {}, dup = [];"
        "document.querySelectorAll('[id]').forEach(el => {"
        "  if (seen[el.id]) { dup.push(el.id); } else { seen[el.id] = 1; }"
        "});"
        "return dup;")
    assert not duplicates, f"повторяющиеся id: {duplicates}"

@pytest.mark.case(page="html", defect="HTML_DIALOG_BROKEN")
def test_dialog_opens(driver, base_url):
    page = ShopPage(driver, base_url).open()
    button = driver.find_element(By.ID, "open-dialog")
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
    button.click()
    try:
        page.wait(2).until(lambda d: d.execute_script(
            "return document.getElementById('dlg').open;"))
    except Exception:
        pass
    assert driver.execute_script("return document.getElementById('dlg').open;"), \
        "модальное окно не открылось"

@pytest.mark.case(page="html", defect="HTML_SLOT_MISSING")
def test_shadow_slot(driver, base_url):
    page = ShopPage(driver, base_url).open()
    page.wait(3).until(lambda d: d.execute_script(
        "return !!customElements.get('shop-review');"))
    text = driver.execute_script(
        "const el = document.getElementById('review-1');"
        "return el ? el.innerText : '';")
    assert "Собрали щит" in (text or ""), f"текст отзыва не отрисован: {text!r}"

@pytest.mark.case(page="html")
def test_video_and_track(driver, base_url):
    page = ShopPage(driver, base_url).open()
    page.wait(8).until(lambda d: d.execute_script(
        "const v = document.getElementById('clip');"
        "return v.readyState >= 1 || v.error !== null;"))
    duration = driver.execute_script("return document.getElementById('clip').duration;")
    assert duration and duration > 1.0, f"длительность видео: {duration}"
    tracks = driver.find_elements(By.CSS_SELECTOR, "#clip track")
    assert len(tracks) == 1 and tracks[0].get_attribute("kind") == "captions"

@pytest.mark.case(page="html")
def test_warehouse_frame(driver, base_url):
    ShopPage(driver, base_url).open()
    frame = driver.find_element(By.ID, "frame")
    assert (frame.get_attribute("title") or "").strip(), "у iframe нет title"
    driver.switch_to.frame(frame)
    try:
        heading = WebDriverWait(driver, 4).until(
            EC.visibility_of_element_located((By.TAG_NAME, "h2"))).text
    finally:
        driver.switch_to.default_content()
    assert "Склад" in heading, f"заголовок во фрейме: {heading!r}"

@pytest.mark.case(page="html")
def test_faq_details(driver, base_url):
    page = ShopPage(driver, base_url).open()
    details = driver.find_element(By.ID, "faq-delivery")
    assert details.get_attribute("open") is None, "блок раскрыт по умолчанию"
    summary = details.find_element(By.TAG_NAME, "summary")
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", summary)
    summary.click()
    page.wait(2).until(lambda d: d.find_element(By.ID, "faq-delivery")
                       .get_attribute("open") is not None)
    assert driver.find_element(By.ID, "stock").get_attribute("value") == "70"

@pytest.mark.case(page="ssr", defect="SSR_NO_LANG")
def test_ssr_lang(driver, base_url):
    ReceiptPage(driver, base_url).open()
    lang = driver.execute_script(
        "return document.documentElement.getAttribute('lang');")
    assert lang, "у <html> нет атрибута lang"

@pytest.mark.case(page="ssr", defect="SSR_NO_H1")
def test_ssr_heading(driver, base_url):
    ReceiptPage(driver, base_url).open()
    headings = driver.find_elements(By.CSS_SELECTOR, "main h1")
    assert headings and headings[0].text.strip(), "номер заказа не оформлен как h1"

@pytest.mark.case(page="ssr", defect="SSR_TOTAL_MISMATCH")
def test_ssr_total(driver, base_url):
    page = ReceiptPage(driver, base_url).open()
    assert page.total() == page.row_sum(), \
        f"итог {page.total()} ≠ сумме позиций {page.row_sum()}"

@pytest.mark.case(page="ssr", defect="SSR_SLOW_RENDER")
def test_ssr_ttfb(driver, base_url):
    page = ReceiptPage(driver, base_url).open()
    ttfb = page.ttfb_ms()
    assert ttfb < 200, f"TTFB {ttfb} мс при SLA 200 мс"

@pytest.mark.case(page="ssr")
def test_ssr_content(driver, base_url):
    page = ReceiptPage(driver, base_url).open()
    assert "VOL-000481" in driver.find_element(By.ID, "page-heading").text
    assert len(page.rows()) == 4, f"позиций в заказе: {len(page.rows())}"
    assert driver.find_element(By.ID, "render-ms").text.strip().isdigit()

@pytest.mark.case(page="canvas")
def test_canvas_board(driver, base_url):
    page = CanvasPage(driver, base_url).open()
    width = page.js("return document.getElementById('board').width;")
    painted = page.js(
        "const c = document.getElementById('board');"
        "const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;"
        "let n = 0; for (let i = 3; i < d.length; i += 4) { if (d[i] > 0) n += 1; }"
        "return n;")
    assert width > 0 and painted > 1000, f"планшет {width}px, пикселей {painted}"

@pytest.mark.case(page="canvas", defect="CANVAS_WRONG_COLOR")
def test_canvas_color(driver, base_url):
    page = CanvasPage(driver, base_url).open()
    pixels = [page.chart_pixel(x, 150) for x in (80, 92, 104)]
    assert any(p[2] > 150 and p[0] < 110 for p in pixels), \
        f"цвет столбцов не акцентный: {pixels}"

@pytest.mark.case(page="canvas", defect="CANVAS_HIT_OFFSET")
def test_canvas_hit_target(driver, base_url):
    page = CanvasPage(driver, base_url).open()
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});",
                          driver.find_element(By.ID, "target"))
    wait = page.wait(4)
    for _ in range(3):
        page.click_target_center()

        wait.until(lambda d: d.execute_script(
            "return window.__clicks > 0 && window.__hits + window.__misses === window.__clicks;"))
    counters = page.counters()
    assert counters["hits"] == 3 and counters["misses"] == 0, \
        f"клики по центру мишени: {counters}"

@pytest.mark.case(page="canvas")
def test_canvas_animation(driver, base_url):
    page = CanvasPage(driver, base_url).open()
    first = page.js("return window.__frames || 0;")
    time.sleep(0.5)
    second = page.js("return window.__frames || 0;")
    assert second > first, f"кадры не идут: {first} → {second}"

@pytest.mark.case(page="spa", defect="SPA_ITEM_DUP")
def test_spa_orders(driver, base_url):
    status, _, body = http_json(base_url + "/api/orders?seed=0")
    expected = [order["id"] for order in body.get("orders", [])]

    page = DashboardPage(driver, base_url).open()
    page.wait(6).until(lambda d: d.execute_script(
        "return document.querySelectorAll(\"[data-testid='order-card']\").length > 0;"))
    ids = [driver.execute_script(
        "return arguments[0].querySelector('.order-id').firstChild.textContent.trim();",
        card) for card in page.order_cards()]

    assert status == 200, f"/api/orders: HTTP {status}"
    assert ids == expected, f"список заказов {ids} не совпадает с API {expected}"

@pytest.mark.case(page="spa", defect="SPA_RECOMMENDATIONS_500")
def test_spa_recommendations(driver, base_url):
    page = DashboardPage(driver, base_url).open()
    page.wait(6).until(lambda d: len(page.recommendations()) >= 1
                       or d.find_element(By.ID, "reco-error").is_displayed())
    assert not driver.find_element(By.ID, "reco-error").is_displayed(), \
        "блок «Повторить заказ» получил ошибку 500"
    assert page.recommendations(), "рекомендации не отрисованы"

@pytest.mark.case(page="spa", defect="SPA_STUCK_SKELETON")
def test_spa_skeleton(driver, base_url):
    page = DashboardPage(driver, base_url).open()
    try:
        page.wait(4).until(lambda d: not d.find_element(By.ID, "skeleton").is_displayed())
        hidden = True
    except Exception:
        hidden = False
    assert hidden, "заглушка загрузки осталась на экране"

@pytest.mark.case(page="spa", defect="SPA_CONSOLE_ERROR")
def test_spa_console(driver, base_url):
    page = DashboardPage(driver, base_url).open()
    page.wait(6).until(lambda d: len(page.order_cards()) >= 1)
    time.sleep(0.6)
    errors = page.console_errors()
    assert not errors, f"ошибки консоли: {[e['message'][:120] for e in errors[:2]]}"

@pytest.mark.case(page="spa", defect="SPA_SEARCH_BROKEN")
def test_spa_search(driver, base_url):
    page = DashboardPage(driver, base_url).open()
    page.wait(6).until(lambda d: len(page.order_cards()) >= 1)
    before = len(page.order_cards())

    driver.find_element(By.ID, "search").send_keys("000467")
    time.sleep(0.5)

    ids = [card.find_element(By.CSS_SELECTOR, ".order-id").text
           for card in page.order_cards()]
    assert ids, "после фильтра заказов не осталось"
    assert len(ids) < before and all("000467" in text for text in ids), \
        f"фильтр не применился: {ids}"

@pytest.mark.case(page="spa")
def test_spa_tabs(driver, base_url):
    page = DashboardPage(driver, base_url).open()
    page.wait(6).until(lambda d: len(page.order_cards()) >= 1)
    driver.find_element(By.CSS_SELECTOR, "button[data-tab='profile']").click()
    page.wait(3).until(EC.visibility_of_element_located((By.ID, "view-profile")))
    assert "Контакты" in driver.find_element(By.ID, "view-profile").text

@pytest.mark.case(page="api")
def test_api_status(base_url):
    status, _, body = http_json(base_url + "/api/v1/status")
    assert status == 200, f"/api/v1/status: HTTP {status}"
    assert body.get("status") == "ok"

@pytest.mark.case(page="api", defect="API_ITEM_500")
def test_api_item(base_url):
    status, _, body = http_get(base_url + "/api/v1/products/2")
    assert status == 200, f"карточка 2: HTTP {status}, {body[:120]}"

@pytest.mark.case(page="api", defect="API_SCHEMA_MISSING")
def test_api_schema(base_url):
    status, _, body = http_json(base_url + "/api/v1/products/3")
    assert status == 200, f"карточка 3: HTTP {status}"
    assert body.get("name"), f"в карточке нет поля name: {body}"

@pytest.mark.case(page="api", defect="API_CONTENT_TYPE")
def test_api_content_type(base_url):
    _, headers, _ = http_get(base_url + "/api/v1/products")
    content_type = headers.get("Content-Type", "")
    assert content_type.startswith("application/json"), \
        f"Content-Type списка: {content_type}"

@pytest.mark.case(page="api", defect="API_NO_PAGINATION")
def test_api_pagination(base_url):
    _, _, body = http_json(base_url + "/api/v1/products")
    meta = body.get("meta") or {}
    assert meta.get("total") == 6 and "limit" in meta and "offset" in meta, \
        f"метаданные пагинации: {json.dumps(meta, ensure_ascii=False)}"
