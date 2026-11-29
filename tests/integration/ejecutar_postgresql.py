"""Integración aislada; usa --solo-validar para no crear recursos."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener
import uuid

CARPETA = Path(__file__).resolve().parent
COMPOSE = CARPETA / "compose.postgresql.yaml"
URL_ESPERADA = (
    "postgresql+psycopg://integracion:clave_solo_pruebas@db:5432/taller_integracion"
)


class EntornoPostgresql:
    def __init__(self, sudo=False):
        self.proyecto = f"taller-integracion-{uuid.uuid4().hex}"
        self.archivo = COMPOSE
        self.docker = (
            [
                "sudo",
                "-n",
                "--preserve-env=INTEGRACION_JWT_SECRET,INTEGRACION_RESET_SECRET",
            ]
            if sudo
            else []
        ) + ["docker"]
        self.entorno = {
            k: v for k, v in os.environ.items() if not k.startswith("COMPOSE_")
        }
        self.entorno["INTEGRACION_JWT_SECRET"] = secrets.token_urlsafe(48)
        self.entorno["INTEGRACION_RESET_SECRET"] = secrets.token_urlsafe(48)
        self.http = build_opener(ProxyHandler({}))
        self.url = None
        self.url_mailpit = None

    def ejecutar(self, *args, timeout=180):
        resultado = subprocess.run(
            [*self.docker, *args],
            env=self.entorno,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
        if resultado.returncode:
            detalle = resultado.stderr.replace(URL_ESPERADA, "[URL de pruebas]")
            for clave in ("INTEGRACION_JWT_SECRET", "INTEGRACION_RESET_SECRET"):
                detalle = detalle.replace(self.entorno[clave], "[secreto de prueba]")
            raise RuntimeError(
                f"Docker falló ({resultado.returncode}): {detalle[-4000:]}"
            )
        return resultado.stdout

    def compose(self, *args, timeout=180):
        return self.ejecutar(
            "compose",
            "-p",
            self.proyecto,
            "-f",
            str(self.archivo),
            *args,
            timeout=timeout,
        )

    def configuracion(self):
        config = json.loads(self.compose("config", "--format", "json"))
        servicios = config["services"]
        exigir(config.get("name") == self.proyecto, "Proyecto inesperado")
        exigir(set(servicios) == {"db", "backend", "mailpit"}, "Servicios inesperados")
        db, backend = servicios["db"], servicios["backend"]
        mailpit = servicios["mailpit"]
        exigir(
            backend["environment"].get("RESET_JWT_SECRET")
            == self.entorno["INTEGRACION_RESET_SECRET"]
            != self.entorno["INTEGRACION_JWT_SECRET"],
            "Secreto de recuperación incorrecto",
        )
        for clave, valor in {
            "RESET_SMTP_HOST": "mailpit",
            "RESET_SMTP_PORT": "1025",
            "RESET_SMTP_TLS": "false",
            "RESET_PUBLIC_URL": "http://localhost:8000",
        }.items():
            exigir(backend["environment"].get(clave) == valor, "Correo no aislado")
        exigir(
            not backend["environment"].get("RESET_SMTP_USER")
            and not backend["environment"].get("RESET_SMTP_PASSWORD"),
            "Credenciales SMTP inesperadas",
        )
        puertos_mail = mailpit.get("ports", [])
        exigir(
            len(puertos_mail) == 1
            and puertos_mail[0].get("host_ip") == "127.0.0.1"
            and puertos_mail[0].get("target") == 8025
            and puertos_mail[0].get("published") in (None, "", "0", 0)
            and not mailpit.get("volumes")
            and mailpit.get("image", "").startswith("axllent/mailpit:"),
            "Mailpit no aislado",
        )
        for clave, valor in {
            "POSTGRES_USER": "integracion",
            "POSTGRES_PASSWORD": "clave_solo_pruebas",
            "POSTGRES_DB": "taller_integracion",
        }.items():
            exigir(
                db["environment"].get(clave) == valor, f"Destino incorrecto: {clave}"
            )
        exigir(
            backend["environment"].get("DATABASE_URL") == URL_ESPERADA,
            "URL del backend incorrecta",
        )
        exigir(
            backend["environment"].get("JWT_SECRET_KEY")
            == self.entorno["INTEGRACION_JWT_SECRET"],
            "Secreto JWT ajeno a la prueba",
        )
        exigir(
            not backend["environment"].get("ADMIN_EMAIL")
            and not backend["environment"].get("ADMIN_PASSWORD"),
            "La prueba no debe importar el administrador del taller",
        )
        exigir(not db.get("ports"), "PostgreSQL no debe publicarse en el host")
        puertos = backend.get("ports", [])
        exigir(
            len(puertos) == 1
            and puertos[0].get("host_ip") == "127.0.0.1"
            and puertos[0]["target"] == 8000
            and puertos[0].get("published") in (None, "", "0", 0),
            "El backend necesita un puerto local dinámico",
        )
        volumenes = config.get("volumes", {})
        exigir(set(volumenes) == {"datos_prueba"}, "Volúmenes inesperados")
        volumen = volumenes["datos_prueba"]
        exigir(
            not volumen.get("external")
            and not volumen.get("driver_opts")
            and volumen.get("name") == f"{self.proyecto}_datos_prueba",
            "Volumen ajeno al proyecto",
        )
        montajes = db.get("volumes", [])
        exigir(
            len(montajes) == 1
            and montajes[0]["type"] == "volume"
            and montajes[0]["source"] == "datos_prueba"
            and montajes[0]["target"] == "/var/lib/postgresql/data",
            "Montaje de PostgreSQL inesperado",
        )
        exigir(
            not backend.get("volumes"), "El backend no debe montar archivos del host"
        )
        for servicio in servicios.values():
            exigir(
                not servicio.get("container_name")
                and not servicio.get("network_mode")
                and not servicio.get("privileged"),
                "Servicio no aislado",
            )
        redes = config.get("networks", {})
        exigir(
            set(redes) == {"default"}
            and not redes["default"].get("external")
            and redes["default"]["name"] == f"{self.proyecto}_default",
            "Red ajena al proyecto",
        )
        return config

    def fijar_motor_local(self):
        host = self.entorno.get("DOCKER_HOST")
        if not host:
            contexto = self.ejecutar("context", "show").strip()
            datos = json.loads(self.ejecutar("context", "inspect", contexto))[0]
            host = datos["Endpoints"]["docker"]["Host"]
        exigir(
            host.startswith("unix://") or host.startswith("npipe://"),
            "La prueba requiere un motor Docker local",
        )
        self.docker += ["--host", host]
        self.entorno.pop("DOCKER_CONTEXT", None)
        self.ejecutar("info", "--format", "{{.ServerVersion}}")

    def recursos(self):
        filtro = f"label=com.docker.compose.project={self.proyecto}"
        return {
            "container": self.ejecutar("ps", "-aq", "--filter", filtro).split(),
            "volume": self.ejecutar("volume", "ls", "-q", "--filter", filtro).split(),
            "network": self.ejecutar("network", "ls", "-q", "--filter", filtro).split(),
        }

    def verificar_recursos(self, requeridos=False):
        self.configuracion()
        recursos = self.recursos()
        servicios = set()
        for tipo, ids in recursos.items():
            for identificador in ids:
                datos = json.loads(self.ejecutar(tipo, "inspect", identificador))[0]
                etiquetas = (
                    datos["Config"].get("Labels")
                    if tipo == "container"
                    else datos.get("Labels")
                ) or {}
                exigir(
                    etiquetas.get("com.docker.compose.project") == self.proyecto,
                    "Recurso ajeno al proyecto",
                )
                if tipo == "container":
                    servicio = etiquetas.get("com.docker.compose.service")
                    exigir(
                        servicio in {"db", "backend", "mailpit"},
                        "Contenedor inesperado",
                    )
                    servicios.add(servicio)
                    exigir(
                        etiquetas.get("com.docker.compose.project.config_files")
                        == str(self.archivo),
                        "Archivo Compose inesperado",
                    )
                    if servicio == "mailpit":
                        exigir(not datos.get("Mounts"), "Montajes Mailpit inesperados")
                        publicados = datos["HostConfig"].get("PortBindings") or {}
                        exigir(
                            set(publicados) == {"8025/tcp"}
                            and all(
                                p.get("HostIp") == "127.0.0.1"
                                for p in publicados["8025/tcp"]
                            ),
                            "Puerto real Mailpit incorrecto",
                        )
                    if servicio == "db":
                        montajes = datos["Mounts"]
                        exigir(
                            len(montajes) == 1
                            and montajes[0].get("Name")
                            == f"{self.proyecto}_datos_prueba",
                            "Volumen real incorrecto",
                        )
                elif tipo == "volume":
                    exigir(
                        datos["Name"] == f"{self.proyecto}_datos_prueba",
                        "Volumen inesperado",
                    )
                else:
                    exigir(
                        datos["Name"] == f"{self.proyecto}_default", "Red inesperada"
                    )
        if requeridos:
            exigir(
                "db" in servicios and recursos["volume"], "Falta PostgreSQL de pruebas"
            )
            identidad = self.compose(
                "exec",
                "-T",
                "db",
                "psql",
                "-U",
                "integracion",
                "-d",
                "taller_integracion",
                "-Atc",
                "SELECT current_database(), current_user",
            ).strip()
            exigir(
                identidad == "taller_integracion|integracion",
                "Identidad SQL incorrecta",
            )

    def python_contenedor(self, codigo):
        return self.compose(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "backend",
            "uv",
            "run",
            "--no-sync",
            "python",
            "-B",
            "-c",
            codigo,
        )

    def preparar(self):
        self.compose("up", "-d", "--wait", "--wait-timeout", "90", "db", "mailpit")
        self.esperar_mailpit()
        self.verificar_recursos(requeridos=True)
        print("PostgreSQL saludable; destino verificado.", flush=True)
        self.compose("build", "backend", timeout=900)
        salida = self.compose(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "backend",
            "uv",
            "run",
            "--no-sync",
            "alembic",
            "upgrade",
            "head",
        )
        print(salida, end="")
        self.python_contenedor("""
