"""Casos cargados exclusivamente por ejecutar_postgresql.py, fuera de SQLite."""

import secrets
import unittest


class CasosPostgresql(unittest.TestCase):
    entorno = None

    @classmethod
    def setUpClass(cls):
        cls.entorno.verificar_recursos(requeridos=True)
        datos = {
            "email": "negocio.pg@example.com",
            "password": secrets.token_urlsafe(24),
        }
        estado, _ = cls.entorno.solicitar("POST", "/auth/registro", datos)
        if estado != 201:
            raise RuntimeError(
                f"Registro de operador de negocio: HTTP {estado}, esperado 201"
            )
        estado, identidad = cls.entorno.solicitar("POST", "/auth/login", datos)
        if estado != 200:
            raise RuntimeError(
                f"Login de operador de negocio: HTTP {estado}, esperado 200"
            )
        cls.headers = {"Authorization": "Bearer " + identidad["access_token"]}

    def setUp(self):
        self.entorno.verificar_recursos(requeridos=True)
        # Identidad estable y diferente para cada caso dentro del proyecto exclusivo.
        self.numero = (
            sorted(unittest.defaultTestLoader.getTestCaseNames(type(self))).index(
                self._testMethodName
            )
            + 1
        )

    def solicitar(self, metodo, ruta, datos=None, esperado=200):
        estado, cuerpo = self.entorno.solicitar(
            metodo, ruta, datos, headers=self.headers
        )
        print(f"HTTP {metodo} {ruta}: {estado} (esperado {esperado})", flush=True)
        self.assertEqual(estado, esperado, msg=cuerpo)
        return cuerpo

    def crear(self, ruta, datos):
        cuerpo = self.solicitar("POST", ruta, datos, esperado=201)
        self.assertIsInstance(cuerpo["id"], int)
        self.assertGreater(cuerpo["id"], 0)
        for campo, valor in datos.items():
            self.assertEqual(cuerpo[campo], valor)
        return cuerpo

    def cliente(self):
        return self.crear(
            "/clientes",
            {
                "nombre": "Marta",
                "apellido": "Torres",
                "telefono": "978901234",
                "email": f"postgresql.{self.numero}@example.com",
                "direccion": "Calle Integracion 303",
            },
        )

    def vehiculo(self, cliente):
        return self.crear(
            "/vehiculos/",
            {
                "patente": f"PG{self.numero:04d}",
                "marca": "Toyota",
                "modelo": "Yaris",
                "anio": 2020,
                "kilometraje": 120000,
                "cliente_id": cliente["id"],
            },
        )

    def cadena(self):
        cliente = self.cliente()
        vehiculo = self.vehiculo(cliente)
        orden = self.crear(
            "/ordenes-trabajo",
            {
                "vehiculo_id": vehiculo["id"],
                "fecha_ingreso": "2024-01-10",
                "descripcion_problema": "Revisar frenos del vehiculo",
                "estado": "pendiente",
                "kilometraje_ingreso": 120000,
            },
        )
        reparacion = self.crear(
            "/reparaciones/",
            {
                "orden_trabajo_id": orden["id"],
                "descripcion": "Cambio de pastillas de freno",
                "tipo": "mantencion",
                "costo": 45000.0,
                "fecha": "2024-01-11",
            },
        )
        return cliente, vehiculo, orden, reparacion

    def consultar_cadena(self, cadena):
        for ruta, registro in zip(
            ("/clientes", "/vehiculos", "/ordenes-trabajo", "/reparaciones"), cadena
        ):
            self.assertEqual(
                self.solicitar("GET", f"{ruta}/{registro['id']}"), registro
            )

    def test_cadena_http_y_relaciones(self):
        cliente, vehiculo, orden, reparacion = self.cadena()
        self.assertEqual(vehiculo["cliente_id"], cliente["id"])
        self.assertEqual(orden["vehiculo_id"], vehiculo["id"])
        self.assertEqual(reparacion["orden_trabajo_id"], orden["id"])
        self.consultar_cadena((cliente, vehiculo, orden, reparacion))

    def test_correo_duplicado_409(self):
        cliente = self.cliente()
        datos = {k: v for k, v in cliente.items() if k != "id"}
        error = self.solicitar("POST", "/clientes", datos, esperado=409)
        self.assertIsInstance(error["error"]["code"], str)
        self.assertEqual(self.solicitar("GET", f"/clientes/{cliente['id']}"), cliente)

    def test_patente_duplicada_409(self):
        vehiculo = self.vehiculo(self.cliente())
        datos = {k: v for k, v in vehiculo.items() if k != "id"}
        self.solicitar("POST", "/vehiculos/", datos, esperado=409)
        self.assertEqual(
            self.solicitar("GET", f"/vehiculos/{vehiculo['id']}"), vehiculo
        )

    def test_reparacion_orden_inexistente_404(self):
        inexistente = 2147483647
        self.solicitar("GET", f"/ordenes-trabajo/{inexistente}", esperado=404)
        error = self.solicitar(
            "POST",
            "/reparaciones/",
            {
                "orden_trabajo_id": inexistente,
                "descripcion": "Cambio de pastillas",
                "tipo": "mantencion",
                "costo": 45000.0,
                "fecha": "2024-01-11",
            },
            esperado=404,
        )
        self.assertEqual(error["error"]["code"], "WORK_ORDER_NOT_FOUND")

    def test_persistencia_tras_reinicio(self):
        cadena = self.cadena()
        self.entorno.reiniciar()
        self.consultar_cadena(cadena)

    def test_repositorios_lectura_de_relaciones(self):
        cadena = self.cadena()
        ids = [registro["id"] for registro in cadena]
        self.entorno.python_contenedor(f"""
from unittest import TestCase
from proyectobackend.repositories.cliente_repository import ClienteRepository
from proyectobackend.repositories.vehiculo_repository import VehiculoRepository
from proyectobackend.repositories.orden_trabajo_repositorio import OrdenTrabajoRepository
from proyectobackend.repositories.reparacion_repository import ReparacionRepository
from proyectobackend.database.session import engine
check = TestCase()
check.assertEqual(engine.dialect.name, "postgresql")
ids = {ids!r}
repos = [ClienteRepository(), VehiculoRepository(), OrdenTrabajoRepository(), ReparacionRepository()]
registros = [repo.buscar_por_id(id_) for repo, id_ in zip(repos, ids)]
check.assertTrue(all(registro is not None for registro in registros))
check.assertEqual([registro.id for registro in registros], ids)
check.assertEqual(registros[1].cliente_id, ids[0])
check.assertEqual(registros[2].vehiculo_id, ids[1])
check.assertEqual(registros[3].orden_trabajo_id, ids[2])
""")

    def test_repositorio_unicidad_y_recuperacion_tras_error(self):
        self.entorno.python_contenedor("""
from unittest import TestCase
from sqlalchemy.exc import IntegrityError
from proyectobackend.models import cliente, vehiculo, orden_trabajo, reparacion
from proyectobackend.domain.cliente import Cliente
from proyectobackend.repositories.cliente_repository import ClienteRepository
from proyectobackend.database.session import engine
check = TestCase()
check.assertEqual(engine.dialect.name, "postgresql")
repo = ClienteRepository()
datos = dict(id=0, nombre="Repo", apellido="Prueba", telefono="978901234",
             email="repositorio.pg@example.com", direccion="Calle Integracion 303")
creado = repo.crear(Cliente(**datos))
with check.assertRaises(IntegrityError):
    repo.crear(Cliente(**datos))
check.assertEqual(repo.buscar_por_email(datos["email"]).id, creado.id)
datos["email"] = "repositorio.pg.posterior@example.com"
posterior = repo.crear(Cliente(**datos))
check.assertNotEqual(posterior.id, creado.id)
check.assertEqual(repo.buscar_por_id(posterior.id).email, datos["email"])
""")

    def test_seeder_idempotente_con_relaciones(self):
        self.entorno.python_contenedor("""
from unittest import TestCase
from sqlalchemy import func, select
from scripts.seed_db import cargar_semillas, verificar
from proyectobackend.database.session import SessionLocal
from proyectobackend.models.cliente import ClienteModel
from proyectobackend.models.vehiculo import VehiculoModel
from proyectobackend.models.orden_trabajo import OrdenTrabajoModel
from proyectobackend.models.reparacion import ReparacionModel
modelos = [ClienteModel, VehiculoModel, OrdenTrabajoModel, ReparacionModel]
def conteos():
    with SessionLocal() as sesion:
        return [sesion.scalar(select(func.count()).select_from(modelo)) for modelo in modelos]
check = TestCase()
antes = conteos()
check.assertTrue(all(cantidad >= 2 for cantidad in antes))
check.assertEqual(cargar_semillas(), dict(clientes=0, vehiculos=0, ordenes_trabajo=0, reparaciones=0))
check.assertEqual(conteos(), antes)
verificar()
""")
