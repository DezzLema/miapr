from __future__ import annotations

import argparse
import threading
import webbrowser

from stand.app import app

def main() -> None:
    parser = argparse.ArgumentParser(description="Стенд «Вольт»: запуск для просмотра")
    parser.add_argument("--port", type=int, default=8020)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--no-browser", action="store_true",
                        help="не открывать браузер автоматически")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    print(f"Стенд запущен: {url}")
    print("Страницы: / · /pages/html/catalog · /pages/ssr · /pages/canvas · /pages/spa · /pages/api")
    print("Остановить: Ctrl+C")

    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()

    app.run(host=args.host, port=args.port, debug=False)

if __name__ == "__main__":
    main()
