import unittest

from tests.soporte_api import ApiDePrueba


class TestPanelIntegrado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = ApiDePrueba(autenticar=False)
        cls.api.iniciar()

    @classmethod
    def tearDownClass(cls):
        cls.api.cerrar()

    def test_panel_y_assets_disponibles_sin_exponer_datos(self):
        estado, html = self.api.solicitar("GET", "/panel/")
        self.assertEqual(estado, 200)
        self.assertIn('id="login-form"', html)
        self.assertIn('id="workspace" hidden', html)
        for nombre, tipo in (("app.js", "javascript"), ("style.css", "text/css")):
            with self.subTest(asset=nombre):
                estado, contenido = self.api.solicitar("GET", "/panel/" + nombre)
                self.assertEqual(estado, 200)
                self.assertIn(tipo, self.api.ultimo_content_type)
                self.assertTrue(contenido)

    def test_datos_del_taller_requieren_identidad(self):
        for ruta in ("/clientes", "/vehiculos/", "/ordenes-trabajo", "/reparaciones/"):
            with self.subTest(ruta=ruta):
                estado, cuerpo = self.api.solicitar("GET", ruta)
                self.assertEqual(estado, 401)
                self.assertEqual(cuerpo["error"]["code"], "INVALID_ACCESS_TOKEN")

    def test_raiz_api_conserva_su_contrato(self):
        self.assertEqual(self.api.solicitar("GET", "/"),
                         (200, {"mensaje": "API Taller Mecánico funcionando"}))
