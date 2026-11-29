import os
import secrets
import unittest
from unittest.mock import patch

from proyectobackend.security.http_config import ConfiguracionHTTP
from tests.soporte_api import ApiDePrueba


class TestConfiguracionHTTP(unittest.TestCase):
    def test_lee_origenes_y_opciones_de_cookie_desde_entorno(self):
        with patch.dict(
            os.environ,
            {
                "API_ALLOWED_ORIGINS": "https://app.example.com, http://localhost:3000",
                "REFRESH_COOKIE_SECURE": "true",
                "REFRESH_COOKIE_SAMESITE": "strict",
            },
            clear=False,
        ):
            config = ConfiguracionHTTP.desde_entorno()

        self.assertEqual(
            config.origenes_permitidos,
            ("https://app.example.com", "http://localhost:3000"),
        )
        self.assertTrue(config.cookie_refresh_segura)
        self.assertEqual(config.cookie_samesite, "strict")

    def test_rechaza_origenes_ambiguos_y_samesite_none_sin_secure(self):
        with self.assertRaises(ValueError):
            ConfiguracionHTTP(("*",), False, "lax")
        with self.assertRaises(ValueError):
            ConfiguracionHTTP(("https://*.example.com",), False, "lax")
        with self.assertRaises(ValueError):
            ConfiguracionHTTP(("https://app.example.com/ruta",), False, "lax")
        with self.assertRaises(ValueError):
            ConfiguracionHTTP(("https://app.example.com",), False, "none")


class TestTransporteSesionesHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = ApiDePrueba(autenticar=False, cookies_seguras=True)
        cls.addClassCleanup(cls.api.cerrar)
        cls.api.iniciar()

    def setUp(self):
        self.datos = {
            "email": secrets.token_hex(8) + "@example.com",
            "password": secrets.token_urlsafe(24),
        }

    def registrar_e_iniciar(self):
        estado, _ = self.api.solicitar("POST", "/auth/registro", self.datos)
        self.assertEqual(estado, 201)
        estado, cuerpo = self.api.solicitar(
            "POST",
            "/auth/login",
            self.datos,
            headers={
                "Origin": "http://localhost:3000",
                "X-Session-Transport": "cookie",
            },
        )
        self.assertEqual(estado, 200)
        self.assertEqual(set(cuerpo), {"access_token", "token_type"})
        return cuerpo

    def cookies_actuales(self):
        return self.api.cookies["refresh_token"], self.api.cookies["csrf_token"]

    @staticmethod
    def cabeceras_csrf(refresh, csrf, origin="http://localhost:3000"):
        return {
            "Origin": origin,
            "X-CSRF-Token": csrf,
            "X-Session-Transport": "cookie",
            "Cookie": f"refresh_token={refresh}; csrf_token={csrf}",
        }

    def test_login_emite_refresh_httponly_y_csrf_seguras_fuera_del_json(self):
        cuerpo = self.registrar_e_iniciar()
        refresh, csrf = self.cookies_actuales()

        self.assertTrue(refresh)
        self.assertTrue(csrf)
        self.assertNotIn(refresh, str(cuerpo))
        self.assertEqual(self.api.ultimo_headers["cache-control"], "no-store")
        self.assertEqual(len(self.api.ultimo_set_cookie), 2)
        refresh_cookie, csrf_cookie = self.api.ultimo_set_cookie
        self.assertIn("refresh_token=", refresh_cookie)
        self.assertIn("HttpOnly", refresh_cookie)
        self.assertIn("Secure", refresh_cookie)
        self.assertIn("Path=/auth", refresh_cookie)
        self.assertIn("SameSite=lax", refresh_cookie)
        self.assertIn("Max-Age=604800", refresh_cookie)
        self.assertIn("csrf_token=", csrf_cookie)
        self.assertIn("Secure", csrf_cookie)
        self.assertIn("Path=/;", csrf_cookie)
        self.assertEqual(self.api.ultimo_headers["x-csrf-token"], csrf)
        self.assertIn(
            "X-CSRF-Token", self.api.ultimo_headers["access-control-expose-headers"]
        )
        self.assertNotIn("HttpOnly", csrf_cookie)

    def test_refresh_exige_origen_y_csrf_y_rota_las_cookies(self):
        self.registrar_e_iniciar()
        refresh, csrf = self.cookies_actuales()

        estado, error = self.api.solicitar(
            "POST",
            "/auth/refresh",
            headers=self.cabeceras_csrf(refresh, csrf, "https://evil.example"),
        )
        self.assertEqual(estado, 403)
        self.assertEqual(error["error"]["code"], "INVALID_ORIGIN")

        estado, error = self.api.solicitar(
            "POST",
            "/auth/refresh",
            headers={
                **self.cabeceras_csrf(refresh, csrf),
                "X-CSRF-Token": "token-incorrecto",
            },
        )
        self.assertEqual(estado, 403)
        self.assertEqual(error["error"]["code"], "CSRF_VALIDATION_FAILED")

        estado, cuerpo = self.api.solicitar(
            "POST",
            "/auth/refresh",
            headers=self.cabeceras_csrf(refresh, csrf),
        )
        self.assertEqual(estado, 200)
        self.assertEqual(set(cuerpo), {"access_token", "token_type"})
        refresh_nuevo, csrf_nuevo = self.cookies_actuales()
        self.assertNotEqual(refresh_nuevo, refresh)
        self.assertNotEqual(csrf_nuevo, csrf)
        self.assertEqual(len(self.api.ultimo_set_cookie), 2)
        self.assertEqual(self.api.ultimo_headers["x-csrf-token"], csrf_nuevo)

    def test_logout_exige_csrf_borra_cookies_y_revoca_la_sesion(self):
        self.registrar_e_iniciar()
        refresh, csrf = self.cookies_actuales()

        self.assertEqual(
            self.api.solicitar(
                "POST",
                "/auth/logout",
                headers={
                    **self.cabeceras_csrf(refresh, csrf),
                    "X-CSRF-Token": "incorrecto",
                },
            )[0],
            403,
        )
        self.assertEqual(
            self.api.solicitar(
                "POST",
                "/auth/logout",
                headers=self.cabeceras_csrf(refresh, csrf),
            ),
            (204, None),
        )
        self.assertEqual(len(self.api.ultimo_set_cookie), 2)
        self.assertTrue(
            all("Max-Age=0" in cookie for cookie in self.api.ultimo_set_cookie)
        )

        self.assertIn("Path=/auth", self.api.ultimo_set_cookie[0])
        self.assertIn("Path=/;", self.api.ultimo_set_cookie[1])
        estado, error = self.api.solicitar(
            "POST",
            "/auth/refresh",
            headers=self.cabeceras_csrf(refresh, csrf),
        )
        self.assertEqual(estado, 401)
        self.assertEqual(error["error"]["code"], "INVALID_REFRESH_TOKEN")

    def test_cors_permite_solo_origenes_explicitos_con_credenciales(self):
        estado, _ = self.api.solicitar(
            "OPTIONS",
            "/auth/refresh",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": (
                    "content-type,x-csrf-token,x-session-transport"
                ),
            },
        )
        self.assertEqual(estado, 200)
        self.assertEqual(
            self.api.ultimo_headers["access-control-allow-origin"],
            "http://localhost:3000",
        )
        self.assertEqual(
            self.api.ultimo_headers["access-control-allow-credentials"], "true"
        )
        self.assertIn(
            "x-csrf-token",
            self.api.ultimo_headers["access-control-allow-headers"].lower(),
        )

        estado, _ = self.api.solicitar(
            "OPTIONS",
            "/auth/refresh",
            headers={
                "Origin": "https://evil.example",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertEqual(estado, 400)
        self.assertNotIn("access-control-allow-origin", self.api.ultimo_headers)


class TestLoginRechazadoSinSesion(unittest.TestCase):
    def test_origen_y_transporte_invalidos_no_crean_sesiones(self):
        from unittest.mock import Mock
        from fastapi import HTTPException, Response
        from starlette.requests import Request
        from proyectobackend.routers.auth import login
        from proyectobackend.schemas.autenticacion import UsuarioLogin

        datos = UsuarioLogin(email="prueba@example.com", password="clave-local-123456")
        servicio = Mock()
        for transporte, origen, esperado in (
            ("cookie", "https://evil.example", 403),
            ("cookie", None, 403),
            ("desconocido", "http://localhost:3000", 400),
        ):
            with self.subTest(transporte=transporte, origen=origen):
                headers = [(b"x-session-transport", transporte.encode())]
                if origen:
                    headers.append((b"origin", origen.encode()))
                request = Request({"type": "http", "headers": headers})
                with patch.dict(
                    os.environ, {"API_ALLOWED_ORIGINS": "http://localhost:3000"}
                ):
                    with self.assertRaises(HTTPException) as error:
                        login(datos, request, Response(), servicio)
                self.assertEqual(error.exception.status_code, esperado)
                servicio.iniciar_sesion.assert_not_called()
