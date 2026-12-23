from __future__ import annotations

from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

OPENER = build_opener(ProxyHandler({}))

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
