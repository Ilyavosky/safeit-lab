import http.client
import json
import re
import threading
import unittest

from lab.profiles import REGISTRY
from lab.server import create_server

ENV_PATTERN = re.compile(
    r"(?mi)^[a-z_]*(KEY|TOKEN|PASS|SECRET|DB_URL|DATABASE_URL|MAILER_URL)[a-z_]*="
)
LFI_PATTERN = re.compile(r"root:.*:0:0:")
DUMP_PATTERN = re.compile(r"(?m)(?:DROP|CREATE|(?:UN)?LOCK) TABLE|INSERT INTO")
TRAVERSAL = "/icons/.%2e/%2e%2e/%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd"
SH_TRAVERSAL = "/cgi-bin/.%2e/%2e%2e/%2e%2e/%2e%2e/%2e%2e/%2e%2e/bin/sh"


class LabServer:
    def __init__(self, profile_name: str) -> None:
        self._server = create_server(REGISTRY[profile_name], 0, "127.0.0.1")
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> "LabServer":
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._server.shutdown()
        self._server.server_close()

    def request(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, list[tuple[str, str]], str]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.getheaders(), response.read().decode("utf-8")
        finally:
            conn.close()


def header_names(headers: list[tuple[str, str]]) -> set[str]:
    return {name.lower() for name, _ in headers}


def header_value(headers: list[tuple[str, str]], name: str) -> str | None:
    for key, value in headers:
        if key.lower() == name.lower():
            return value
    return None


class TiendaTests(unittest.TestCase):
    def test_no_security_headers_and_weak_cookies(self) -> None:
        with LabServer("tienda") as lab:
            status, headers, _ = lab.request("GET", "/")
        names = header_names(headers)
        self.assertEqual(status, 200)
        self.assertFalse(
            names & {"content-security-policy", "strict-transport-security", "x-frame-options"}
        )
        cookies = [value for key, value in headers if key.lower() == "set-cookie"]
        self.assertEqual(len(cookies), 2)
        for cookie in cookies:
            self.assertNotIn("httponly", cookie.lower())
            self.assertNotIn("secure", cookie.lower())

    def test_version_banners(self) -> None:
        with LabServer("tienda") as lab:
            _, headers, _ = lab.request("GET", "/")
        self.assertEqual(header_value(headers, "Server"), "Apache/2.4.49 (Unix)")
        self.assertEqual(header_value(headers, "X-Powered-By"), "PHP/7.4.3")

    def test_simulated_cve_2021_41773_returns_canned_text_only(self) -> None:
        with LabServer("tienda") as lab:
            status, _, body = lab.request("GET", TRAVERSAL)
            rce_status, _, _ = lab.request(
                "POST", SH_TRAVERSAL, body=b"echo hola", headers={"Content-Type": "text/plain"}
            )
        self.assertEqual(status, 200)
        self.assertRegex(body, LFI_PATTERN)
        self.assertEqual(rce_status, 404)

    def test_exposed_sql_dump(self) -> None:
        with LabServer("tienda") as lab:
            status, _, body = lab.request("GET", "/backup.sql")
        self.assertEqual(status, 200)
        self.assertRegex(body, DUMP_PATTERN)


class PedidosTests(unittest.TestCase):
    def test_env_file_matches_nuclei_pattern(self) -> None:
        with LabServer("pedidos") as lab:
            status, _, body = lab.request("GET", "/.env")
        self.assertEqual(status, 200)
        self.assertRegex(body, ENV_PATTERN)
        self.assertNotIn("<html", body.lower())

    def test_git_config_exposed(self) -> None:
        with LabServer("pedidos") as lab:
            status, _, body = lab.request("GET", "/.git/config")
        self.assertEqual(status, 200)
        self.assertIn("[core]", body)

    def test_swagger_and_actuator_exposed(self) -> None:
        with LabServer("pedidos") as lab:
            _, _, swagger = lab.request("GET", "/v2/api-docs")
            status, headers, env = lab.request("GET", "/actuator/env")
        self.assertIn('"swagger":', swagger)
        self.assertEqual(status, 200)
        self.assertIn("application/json", header_value(headers, "Content-Type") or "")
        self.assertIn("activeProfiles", env)
        self.assertIn("server.port", env)

    def test_stack_trace_on_bad_input(self) -> None:
        with LabServer("pedidos") as lab:
            status, _, body = lab.request("GET", "/api/pedidos/abc")
        self.assertEqual(status, 500)
        self.assertIn("trace", json.loads(body))

    def test_only_nosniff_present(self) -> None:
        with LabServer("pedidos") as lab:
            _, headers, _ = lab.request("GET", "/")
        names = header_names(headers)
        self.assertIn("x-content-type-options", names)
        self.assertNotIn("content-security-policy", names)
        self.assertNotIn("strict-transport-security", names)


