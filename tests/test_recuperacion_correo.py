"""Flujo HTTP completo con un buzón Mailpit aislado en localhost."""

import json
import os
import secrets
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from urllib.request import urlopen
from uuid import uuid4

from tests.soporte_api import ApiDePrueba


@unittest.skipUnless(os.getenv("MAILPIT_HTTP_PORT"), "Requiere Mailpit local")
class RecuperacionPorCorreo(unittest.TestCase):
    def test_cambio_unico_revoca_sesiones_y_exige_login(self):
        buzon = "http://127.0.0.1:" + str(int(os.environ["MAILPIT_HTTP_PORT"]))
        email = f"{uuid4().hex}@example.test"
        api = ApiDePrueba(autenticar=False)
        self.addCleanup(api.cerrar)
        with patch.dict(
            os.environ,
            {
                "RESET_PUBLIC_URL": "http://localhost:8000",
                "RESET_SMTP_HOST": "127.0.0.1",
                "RESET_SMTP_TLS": "false",
                "RESET_JWT_SECRET": secrets.token_urlsafe(48),
            },
        ):
            api.iniciar()

        def post(ruta, datos):
            return api.solicitar("POST", "/auth/" + ruta, datos)

        cuenta = {"email": email, "password": secrets.token_urlsafe(24)}
        self.assertEqual(post("registro", cuenta)[0], 201)
        estado, sesion = post("login", cuenta)
        self.assertEqual(estado, 200)
        desconocida = post("recuperacion", {"email": "inexistente@example.test"})
        self.assertEqual(desconocida[0], 202)
        self.assertEqual(post("recuperacion", {"email": email}), desconocida)

        def mensajes():
            with urlopen(buzon + "/api/v1/messages", timeout=4) as respuesta:
                return [
                    m
                    for m in json.load(respuesta)["messages"]
                    if any(d["Address"] == email for d in m["To"])
                ]

        for _ in range(50):
            recibidos = mensajes()
            if recibidos:
                break
            time.sleep(0.1)
        self.assertEqual(len(recibidos), 1)
        with urlopen(
            buzon + "/api/v1/message/" + recibidos[0]["ID"], timeout=4
        ) as respuesta:
            texto = json.load(respuesta)["Text"]
            self.assertIn("http://localhost:8000/docs", texto)
            token = texto.strip().splitlines()[-1]
        self.assertEqual(post("recuperacion", {"email": email}), desconocida)
        nueva = {"token": token, "password": secrets.token_urlsafe(24)}
        self.assertEqual(post("restablecer", dict(nueva, password="corta"))[0], 422)
        with ThreadPoolExecutor(max_workers=2) as pool:
            estados = list(pool.map(lambda _: post("restablecer", nueva)[0], range(2)))
        self.assertEqual(sorted(estados), [204, 400])
        self.assertEqual(len(mensajes()), 1)
        self.assertEqual(
            post("refresh", {"refresh_token": sesion["refresh_token"]})[0], 401
        )
        self.assertEqual(
            api.solicitar(
                "GET",
                "/auth/me",
                headers={"Authorization": "Bearer " + sesion["access_token"]},
            )[0],
            401,
        )
        self.assertEqual(post("login", cuenta)[0], 401)
        self.assertEqual(
            post("login", dict(cuenta, password=nueva["password"]))[0], 200
        )
