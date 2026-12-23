from __future__ import annotations

from dataclasses import dataclass

TECHS = ("HTML", "SSR", "Canvas", "SPA", "API")
TECH_CODE = {"html": 0, "ssr": 1, "canvas": 2, "spa": 3, "api": 4}
PAGE_TECH = {page: TECHS[code] for page, code in TECH_CODE.items()}
PAGES = tuple(TECH_CODE)

@dataclass(frozen=True)
class Defect:
    code: str
    page: str
    title: str
    weight: float
    detected_by: str

DEFECTS: tuple[Defect, ...] = (

    Defect("HTML_IMG_NO_ALT", "html",
           "Главный баннер опубликован без атрибута alt", 0.15,
           "test_image_alt"),
    Defect("HTML_BROKEN_LINK", "html",
           "Ссылка «Перейти в каталог» на баннере ведёт на 404", 0.30,
           "test_links_alive"),
    Defect("HTML_DUP_ID", "html",
           "Идентификатор total используется на итогах корзины дважды", 0.10,
           "test_unique_ids"),
    Defect("HTML_EMAIL_TYPE", "html",
           "Поле e-mail в подписке объявлено как type=\"text\"", 0.20,
           "test_form_validation"),
    Defect("HTML_DIALOG_BROKEN", "html",
           "Кнопка «Условия доставки» не открывает модальное окно", 0.30,
           "test_dialog_opens"),
    Defect("HTML_SLOT_MISSING", "html",
           "В карточке <shop-review> потерян <slot>: текст отзыва не виден", 0.30,
           "test_shadow_slot"),
    Defect("HTML_NO_META", "html",
           "У страницы отсутствует <meta name=\"description\">", 0.10, ""),

    Defect("SSR_NO_LANG", "ssr",
           "В серверном шаблоне не выводится атрибут lang", 0.15,
           "test_ssr_lang"),
    Defect("SSR_NO_H1", "ssr",
           "Номер заказа свёрстан как <div>, а не <h1>", 0.20,
           "test_ssr_heading"),
    Defect("SSR_TOTAL_MISMATCH", "ssr",
           "НДС считается от суммы без скидки: итог завышен на 2 180 ₽", 0.30,
           "test_ssr_total"),
    Defect("SSR_SLOW_RENDER", "ssr",
           "Счёт заказа: сервер отвечает 420 мс при SLA 200 мс", 0.25,
           "test_ssr_ttfb"),

    Defect("CANVAS_HIT_OFFSET", "canvas",
           "Текст узла перекрывает клик: попадание считается правее мишени", 0.40,
           "test_canvas_hit_target"),
    Defect("CANVAS_WRONG_COLOR", "canvas",
           "Столбцы диаграммы залиты цветом ошибки вместо акцентного", 0.20,
           "test_canvas_color"),

    Defect("SPA_RECOMMENDATIONS_500", "spa",
           "Блок «Повторить заказ» получает 500 от сервера", 0.30,
           "test_spa_recommendations"),
    Defect("SPA_STUCK_SKELETON", "spa",
           "Заглушка загрузки не скрывается после получения заказов", 0.35,
           "test_spa_skeleton"),
    Defect("SPA_CONSOLE_ERROR", "spa",
           "Необработанное исключение в консоли при рендере", 0.25,
           "test_spa_console"),
    Defect("SPA_SEARCH_BROKEN", "spa",
           "Поле «Найти заказ» не фильтрует список", 0.20, "test_spa_search"),
    Defect("SPA_ITEM_DUP", "spa",
           "Первый заказ продублирован в списке", 0.25, "test_spa_orders"),

    Defect("API_ITEM_500", "api",
           "GET /api/v1/products/2 отвечает 500", 0.40, "test_api_item"),
    Defect("API_SCHEMA_MISSING", "api",
           "В карточке товара 3 отсутствует поле name", 0.30,
           "test_api_schema"),
    Defect("API_CONTENT_TYPE", "api",
           "Список товаров отдаётся с Content-Type text/html", 0.20,
           "test_api_content_type"),
    Defect("API_NO_PAGINATION", "api",
           "В ответе списка нет блока meta с пагинацией", 0.20,
           "test_api_pagination"),
)

BY_CODE = {defect.code: defect for defect in DEFECTS}
BY_PAGE = {page: [d for d in DEFECTS if d.page == page] for page in PAGES}

def page_weight(page: str) -> float:
    total = sum(d.weight for d in BY_PAGE[page])
    return min(1.0, round(total, 3))