from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.runtime.migration import MigrationContext
from proyectobackend.database.session import engine
if engine.dialect.name != "postgresql":
    raise RuntimeError("Se requiere PostgreSQL")
with engine.connect() as conexion:
    actual = set(MigrationContext.configure(conexion).get_current_heads())
esperado = set(ScriptDirectory.from_config(Config("alembic.ini")).get_heads())
if not esperado or actual != esperado:
    raise RuntimeError("Migraciones incompletas")
""")
        # Antes del seeder/arranque: create_all no debe ocultar tablas sin migrar.
        print(
            self.compose(
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "backend",
                "uv",
                "run",
                "--no-sync",
                "alembic",
                "check",
            ),
            end="",
        )
        print(
            self.compose(
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "backend",
                "uv",
                "run",
                "--no-sync",
                "python",
                "-B",
                "scripts/seed_db.py",
            ),
            end="",
        )
        self.compose("up", "-d", "--no-deps", "backend")
        self.esperar_api()
        self.verificar_recursos(requeridos=True)
        exigir(bool(self.compose("ps", "-q", "mailpit").strip()), "Falta Mailpit")

    def solicitar(self, metodo, ruta, datos=None, headers=None):
        contenido = None if datos is None else json.dumps(datos).encode()
        peticion = Request(
            self.url + ruta,
            data=contenido,
            method=metodo,
            headers={"Content-Type": "application/json", **(headers or {})},
        )
        try:
            respuesta = self.http.open(peticion, timeout=5)
        except HTTPError as error:
            respuesta = error
        with respuesta:
            cuerpo = respuesta.read()
            return respuesta.code, json.loads(cuerpo) if cuerpo else None

    def esperar_mailpit(self):
        direccion = self.compose("port", "mailpit", "8025").strip()
        exigir(direccion.startswith("127.0.0.1:"), "Puerto Mailpit no local")
        self.url_mailpit = f"http://{direccion}"
        limite = time.monotonic() + 60
        while time.monotonic() < limite:
            try:
                with self.http.open(
                    self.url_mailpit + "/api/v1/messages", timeout=4
                ) as respuesta:
                    if respuesta.code == 200:
                        return
            except (OSError, ValueError):
                pass
            time.sleep(0.25)
        raise RuntimeError("Mailpit no disponible")

    def esperar_api(self):
        direccion = self.compose("port", "backend", "8000").strip()
        exigir(direccion.startswith("127.0.0.1:"), "Puerto publicado no local")
        self.url = f"http://{direccion}"
        limite = time.monotonic() + 60
        while time.monotonic() < limite:
            try:
                if self.solicitar("GET", "/") == (
                    200,
                    {"mensaje": "API Taller Mecánico funcionando"},
                ):
                    return
            except (OSError, ValueError):
                pass
            time.sleep(0.25)
        raise RuntimeError("El backend no quedó disponible")

    def reiniciar(self):
        self.verificar_recursos(requeridos=True)
        antes = self.compose("ps", "-q", "backend").strip()
        inicio = self.ejecutar("inspect", "--format", "{{.State.StartedAt}}", antes)
        self.compose("restart", "backend")
        self.esperar_api()
        despues = self.ejecutar("inspect", "--format", "{{.State.StartedAt}}", antes)
        exigir(inicio != despues, "No se confirmó el reinicio del backend")

    def limpiar(self):
        self.verificar_recursos()
        self.compose("down", "--volumes", "--timeout", "10")
        exigir(not any(self.recursos().values()), "Quedaron recursos de prueba")
        print(
            "Limpieza verificada: sin contenedores, red ni volumen de la prueba.",
            flush=True,
        )


def exigir(condicion, mensaje):
    if not condicion:
        raise RuntimeError(mensaje)


def interrumpir(signum, frame):
    raise KeyboardInterrupt


def resumir_resultado(resultado, nombre):
    """No considerar completa una ejecución vacía o con casos omitidos."""
    omitidas = len(resultado.skipped)
    fallidas = len(resultado.failures)
    errores = len(resultado.errors)
    inesperadas = len(resultado.unexpectedSuccesses)
    esperadas = len(resultado.expectedFailures)
    # failures/errors pueden contener varios subtests de un mismo caso.
    no_aprobadas = {
        getattr(prueba, "test_case", prueba).id()
        for registros in (
            resultado.failures,
            resultado.errors,
            resultado.skipped,
            resultado.expectedFailures,
        )
        for prueba, _ in registros
    }
    no_aprobadas.update(prueba.id() for prueba in resultado.unexpectedSuccesses)
    aprobadas = max(0, resultado.testsRun - len(no_aprobadas))
    print(
        f"{nombre}: {resultado.testsRun} ejecutadas, {aprobadas} aprobadas, "
        f"{fallidas} fallidas, {errores} errores, {omitidas} omitidas, "
        f"{esperadas} fallos esperados, {inesperadas} éxitos inesperados.",
        flush=True,
    )
    return (
        resultado.testsRun > 0
        and resultado.wasSuccessful()
        and not omitidas
        and not esperadas
    )


def ejecutar_casos(entorno, archivo, clase, nombre):
    spec = importlib.util.spec_from_file_location(archivo, CARPETA / f"{archivo}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    casos = getattr(modulo, clase)
    casos.entorno = entorno
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(casos)
    resultado = unittest.TextTestRunner(verbosity=2).run(suite)
    return resumir_resultado(resultado, nombre)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sudo", action="store_true", help="Usar sudo -n solo para Docker"
    )
    parser.add_argument("--solo-validar", action="store_true", help="No crea recursos")
    alcance = parser.add_mutually_exclusive_group()
    alcance.add_argument(
        "--solo-negocio",
        action="store_true",
        help="Ejecutar solo los ocho casos de negocio autenticados",
    )
    alcance.add_argument(
        "--solo-disponibles",
        action="store_true",
        help="Ejecutar negocio, autenticación, refresh y recuperación",
    )
    args = parser.parse_args()
    entorno = EntornoPostgresql(args.sudo)
    codigo = 1
    creado = False
    signal.signal(signal.SIGTERM, interrumpir)
    with tempfile.TemporaryDirectory(prefix="taller-integracion-") as temporal:
        try:
            config = entorno.configuracion()
            print(f"Configuración validada. Proyecto: {entorno.proyecto}", flush=True)
            if args.solo_validar:
                print(
                    "Solo validación: no se crearon recursos ni se ejecutaron pruebas HTTP."
                )
                return 0
            # Congelar rutas y configuración: la limpieza usa exactamente el mismo archivo.
            entorno.archivo = Path(temporal) / "compose.json"
            entorno.archivo.write_text(json.dumps(config), encoding="utf-8")
            entorno.configuracion()
            entorno.fijar_motor_local()
            exigir(
                not any(entorno.recursos().values()), "El proyecto ya tiene recursos"
            )
            creado = True
            entorno.preparar()
            negocio = ejecutar_casos(
                entorno, "casos_postgresql", "CasosPostgresql", "Negocio"
            )
            codigo = 0 if negocio else 1

            if not args.solo_negocio:
                seguridad = ejecutar_casos(
                    entorno, "casos_seguridad", "CasosSeguridad", "Seguridad"
                )

                codigo = 0 if negocio and seguridad else 1

                if negocio and seguridad:
                    print(
                        "Integración PostgreSQL aprobada: "
                        "negocio, autenticación, refresh "
                        "y recuperación de un solo uso."
                    )

        except KeyboardInterrupt:
            print(
                "Prueba interrumpida; se intentará limpiar.",
                file=sys.stderr,
            )
            codigo = 130

        except (
            RuntimeError,
            OSError,
            ValueError,
            KeyError,
            TypeError,
            subprocess.TimeoutExpired,
        ) as error:
            print(f"ERROR: {error}", file=sys.stderr)
            codigo = 1

        finally:
            if creado:
                try:
                    entorno.limpiar()
                except (Exception, KeyboardInterrupt) as error:
                    print(
                        f"ERROR de limpieza en {entorno.proyecto}: {error}",
                        file=sys.stderr,
                    )
                    codigo = 1

    return codigo


if __name__ == "__main__":
    sys.exit(main())