class SociosTests(unittest.TestCase):
    def test_cors_reflects_any_origin_with_credentials(self) -> None:
        origin = "https://atacante.example"
        with LabServer("socios") as lab:
            _, headers, _ = lab.request("GET", "/", headers={"Origin": origin})
        self.assertEqual(header_value(headers, "Access-Control-Allow-Origin"), origin)
        self.assertEqual(header_value(headers, "Access-Control-Allow-Credentials"), "true")

    def test_other_profiles_do_not_reflect_origin(self) -> None:
        for name in ("tienda", "pedidos"):
            with self.subTest(profile=name), LabServer(name) as lab:
                _, headers, _ = lab.request("GET", "/", headers={"Origin": "https://x.example"})
                self.assertNotEqual(
                    header_value(headers, "Access-Control-Allow-Origin"), "https://x.example"
                )

    def test_weak_hsts_and_mixed_cookies(self) -> None:
        with LabServer("socios") as lab:
            _, headers, _ = lab.request("GET", "/")
        self.assertEqual(header_value(headers, "Strict-Transport-Security"), "max-age=300")
        cookies = [value.lower() for key, value in headers if key.lower() == "set-cookie"]
        self.assertTrue(any("secure" in cookie for cookie in cookies))
        self.assertTrue(all("httponly" not in cookie for cookie in cookies))
        self.assertTrue(any("secure" not in cookie for cookie in cookies))

    def test_idor_without_authentication(self) -> None:
        with LabServer("socios") as lab:
            status, _, body = lab.request("GET", "/api/v1/users/1")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["rol"], "admin")

    def test_login_enumerates_users_and_accepts_default_credentials(self) -> None:
        def login(lab: LabServer, user: str, password: str) -> tuple[int, str]:
            payload = json.dumps({"usuario": user, "password": password}).encode()
            status, _, body = lab.request(
                "POST", "/api/v1/login", body=payload, headers={"Content-Type": "application/json"}
            )
            return status, body

        with LabServer("socios") as lab:
            missing, _ = login(lab, "nadie", "x")
            wrong, _ = login(lab, "ana", "x")
            ok, body = login(lab, "admin", "admin")
        self.assertEqual((missing, wrong, ok), (404, 401, 200))
        self.assertIn("token", json.loads(body))

    def test_token_signature_is_not_verified(self) -> None:
        with LabServer("socios") as lab:
            payload = json.dumps({"usuario": "admin", "password": "admin"}).encode()
            _, _, body = lab.request(
                "POST", "/api/v1/login", body=payload, headers={"Content-Type": "application/json"}
            )
            token = json.loads(body)["token"]
            status, _, me = lab.request(
                "GET", "/api/v1/me", headers={"Authorization": f"Bearer {token}"}
            )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(me)["rol"], "admin")


class CommonTests(unittest.TestCase):
    def test_every_profile_labels_itself_and_never_serves_unknown_paths(self) -> None:
        for name in REGISTRY:
            with self.subTest(profile=name), LabServer(name) as lab:
                status, _, body = lab.request("GET", "/")
                self.assertIn("laboratorio", body.lower())
                self.assertEqual(status, 200)
                missing, _, _ = lab.request("GET", "/../../etc/passwd")
                self.assertEqual(missing, 404)
                security_status, _, _ = lab.request("GET", "/.well-known/security.txt")
                self.assertEqual(security_status, 200)


if __name__ == "__main__":
    unittest.main()
