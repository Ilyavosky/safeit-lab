import base64
import json
import secrets
from typing import Any

from lab.fixtures import CONTRACTS_CSV, CROSSDOMAIN
from lab.profile import Profile
from lab.replies import Reply, Request, html_reply, json_reply, text_reply

USERS = {
    1: {
        "id": 1,
        "usuario": "admin",
        "nombre": "Admin Ficticio",
        "correo": "admin@ejemplo.invalid",
        "rol": "admin",
    },
    2: {
        "id": 2,
        "usuario": "ana",
        "nombre": "Ana Ficticia",
        "correo": "ana@ejemplo.invalid",
        "rol": "socio",
    },
    3: {
        "id": 3,
        "usuario": "luis",
        "nombre": "Luis Ficticio",
        "correo": "luis@ejemplo.invalid",
        "rol": "socio",
    },
}

LISTING_HTML = (
    "<!DOCTYPE html><html><head><title>Index of /files/</title></head>"
    "<body><h1>Index of /files/</h1><ul>"
    '<li><a href="/files/contratos.csv">contratos.csv</a></li>'
    "</ul></body></html>"
)


def _b64(data: dict[str, Any]) -> str:
    raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _unb64(part: str) -> dict[str, Any] | None:
    try:
        decoded = base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))
        value = json.loads(decoded)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _root() -> Reply:
    cookies = (
        ("Set-Cookie", f"auth={secrets.token_hex(16)}; Path=/; Secure"),
        ("Set-Cookie", "prefs=compacto; Path=/"),
    )
    payload = {
        "servicio": "socios-api",
        "version": "0.9.1",
        "aviso": "Objetivo de laboratorio de SafeIT. Datos ficticios.",
        "rutas": ["/api/v1/users", "/api/v1/login", "/api/v1/me"],
    }
    return json_reply(payload, headers=cookies)


def _user(path: str) -> Reply | None:
    raw = path.removeprefix("/api/v1/users/")
    if raw == path or not raw.isdigit():
        return None
    user = USERS.get(int(raw))
    if user is None:
        return json_reply({"error": "Usuario no encontrado"}, status=404)
    return json_reply(user)


def _login(request: Request) -> Reply:
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return json_reply({"error": "JSON invalido"}, status=400)
    if not isinstance(data, dict):
        return json_reply({"error": "JSON invalido"}, status=400)
    username = str(data.get("usuario", ""))
    password = str(data.get("password", ""))
    known = {user["usuario"] for user in USERS.values()}
    if username not in known:
        return json_reply({"error": "El usuario no existe"}, status=404)
    if username == "admin" and password == "admin":
        token = f"{_b64({'alg': 'none', 'typ': 'JWT'})}.{_b64({'sub': 'admin', 'rol': 'admin'})}."
        return json_reply({"token": token})
    return json_reply({"error": "Contrasena incorrecta"}, status=401)


def _me(request: Request) -> Reply:
    header = request.headers.get("authorization", "")
    parts = header.removeprefix("Bearer ").split(".")
    claims = _unb64(parts[1]) if len(parts) >= 2 else None
    if claims is None:
        return json_reply({"error": "Token requerido"}, status=401)
    return json_reply({"sub": claims.get("sub"), "rol": claims.get("rol")})


def route(request: Request) -> Reply | None:
    path = request.path
    if request.method == "POST":
        if path == "/api/v1/login":
            return _login(request)
        return None
    if request.method not in ("GET", "HEAD"):
        return None
    if path == "/":
        return _root()
    if path == "/api/v1/users":
        return json_reply(list(USERS.values()))
    if path == "/api/v1/me":
        return _me(request)
    if path == "/files/":
        return html_reply(LISTING_HTML)
    if path == "/files/contratos.csv":
        return text_reply(CONTRACTS_CSV, "text/csv")
    if path == "/crossdomain.xml":
        return text_reply(CROSSDOMAIN, "text/xml")
    if path == "/robots.txt":
        return text_reply("User-agent: *\nDisallow: /files/\nDisallow: /api/v1/users\n")
    return _user(path)


PROFILE = Profile(
    name="socios",
    server="Microsoft-IIS/7.5",
    headers=(
        ("Strict-Transport-Security", "max-age=300"),
        ("X-Frame-Options", "SAMEORIGIN"),
        ("X-Content-Type-Options", "nosniff"),
        ("X-Powered-By", "ASP.NET"),
        ("X-AspNet-Version", "2.0.50727"),
    ),
    cors_reflect=True,
    route=route,
)
