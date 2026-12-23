import socket
import threading
import time
from dataclasses import dataclass

from werkzeug.serving import make_server

from framework.http import status
from stand.app import create_app

@dataclass
class Stand:
    url: str
    server: object
    thread: threading.Thread

    def stop(self) -> None:
        self.server.shutdown()
        self.thread.join(timeout=5)

def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

def start() -> Stand:
    app = create_app()
    port = _free_port()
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
