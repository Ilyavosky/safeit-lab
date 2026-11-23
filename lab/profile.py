from collections.abc import Callable
from dataclasses import dataclass

from lab.replies import Headers, Reply, Request


@dataclass(frozen=True)
class Profile:
    name: str
    server: str | None
    headers: Headers
    cors_reflect: bool
    route: Callable[[Request], Reply | None]
