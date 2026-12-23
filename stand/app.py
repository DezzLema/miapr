from __future__ import annotations

import time
from pathlib import Path

import json

from flask import Flask, jsonify, render_template, request

from stand import data
from stand.defects import DEFECTS

BASE = Path(__file__).resolve().parent

SSR_SLA_MS = 200
SSR_DELAY_MS = 420

ORDERS = [
    {"id": "VOL-000481", "date": "19.12.2026", "items": 4,
     "sum": 41_880, "status": "Оплачен", "status_key": "paid"},
    {"id": "VOL-000467", "date": "12.12.2026", "items": 2,
     "sum": 8_400, "status": "Доставлен", "status_key": "done"},
    {"id": "VOL-000439", "date": "28.11.2026", "items": 1,
     "sum": 2_100, "status": "Доставлен", "status_key": "done"},
    {"id": "VOL-000402", "date": "03.11.2026", "items": 3,
     "sum": 18_500, "status": "Доставлен", "status_key": "done"},
    {"id": "VOL-000377", "date": "14.10.2026", "items": 1,
     "sum": 1_450, "status": "Отменён", "status_key": "cancel"},
    {"id": "VOL-000351", "date": "02.10.2026", "items": 5,
     "sum": 12_990, "status": "Доставлен", "status_key": "done"},
]

def _duplicate_first_order(response):

    if request.args.get("seed") == "0":
        return response
    if (request.path == "/api/orders" and response.is_json
            and response.status_code == 200):
        payload = response.get_json()
        orders = payload.get("orders") or []
        if orders:
            payload["orders"] = [orders[0]] + orders
            response.set_data(json.dumps(payload, ensure_ascii=False))
            response.headers["Content-Type"] = "application/json; charset=utf-8"
    return response

def _warm_templates(app: Flask) -> None:

    loader = app.jinja_env.loader
    for name in ("base.html", "_macros.html", "html.html", "catalog.html",
                 "ssr.html", "canvas.html", "spa.html", "api.html",
                 "embed.html"):
        app.jinja_env.get_template(name)

def create_app() -> Flask:
    app = Flask(__name__, template_folder=str(BASE / "templates"),
                static_folder=str(BASE / "static"), static_url_path="/assets")
    app.config["JSON_AS_ASCII"] = False

    app.config["DIALOG_ENABLED"] = False
    _warm_templates(app)
    app.after_request(_duplicate_first_order)

    @app.context_processor
    def inject_globals():
        return {"store": data.STORE, "categories": data.CATEGORIES}

    @app.get("/")
    @app.get("/pages/html")
    def page_html():
        html = render_template("html.html", products=data.PRODUCTS,
                               title="Витрина")

        if not app.config.get("DIALOG_ENABLED", True):
            script = (
                "<script>(function () {"
                "document.addEventListener('click', function (event) {"
                "  if (event.target.id === 'open-dialog') {"
                "    event.preventDefault();"
                "    event.stopImmediatePropagation();"
                "  }"
                "}, true);"
                "})();</script>"
            )
            html = html.replace("</body>", script + "</body>")
        return html

    @app.get("/pages/html/catalog")
    def page_html_catalog():
        return render_template("catalog.html", products=data.PRODUCTS,
                               title="Каталог")

    @app.get("/pages/ssr")
    def page_ssr():
        started = time.perf_counter()
        time.sleep(SSR_DELAY_MS / 1000)
        receipt = data.receipt()

        html = render_template("ssr.html", title="Заказ " + receipt["order"],
                               receipt=receipt, render_ms=SSR_DELAY_MS,
                               sla_ms=SSR_SLA_MS)
        response = app.make_response(html)
        response.headers["X-Render-Time"] = \
            f"{(time.perf_counter() - started) * 1000:.1f}"
        return response

    @app.get("/pages/canvas")
    def page_canvas():
        return render_template("canvas.html", title="Конструктор схем")

    @app.get("/pages/spa")
    def page_spa():
        return render_template("spa.html", title="Личный кабинет")

    @app.get("/pages/api")
    def page_api():
        return render_template("api.html", title="API каталога")

    @app.get("/embed")
    def embed():
        return render_template("embed.html")

    @app.get("/api/health")
    def health():
        return jsonify({"ok": True,
                        "pages": ["html", "ssr", "canvas", "spa", "api"]})

    @app.get("/api/orders")
    def api_orders():
        return jsonify({"orders": ORDERS,
                        "user": {"name": "Анна Смирнова", "id": 88412}})

    @app.get("/api/recommendations")
    def api_recommendations():

        return jsonify({"error": "recommendation service unavailable"}), 500

    @app.get("/api/v1/status")
    def api_status():
        return jsonify({"status": "ok", "version": "1.4.2", "uptime_h": 312})

    @app.get("/api/v1/products")
    def api_products():
        limit = int(request.args.get("limit", 10))
        offset = int(request.args.get("offset", 0))
        response = jsonify({"items": data.PRODUCTS[offset:offset + limit]})

        response.headers["Content-Type"] = "text/html; charset=utf-8"
        return response

    @app.get("/api/v1/products/<int:product_id>")
    def api_product(product_id: int):
        if product_id == 2:
            return jsonify({"error": "internal",
                            "message": "product service failed"}), 500
        if not 1 <= product_id <= len(data.PRODUCTS):
            return jsonify({"error": "not_found"}), 404
        item = dict(data.PRODUCTS[product_id - 1])
        if product_id == 3:
            item.pop("name")
        return jsonify(item)

    @app.get("/api/v1/price/<sku>")
    def api_price(sku: str):
        product = data.BY_SKU.get(sku)
        if product is None:
            return jsonify({"error": "not_found"}), 404
        return jsonify({"sku": sku, "price": product["price"],
                        "currency": "RUB", "stock": product["stock"]})

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8020, debug=False)
