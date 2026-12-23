from __future__ import annotations

import socket
import threading
import time
from dataclasses import dataclass
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from werkzeug.serving import make_server

from stand.app import create_app

OPENER = build_opener(ProxyHandler({}))


@dataclass
class Stand:
    url: str
    server: object
    thread: threading.Thread

    def stop(self) -> None:
        self.server.shutdown()
        self.thread.join(timeout=5)


def get(url: str, timeout: float = 5.0) -> tuple[int, dict, str]:
    try:
        with OPENER.open(Request(url, method="GET"), timeout=timeout) as response:
            return (response.status, dict(response.headers),
                    response.read().decode("utf-8", "replace"))
    except HTTPError as error:
        return (error.code, dict(error.headers),
                error.read().decode("utf-8", "replace"))


def status(url: str, timeout: float = 2.0) -> int:
    return get(url, timeout=timeout)[0]


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start() -> Stand:
    app = create_app()
    port = free_port()
    server = make_server("127.0.0.1", port, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 10
    while time.time() < deadline:
        if status(url + "/api/health") == 200:
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("стенд не поднялся за 10 секунд")

    return Stand(url=url, server=server, thread=thread)
