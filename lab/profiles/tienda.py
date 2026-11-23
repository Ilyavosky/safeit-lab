import secrets

from lab.fixtures import BACKUP_SQL, PASSWD
from lab.profile import Profile
from lab.replies import Reply, Request, json_reply, text_reply

TRAVERSAL_PREFIXES = ("/icons/.%2e/", "/cgi-bin/.%2e/")

PRODUCTS = [
    {"id": 1, "nombre": "Teclado de prueba", "precio": 350},
    {"id": 2, "nombre": "Raton de prueba", "precio": 180},
]


def _root() -> Reply:
    cookies = (
        ("Set-Cookie", f"PHPSESSID={secrets.token_hex(16)}; path=/"),
        ("Set-Cookie", "cart=lab-carrito-vacio; path=/"),
    )
    payload = {
        "servicio": "tienda-legada",
        "version": "1.4.2",
        "aviso": "Objetivo de laboratorio de SafeIT. Datos ficticios.",
        "rutas": ["/api/productos"],
    }
    return json_reply(payload, headers=cookies)


def _is_traversal(path: str) -> bool:
    lowered = path.lower()
    return lowered.startswith(TRAVERSAL_PREFIXES) and lowered.endswith("/etc/passwd")


def route(request: Request) -> Reply | None:
    if request.method not in ("GET", "HEAD"):
        return None
    path = request.path
    if path == "/":
        return _root()
    if path == "/api/productos":
        return json_reply(PRODUCTS)
    if path == "/backup.sql":
        return text_reply(BACKUP_SQL, "application/sql")
    if path == "/robots.txt":
        return text_reply("User-agent: *\nDisallow: /backup.sql\nDisallow: /admin\n")
    if _is_traversal(path):
        return text_reply(PASSWD)
    return None


PROFILE = Profile(
    name="tienda",
    server="Apache/2.4.49 (Unix)",
    headers=(("X-Powered-By", "PHP/7.4.3"),),
    cors_reflect=False,
    route=route,
)
