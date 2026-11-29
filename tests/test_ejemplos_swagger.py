import unittest

from tests.soporte_api import ApiDePrueba


class TestEjemplosSwagger(unittest.TestCase):
    def test_recorrer_taller_con_los_ejemplos_publicados(self):
        api = ApiDePrueba()
        self.addCleanup(api.cerrar)
        api.iniciar()
        self.assertEqual(api.solicitar("GET", "/docs")[0], 200)
        status, spec = api.solicitar("GET", "/openapi.json")
        self.assertEqual(status, 200)
        schemas = spec["components"]["schemas"]
        paths = spec["paths"]
        referencias = {}
        recursos = []
        for base, clave_id in (
            ("/clientes", "cliente_id"),
            ("/vehiculos", "vehiculo_id"),
            ("/ordenes-trabajo", "orden_trabajo_id"),
            ("/reparaciones", "reparacion_id"),
        ):
            with self.subTest(recurso=base):
                coleccion = next(p for p in paths if p.rstrip("/") == base)
                detalle = next(p for p in paths if p.startswith(base + "/{"))

                def ejemplo(operacion):
                    esquema = operacion["requestBody"]["content"]["application/json"][
                        "schema"
                    ]
                    return schemas[esquema["$ref"].split("/")[-1]]["examples"][0].copy()

                datos = ejemplo(paths[coleccion]["post"])
                datos.update({k: v for k, v in referencias.items() if k in datos})
                status, creado = api.solicitar("POST", coleccion, datos)
                self.assertEqual(status, 201, creado)
                referencias[clave_id] = creado["id"]
                individual = base + "/" + str(creado["id"])
                self.assertEqual(api.solicitar("GET", coleccion)[0], 200)
                self.assertEqual(api.solicitar("GET", individual), (200, creado))
                cambios = ejemplo(paths[detalle]["patch"])
                self.assertEqual(api.solicitar("PATCH", individual, cambios)[0], 200)
                if "delete" in paths[detalle]:
                    recursos.append(individual)
        # La orden conserva el vehículo y, por extensión, su cliente.
        for ruta, esperado in zip(reversed(recursos), (204, 409, 409), strict=True):
            self.assertEqual(api.solicitar("DELETE", ruta)[0], esperado)
