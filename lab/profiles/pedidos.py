from lab.fixtures import ENV_FILE, GIT_CONFIG, GIT_HEAD
from lab.profile import Profile
from lab.replies import Reply, Request, html_reply, json_reply, text_reply

ORDERS = {
    1: {"id": 1, "cliente": "Cliente Ficticio A", "total": 1200, "estado": "enviado"},
    2: {"id": 2, "cliente": "Cliente Ficticio B", "total": 450, "estado": "pendiente"},
    3: {"id": 3, "cliente": "Cliente Ficticio C", "total": 99, "estado": "entregado"},
}

OPENAPI = {
    "swagger": "2.0",
    "info": {"title": "API de pedidos (laboratorio)", "version": "1.0.0"},
    "basePath": "/",
    "paths": {
        "/api/pedidos": {"get": {"summary": "Lista pedidos"}},
        "/api/pedidos/{id}": {"get": {"summary": "Detalle de un pedido"}},
        "/actuator/env": {"get": {"summary": "Variables de entorno"}},
    },
}

ENV_ENDPOINT = {
    "activeProfiles": ["prod"],
    "propertySources": [
        {
            "name": "server.ports",
            "properties": {"local.server.port": {"value": 8080}},
        },
        {
            "name": "applicationConfig: [classpath:/application.yml]",
            "properties": {
                "server.port": {"value": 8080},
                "spring.datasource.username": {"value": "lab_user"},
                "spring.datasource.password": {"value": "lab-contrasena-ficticia"},
                "spring.mail.password": {"value": "******"},
            },
        },
    ],
}

STACK_TRACE = {
    "timestamp": "2026-01-01T00:00:00Z",
    "status": 500,
    "error": "Internal Server Error",
    "message": "No se pudo consultar el pedido",
    "query": "SELECT * FROM pedidos WHERE id = 'abc'",
    "trace": (
        'java.lang.NumberFormatException: For input string: "abc"\n'
        "\tat com.lab.pedidos.PedidoRepository.find(PedidoRepository.java:42)\n"
        "\tat com.lab.pedidos.PedidoController.get(PedidoController.java:27)\n"
        "\tat org.springframework.web.servlet.FrameworkServlet.service(FrameworkServlet.java:897)"
    ),
}

DOCS_HTML = (
    "<!DOCTYPE html><html><head><title>Swagger UI</title></head>"
    '<body><div id="swagger-ui">Swagger UI de laboratorio. Ver /v2/api-docs.</div></body></html>'
)

ADMIN_HTML = (
    "<!DOCTYPE html><html><head><title>Panel de administracion - Pedidos</title></head>"
    "<body><h1>Panel de administracion</h1><p>Sin autenticacion. Datos ficticios.</p>"
    "<ul><li>Pedido 1</li><li>Pedido 2</li><li>Pedido 3</li></ul></body></html>"
)

STATIC = {
    "/.env": lambda: text_reply(ENV_FILE),
    "/.env.bak": lambda: text_reply(ENV_FILE),
    "/.git/config": lambda: text_reply(GIT_CONFIG),
    "/.git/HEAD": lambda: text_reply(GIT_HEAD),
    "/v2/api-docs": lambda: json_reply(OPENAPI),
    "/swagger.json": lambda: json_reply(OPENAPI),
    "/openapi.json": lambda: json_reply(OPENAPI),
    "/docs": lambda: html_reply(DOCS_HTML),
    "/swagger-ui.html": lambda: html_reply(DOCS_HTML),
    "/actuator": lambda: json_reply(
        {"_links": {"env": {"href": "/actuator/env"}, "health": {"href": "/actuator/health"}}}
    ),
    "/actuator/env": lambda: json_reply(ENV_ENDPOINT),
    "/env": lambda: json_reply(ENV_ENDPOINT),
    "/actuator/health": lambda: json_reply({"status": "UP"}),
    "/health": lambda: json_reply({"status": "UP"}),
    "/admin": lambda: html_reply(ADMIN_HTML),
    "/admin/": lambda: html_reply(ADMIN_HTML),
    "/api/pedidos": lambda: json_reply(list(ORDERS.values())),
    "/robots.txt": lambda: text_reply("User-agent: *\nDisallow: /admin\nDisallow: /actuator\n"),
}


def _order(path: str) -> Reply | None:
    raw = path.removeprefix("/api/pedidos/")
    if raw == path or "/" in raw:
        return None
    if raw.isdigit() and int(raw) in ORDERS:
        return json_reply(ORDERS[int(raw)])
    if raw.isdigit():
        return json_reply({"error": "Pedido no encontrado"}, status=404)
    return json_reply(STACK_TRACE, status=500)


def route(request: Request) -> Reply | None:
    if request.method not in ("GET", "HEAD"):
        return None
    path = request.path
    if path == "/":
        return json_reply(
            {
                "servicio": "pedidos-api",
                "version": "2.3.0",
                "aviso": "Objetivo de laboratorio de SafeIT. Datos ficticios.",
                "rutas": ["/api/pedidos", "/api/pedidos/{id}"],
            }
        )
    factory = STATIC.get(path)
    if factory is not None:
        return factory()
    return _order(path)


PROFILE = Profile(
    name="pedidos",
    server="nginx/1.14.0",
    headers=(
        ("X-Content-Type-Options", "nosniff"),
        ("X-Application-Context", "pedidos-api:prod:8080"),
        ("Access-Control-Allow-Origin", "*"),
    ),
    cors_reflect=False,
    route=route,
)
