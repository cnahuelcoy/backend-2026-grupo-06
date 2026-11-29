import json
import secrets
import unittest

from tests.soporte_api import ApiDePrueba


class TestErroresAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = ApiDePrueba()
        cls.addClassCleanup(cls.api.cerrar)
        cls.api.iniciar()

    def assert_error(self, response, status_code: int, code: str) -> dict:
        estado, cuerpo = response
        self.assertEqual(estado, status_code, msg=cuerpo)
        self.assertEqual(set(cuerpo), {"error"})
        self.assertEqual(set(cuerpo["error"]), {"code", "message", "details"})
        self.assertEqual(cuerpo["error"]["code"], code)
        self.assertTrue(cuerpo["error"]["message"])
        self.assertIsInstance(cuerpo["error"]["details"], list)
        return cuerpo["error"]

    @staticmethod
    def cliente(email: str) -> dict:
        return {
            "nombre": "Ana",
            "apellido": "Pruebas",
            "telefono": "912345678",
            "email": email,
            "direccion": "Calle QA 123",
        }

    def test_404_409_y_422_comparten_el_mismo_envelope(self):
        inexistente = self.assert_error(
            self.api.solicitar("GET", "/clientes/999999"),
            404,
            "CLIENT_NOT_FOUND",
        )

        datos = self.cliente(f"{secrets.token_hex(8)}@example.com")
        creado_estado, creado = self.api.solicitar("POST", "/clientes", datos)
        self.assertEqual(creado_estado, 201, msg=creado)
        conflicto = self.assert_error(
            self.api.solicitar("POST", "/clientes", datos),
            409,
            "CLIENT_EMAIL_ALREADY_EXISTS",
        )

        entrada_invalida = self.cliente("correo-invalido")
        validacion = self.assert_error(
            self.api.solicitar("POST", "/clientes", entrada_invalida),
            422,
            "VALIDATION_ERROR",
        )
        self.assertTrue(
            any(
                detalle.get("loc") == ["body", "email"]
                for detalle in validacion["details"]
            )
        )
        self.assertNotIn("input", json.dumps(validacion))
        self.assertNotIn("correo-invalido", json.dumps(validacion))
        self.assertEqual(inexistente["details"], [])
        self.assertEqual(conflicto["details"], [])

    def test_404_generico_y_errores_de_auth_y_permisos_usam_el_envelope(self):
        self.assert_error(
            self.api.solicitar("GET", "/ruta-inexistente"), 404, "NOT_FOUND"
        )
        self.assert_error(
            self.api.solicitar(
                "GET", "/clientes/1", headers={"Authorization": "Bearer inválido"}
            ),
            401,
            "INVALID_ACCESS_TOKEN",
        )

        password = secrets.token_urlsafe(24)
        credenciales = {"email": "nadie@example.com", "password": password}
        login = self.assert_error(
            self.api.solicitar("POST", "/auth/login", credenciales),
            401,
            "INVALID_CREDENTIALS",
        )
        self.assertNotIn(password, json.dumps(login))

        email = f"{secrets.token_hex(8)}@example.com"
        alta = self.api.solicitar(
            "POST",
            "/auth/registro",
            {"email": email, "password": password},
        )
        self.assertEqual(alta[0], 201, msg=alta[1])
        estado, identidad = self.api.solicitar(
            "POST", "/auth/login", {"email": email, "password": password}
        )
        self.assertEqual(estado, 200, msg=identidad)
        self.assert_error(
            self.api.solicitar(
                "DELETE",
                "/clientes/1",
                headers={"Authorization": "Bearer " + identidad["access_token"]},
            ),
            403,
            "FORBIDDEN",
        )
