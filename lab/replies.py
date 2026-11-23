import json
from dataclasses import dataclass
from typing import Any

Headers = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Request:
    method: str
    path: str
    headers: dict[str, str]
    body: bytes


@dataclass(frozen=True)
class Reply:
    status: int
    body: bytes
    content_type: str
    headers: Headers = ()


def json_reply(payload: Any, status: int = 200, headers: Headers = ()) -> Reply:
    body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    return Reply(status, body, "application/json", headers)


def text_reply(
    text: str, content_type: str = "text/plain; charset=utf-8", status: int = 200
) -> Reply:
    return Reply(status, text.encode("utf-8"), content_type)


def html_reply(html: str, status: int = 200) -> Reply:
    return Reply(status, html.encode("utf-8"), "text/html; charset=utf-8")
