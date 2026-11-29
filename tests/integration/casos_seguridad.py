"""Autenticación y refresh reales sobre el PostgreSQL del ejecutor aislado."""

from hashlib import sha256
import json
import secrets
import time
import unittest


class CasosSeguridad(unittest.TestCase):
    entorno = None

    def setUp(self):
        self.entorno.verificar_recursos(requeridos=True)
        self.datos = {
            "email": f"seguridad.{secrets.token_hex(8)}@example.com",
            "password": secrets.token_urlsafe(24),
        }

    def solicitar(self, metodo, ruta, datos=None, esperado=200, token=None):
        headers = {"Authorization": "Bearer " + token} if token else None
        estado, cuerpo = self.entorno.solicitar(metodo, ruta, datos, headers=headers)
        print(f"HTTP {metodo} {ruta}: {estado} (esperado {esperado})", flush=True)
        # Los diagnósticos no deben imprimir contraseñas ni tokens de respuesta.
        self.assertEqual(estado, esperado, msg=f"{metodo} {ruta}")
        return cuerpo

    def registrar(self):
        usuario = self.solicitar("POST", "/auth/registro", self.datos, esperado=201)
        self.assertEqual(set(usuario), {"id", "email", "rol", "activo"})
        self.assertGreater(usuario["id"], 0)
        self.assertEqual(usuario["email"], self.datos["email"])
        self.assertEqual(usuario["rol"], "operador")
        self.assertTrue(usuario["activo"])
        return usuario

    def comprobar_tokens(self, identidad):
        self.assertEqual(
            set(identidad), {"access_token", "refresh_token", "token_type"}
        )
        self.assertEqual(identidad["token_type"], "bearer")
        for campo in ("access_token", "refresh_token"):
            self.assertIsInstance(identidad[campo], str)
            self.assertTrue(identidad[campo])
        return identidad

    def login(self):
        return self.comprobar_tokens(self.solicitar("POST", "/auth/login", self.datos))

    def sesion(self, refresh):
        # Consultar con un proceso nuevo prueba persistencia fuera de la API.
        # Al contenedor solo se envía el hash; nunca el refresh en texto claro.
        hash_refresh = sha256(refresh.encode()).hexdigest()
        salida = self.entorno.python_contenedor(f"""
import json
from proyectobackend.database.session import engine
from proyectobackend.repositories.sesion_repository import SesionRepository
if engine.dialect.name != "postgresql":
    raise RuntimeError("Se requiere PostgreSQL")
sesion = SesionRepository().buscar_por_hash({hash_refresh!r})
if sesion is None:
    raise RuntimeError("Refresh no persistido")
print(json.dumps(dict(
    id=sesion.id, usuario_id=sesion.usuario_id, familia_id=sesion.familia_id,
    refresh_hash=sesion.refresh_hash, expira_en=sesion.expira_en.isoformat(),
    consumida=sesion.consumida_en is not None, revocada=sesion.revocada_en is not None,
)))
""")
        return json.loads(salida)

    def test_registro_login_identidad_y_hash_persistido(self):
        usuario = self.registrar()
        identidad = self.login()
        self.assertEqual(
            self.solicitar("GET", "/auth/me", token=identidad["access_token"]), usuario
        )
        self.entorno.python_contenedor(f"""
from unittest import TestCase
from proyectobackend.repositories.usuario_repository import UsuarioRepository
check = TestCase()
usuario = UsuarioRepository().buscar_por_id({usuario["id"]!r})
check.assertIsNotNone(usuario)
check.assertEqual(usuario.email, {self.datos["email"]!r})
check.assertTrue(usuario.password_hash.startswith("$argon2id$"))
""")
        sesion = self.sesion(identidad["refresh_token"])
        self.assertEqual(sesion["usuario_id"], usuario["id"])
        self.assertEqual(
            sesion["refresh_hash"],
            sha256(identidad["refresh_token"].encode()).hexdigest(),
        )
        self.assertFalse(sesion["consumida"])
        self.assertFalse(sesion["revocada"])

    def test_correo_usuario_normalizado_y_unico(self):
        usuario = self.registrar()
        error = self.solicitar(
            "POST",
            "/auth/registro",
            {**self.datos, "email": self.datos["email"].upper()},
            esperado=409,
        )
        self.assertEqual(error["error"]["code"], "USER_EMAIL_ALREADY_EXISTS")
        identidad = self.login()
        self.assertEqual(
            self.solicitar("GET", "/auth/me", token=identidad["access_token"]), usuario
        )

    def test_login_invalido_no_autentica_y_error_es_generico(self):
        self.registrar()
        error = self.solicitar(
            "POST",
            "/auth/login",
            {**self.datos, "password": "incorrecta"},
            esperado=401,
        )
        inexistente = self.solicitar(
            "POST",
            "/auth/login",
            {**self.datos, "email": "no-existe.pg@example.com"},
            esperado=401,
        )
        self.assertEqual(error, inexistente)
        self.assertEqual(error["error"]["code"], "INVALID_CREDENTIALS")
        self.assertNotIn("access_token", error)
        self.login()

    def test_bearer_obligatorio_y_permiso_de_operador(self):
        self.registrar()
        identidad = self.login()
        for ruta in (
            "/auth/me",
            "/clientes",
            "/vehiculos/",
            "/ordenes-trabajo",
            "/reparaciones/",
        ):
            with self.subTest(ruta=ruta):
                self.solicitar("GET", ruta, esperado=401)
                self.solicitar("GET", ruta, esperado=401, token="token-invalido")
                self.solicitar("GET", ruta, token=identidad["access_token"])
        for ruta in (
            "/clientes/2147483647",
            "/vehiculos/2147483647",
            "/reparaciones/2147483647",
        ):
            with self.subTest(ruta=ruta):
                self.solicitar(
                    "DELETE", ruta, esperado=403, token=identidad["access_token"]
                )

    def test_refresh_persistido_funciona_tras_reinicio(self):
        usuario = self.registrar()
        identidad = self.login()
        antes = self.sesion(identidad["refresh_token"])
        self.entorno.reiniciar()
        self.assertEqual(self.sesion(identidad["refresh_token"]), antes)
        nuevos = self.comprobar_tokens(
            self.solicitar(
                "POST",
                "/auth/refresh",
                {"refresh_token": identidad["refresh_token"]},
            )
        )
        self.assertEqual(
            self.solicitar("GET", "/auth/me", token=nuevos["access_token"]), usuario
        )
        self.assertTrue(self.sesion(identidad["refresh_token"])["consumida"])
        self.assertEqual(
            self.sesion(nuevos["refresh_token"])["familia_id"], antes["familia_id"]
        )

    def test_rotacion_rechaza_reuso_y_revoca_la_familia(self):
        usuario = self.registrar()
        identidad = self.login()
        anterior = {"refresh_token": identidad["refresh_token"]}
        nuevos = self.comprobar_tokens(
            self.solicitar("POST", "/auth/refresh", anterior)
        )
        self.assertTrue(nuevos["refresh_token"] != anterior["refresh_token"])
        self.assertEqual(
            self.solicitar("GET", "/auth/me", token=nuevos["access_token"]), usuario
        )
        vieja, nueva = (
            self.sesion(anterior["refresh_token"]),
            self.sesion(nuevos["refresh_token"]),
        )
        self.assertTrue(vieja["consumida"])
        self.assertFalse(nueva["consumida"])
        self.assertEqual(vieja["familia_id"], nueva["familia_id"])
        self.assertEqual(vieja["expira_en"], nueva["expira_en"])
        error = self.solicitar("POST", "/auth/refresh", anterior, esperado=401)
        self.assertEqual(error["error"]["code"], "INVALID_REFRESH_TOKEN")
        self.solicitar(
            "POST",
            "/auth/refresh",
            {"refresh_token": nuevos["refresh_token"]},
            esperado=401,
        )
        for refresh in (anterior["refresh_token"], nuevos["refresh_token"]):
            self.assertTrue(self.sesion(refresh)["revocada"])
        # La revocación debe seguir vigente al abrir otro proceso de API.
        self.entorno.reiniciar()
        self.solicitar(
            "POST",
            "/auth/refresh",
            {"refresh_token": nuevos["refresh_token"]},
            esperado=401,
        )

    def test_logout_revoca_refresh_y_es_idempotente(self):
        usuario = self.registrar()
        identidad = self.login()
        datos = {"refresh_token": identidad["refresh_token"]}
        for _ in range(2):
            self.assertIsNone(
                self.solicitar("POST", "/auth/logout", datos, esperado=204)
            )
        self.solicitar("POST", "/auth/refresh", datos, esperado=401)
        self.assertTrue(self.sesion(identidad["refresh_token"])["revocada"])
        self.assertEqual(
            self.solicitar("GET", "/auth/me", token=identidad["access_token"]), usuario
        )

    def test_recuperacion_password_de_un_solo_uso(self):
        usuario = self.registrar()
        identidad = self.login()
        email = self.datos["email"]
        desconocida = self.solicitar(
            "POST",
            "/auth/recuperacion",
            {"email": f"{secrets.token_hex(16)}@example.com"},
            esperado=202,
        )
        self.assertEqual(
            self.solicitar(
                "POST", "/auth/recuperacion", {"email": email}, esperado=202
            ),
            desconocida,
        )
        buzon = self.entorno.url_mailpit
        self.assertIsNotNone(buzon)
        recibidos = []
        limite = time.monotonic() + 15
        while time.monotonic() < limite:
            with self.entorno.http.open(
                buzon + "/api/v1/messages", timeout=4
            ) as respuesta:
                recibidos = [
                    m
                    for m in json.load(respuesta)["messages"]
                    if any(d["Address"] == email for d in m["To"])
                ]
            if recibidos:
                break
            time.sleep(0.2)
        self.assertEqual(len(recibidos), 1)
        with self.entorno.http.open(
            buzon + "/api/v1/message/" + recibidos[0]["ID"], timeout=4
        ) as respuesta:
            texto = json.load(respuesta)["Text"]
        self.assertTrue("http://localhost:8000/docs" in texto)
        token = texto.strip().splitlines()[-1]
        self.assertTrue(bool(token))
        self.entorno.reiniciar()
        nueva_password = secrets.token_urlsafe(24)
        datos = {"token": token, "password": nueva_password}
        self.solicitar("POST", "/auth/restablecer", datos, esperado=204)
        error = self.solicitar("POST", "/auth/restablecer", datos, esperado=400)
        self.assertEqual(error["error"]["code"], "INVALID_RESET_TOKEN")
        self.solicitar("POST", "/auth/login", self.datos, esperado=401)
        self.solicitar("GET", "/auth/me", esperado=401, token=identidad["access_token"])
        self.solicitar(
            "POST",
            "/auth/refresh",
            {"refresh_token": identidad["refresh_token"]},
            esperado=401,
        )
        self.assertTrue(self.sesion(identidad["refresh_token"])["revocada"])
        self.datos["password"] = nueva_password
        nuevos = self.login()
        self.assertEqual(
            self.solicitar("GET", "/auth/me", token=nuevos["access_token"]), usuario
        )
