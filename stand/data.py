STORE = {
    "name": "Вольт",
    "legal": "ООО «Вольт Электро»",
    "inn": "7325018742",
    "phone": "8 800 555-01-24",
    "phone_href": "+78005550124",
    "email": "shop@volt-systems.ru",
    "address": "г. Ульяновск, Московское шоссе, 12",
    "hours": "Ежедневно с 9:00 до 21:00",
}

PRODUCTS = [
    {"id": 1, "sku": "K-200", "name": "Контроллер К-200",
     "category": "Автоматика", "price": 14500, "old_price": 16200,
     "stock": 12, "rating": 5, "reviews": 38,
     "badge": ("hit", "Хит продаж"),
     "specs": ["24 канала ввода-вывода", "Эthernet и Modbus RTU",
               "Питание 24 В"]},
    {"id": 2, "sku": "DD-10", "name": "Датчик давления ДД-10",
     "category": "Датчики", "price": 4200, "old_price": None,
     "stock": 64, "rating": 4, "reviews": 21,
     "badge": None,
     "specs": ["Диапазон 0…16 бар", "Выход 4…20 мА", "IP65"]},
    {"id": 3, "sku": "RM-4", "name": "Модуль реле РМ-4",
     "category": "Автоматика", "price": 2100, "old_price": None,
     "stock": 0, "rating": 4, "reviews": 9,
     "badge": ("soon", "Под заказ"),
     "specs": ["4 канала по 10 А", "DIN-рейка", "Индикация питания"]},
    {"id": 4, "sku": "BP-24", "name": "Блок питания БП-24",
     "category": "Питание", "price": 5600, "old_price": 6100,
     "stock": 7, "rating": 4, "reviews": 15,
     "badge": ("sale", "−8 %"),
     "specs": ["24 В / 5 А", "Защита от КЗ", "Клеммы под винт"]},
    {"id": 5, "sku": "KV-3", "name": "Кабель КВ-3",
     "category": "Кабель", "price": 340, "old_price": None,
     "stock": 240, "rating": 3, "reviews": 4,
     "badge": None,
     "specs": ["3×1,5 мм²", "Экран", "Бухта 100 м"]},
    {"id": 6, "sku": "IN-7", "name": "Индикатор И-7",
     "category": "Индикация", "price": 990, "old_price": None,
     "stock": 31, "rating": 5, "reviews": 2,
     "badge": ("new", "Новинка"),
     "specs": ["LED-матрица", "Крепление 22 мм", "24 В"]},
]

BY_SKU = {product["sku"]: product for product in PRODUCTS}

CATEGORIES = ["Все", "Автоматика", "Датчики", "Питание", "Кабель", "Индикация"]

CART = [
    {"sku": "K-200", "qty": 1},
    {"sku": "DD-10", "qty": 2},
    {"sku": "BP-24", "qty": 2},
    {"sku": "KV-3", "qty": 10},
]

DISCOUNT_RATE = {
    "K-200": 0.10,
    "BP-24": 0.08,
}
VAT_RATE = 0.20

COMPLEXITY = {
    "html": {"dom": 3, "scripts": 0, "api": 0, "module": 4.2},
    "ssr": {"dom": 3, "scripts": 0, "api": 0, "module": 4.6},
    "canvas": {"dom": 2, "scripts": 2, "api": 0, "module": 5.8},
    "spa": {"dom": 3, "scripts": 5, "api": 3, "module": 6.4},
    "api": {"dom": 0, "scripts": 0, "api": 9, "module": 2.8},
}

def money(value: int) -> str:
    return f"{value:,}".replace(",", " ") + " ₽"

def receipt() -> dict:
    lines = []
    for row in CART:
        product = BY_SKU[row["sku"]]
        gross = product["price"] * row["qty"]
        discount = round(gross * DISCOUNT_RATE.get(row["sku"], 0.0))
        lines.append({
            "sku": row["sku"],
            "name": product["name"],
            "qty": row["qty"],
            "price": product["price"],
            "gross": gross,
            "discount": discount,
            "net": gross - discount,
        })

    subtotal = sum(line["gross"] for line in lines)
    discount = sum(line["discount"] for line in lines)
    base = subtotal - discount
    vat = round(base * VAT_RATE)
    total = base + vat
    total_with_bug = base + round(subtotal * VAT_RATE)
    return {
        "order": "VOL-000481",
        "created": "19.12.2026 14:32",
        "lines": lines,
        "subtotal": subtotal,
        "discount": discount,
        "vat": vat,
        "total": total,
        "total_with_bug": total_with_bug,
        "delivery": "Курьер, 23 декабря",
        "payment": "Оплачено картой ·· 4417",
        "customer": "Анна Смирнова",
    }
