import unittest

from tests.soporte_api import ApiDePrueba


class TestValidacionCorreoCostos(unittest.TestCase):
    def setUp(self) -> None:
        self.api = ApiDePrueba()
        self.addCleanup(self.api.cerrar)
        self.api.iniciar()

    def _crear(self, ruta: str, datos: dict) -> dict:
        estado, cuerpo = self.api.solicitar("POST", ruta, datos)
        self.assertEqual(estado, 201, msg=cuerpo)
        return cuerpo

    def _cliente(self, email: str = "ana.validacion@example.com") -> dict:
        return self._crear(
            "/clientes",
            {
                "nombre": "Ana",
                "apellido": "Pruebas",
                "telefono": "912345678",
                "email": email,
                "direccion": "Calle QA 123",
            },
        )

    def _reparacion(self) -> dict:
        cliente = self._cliente()
        vehiculo = self._crear(
            "/vehiculos/",
            {
                "patente": "QA0001",
                "marca": "Toyota",
                "modelo": "Yaris",
                "anio": 2020,
                "kilometraje": 120000,
                "cliente_id": cliente["id"],
            },
        )
        orden = self._crear(
            "/ordenes-trabajo",
            {
                "vehiculo_id": vehiculo["id"],
                "fecha_ingreso": "2024-01-10",
                "descripcion_problema": "Revisar los frenos",
                "estado": "pendiente",
                "kilometraje_ingreso": 120000,
            },
        )
        return self._crear(
            "/reparaciones/",
            {
                "orden_trabajo_id": orden["id"],
                "descripcion": "Cambio de pastillas",
                "tipo": "mantencion",
                "costo": 45000.0,
                "fecha": "2024-01-11",
            },
        )

    def _assert_validation_error(self, response) -> None:
        estado, cuerpo = response
        self.assertEqual(estado, 422, msg=cuerpo)
        self.assertEqual(cuerpo["error"]["code"], "VALIDATION_ERROR")
        self.assertTrue(cuerpo["error"]["details"])

    @staticmethod
    def _email_longitud(longitud: int) -> str:
        sufijo = "@example.com"
        return "a" * (longitud - len(sufijo)) + sufijo

    def test_email_de_256_caracteres_se_rechaza_en_post(self) -> None:
        self._assert_validation_error(
            self.api.solicitar(
                "POST",
                "/clientes",
                {**self._datos_cliente(), "email": self._email_longitud(256)},
            )
        )
        estado, listado = self.api.solicitar("GET", "/clientes")
        self.assertEqual(estado, 200)
        self.assertEqual(listado["total"], 0)

    def test_email_de_256_caracteres_se_rechaza_en_patch_sin_cambiar_cliente(self):
        cliente = self._cliente()
        self._assert_validation_error(
            self.api.solicitar(
                "PATCH",
                f"/clientes/{cliente['id']}",
                {"email": self._email_longitud(256)},
            )
        )
        estado, actual = self.api.solicitar("GET", f"/clientes/{cliente['id']}")
        self.assertEqual(estado, 200)
        self.assertEqual(actual["email"], cliente["email"])

    def test_email_de_255_caracteres_se_acepta_en_post_y_patch(self):
        email_post = self._email_longitud(255)
        cliente = self._cliente(email_post)
        self.assertEqual(cliente["email"], email_post)

        email_patch = "b" * (255 - len("@example.org")) + "@example.org"
        estado, actual = self.api.solicitar(
            "PATCH", f"/clientes/{cliente['id']}", {"email": email_patch}
        )
        self.assertEqual(estado, 200, msg=actual)
        self.assertEqual(actual["email"], email_patch)

    def test_costos_infinity_y_negativo_se_rechazan_en_post_y_patch(self):
        for costo in (float("inf"), -1):
            with self.subTest(costo=costo):
                base = {
                    "orden_trabajo_id": 999,
                    "descripcion": "Cambio de pastillas",
                    "tipo": "mantencion",
                    "costo": costo,
                    "fecha": "2024-01-11",
                }
                solicitud = self.api.solicitar("POST", "/reparaciones/", base)
                self._assert_validation_error(solicitud)

        reparacion = self._reparacion()
        for costo in (float("inf"), -1):
            with self.subTest(patch_costo=costo):
                self._assert_validation_error(
                    self.api.solicitar(
                        "PATCH",
                        f"/reparaciones/{reparacion['id']}",
                        {"costo": costo},
                    )
                )
                estado, actual = self.api.solicitar(
                    "GET", f"/reparaciones/{reparacion['id']}"
                )
                self.assertEqual(estado, 200)
                self.assertEqual(actual["costo"], reparacion["costo"])

    def test_costo_cero_y_finito_positivo_se_aceptan_en_post_y_patch(self):
        cliente = self._cliente()
        vehiculo = self._crear(
            "/vehiculos/",
            {
                "patente": "QA0001",
                "marca": "Toyota",
                "modelo": "Yaris",
                "anio": 2020,
                "kilometraje": 120000,
                "cliente_id": cliente["id"],
            },
        )
        orden = self._crear(
            "/ordenes-trabajo",
            {
                "vehiculo_id": vehiculo["id"],
                "fecha_ingreso": "2024-01-10",
                "descripcion_problema": "Revisar los frenos",
                "estado": "pendiente",
                "kilometraje_ingreso": 120000,
            },
        )
        reparacion = self._crear(
            "/reparaciones/",
            {
                "orden_trabajo_id": orden["id"],
                "descripcion": "Revisión inicial",
                "tipo": "diagnostico",
                "costo": 0,
                "fecha": "2024-01-11",
            },
        )
        self.assertEqual(reparacion["costo"], 0)

        estado, actual = self.api.solicitar(
            "PATCH", f"/reparaciones/{reparacion['id']}", {"costo": 1250.5}
        )
        self.assertEqual(estado, 200, msg=actual)
        self.assertEqual(actual["costo"], 1250.5)

    @staticmethod
    def _datos_cliente() -> dict:
        return {
            "nombre": "Ana",
            "apellido": "Pruebas",
            "telefono": "912345678",
            "direccion": "Calle QA 123",
        }
