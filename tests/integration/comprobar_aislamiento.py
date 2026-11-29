"""Verificaciones del ejecutor sin iniciar contenedores ni conectarse a una BD."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
import unittest
from unittest.mock import patch

import ejecutar_postgresql as ejecutor


class Aislamiento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entorno = ejecutor.EntornoPostgresql()
        cls.config = cls.entorno.configuracion()

    def rechazar(self, config):
        with patch.object(self.entorno, "compose", return_value=json.dumps(config)):
            with self.assertRaises(RuntimeError):
                self.entorno.configuracion()

    def test_rechaza_base_ajena(self):
        config = deepcopy(self.config)
        config["services"]["backend"]["environment"]["DATABASE_URL"] = (
            "sqlite:///otra.db"
        )
        self.rechazar(config)

    def test_rechaza_volumen_externo(self):
        config = deepcopy(self.config)
        config["volumes"]["datos_prueba"]["external"] = True
        self.rechazar(config)

    def test_rechaza_montaje_del_host(self):
        config = deepcopy(self.config)
        config["services"]["db"]["volumes"][0]["type"] = "bind"
        self.rechazar(config)

    def test_rechaza_puerto_publico(self):
        config = deepcopy(self.config)
        config["services"]["backend"]["ports"][0]["host_ip"] = "0.0.0.0"
        self.rechazar(config)

    def test_rechaza_secreto_jwt_ajeno(self):
        config = deepcopy(self.config)
        config["services"]["backend"]["environment"]["JWT_SECRET_KEY"] = "otro-secreto"
        self.rechazar(config)

    def test_rechaza_administrador_del_entorno(self):
        config = deepcopy(self.config)
        config["services"]["backend"]["environment"]["ADMIN_EMAIL"] = (
            "admin@example.com"
        )
        self.rechazar(config)

    def test_no_limpia_recursos_ajenos(self):
        with (
            patch.object(self.entorno, "configuracion"),
            patch.object(
                self.entorno, "recursos", return_value={"volume": ["volumen_ajeno"]}
            ),
            patch.object(
                self.entorno,
                "ejecutar",
                return_value=json.dumps(
                    [
                        {
                            "Name": "volumen_ajeno",
                            "Labels": {"com.docker.compose.project": "otro"},
                        }
                    ]
                ),
            ),
            patch.object(self.entorno, "compose") as compose,
        ):
            with self.assertRaises(RuntimeError):
                self.entorno.limpiar()
            compose.assert_not_called()

    def test_fallo_de_arranque_intenta_limpieza_y_sale_uno(self):
        with (
            patch.object(ejecutor, "EntornoPostgresql") as clase,
            patch.object(ejecutor.sys, "argv", ["ejecutor", "--solo-negocio"]),
            patch.object(ejecutor.signal, "signal"),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            entorno = clase.return_value
            entorno.configuracion.return_value = {}
            entorno.recursos.return_value = {
                "container": [],
                "volume": [],
                "network": [],
            }
            entorno.preparar.side_effect = RuntimeError(
                "fallo simulado después de crear recursos"
            )
            self.assertEqual(ejecutor.main(), 1)
            entorno.limpiar.assert_called_once()

    def test_fallo_previo_no_limpia_recursos(self):
        with (
            patch.object(ejecutor, "EntornoPostgresql") as clase,
            patch.object(ejecutor.sys, "argv", ["ejecutor", "--solo-negocio"]),
            patch.object(ejecutor.signal, "signal"),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            entorno = clase.return_value
            entorno.configuracion.side_effect = RuntimeError("configuración ajena")
            self.assertEqual(ejecutor.main(), 1)
            entorno.limpiar.assert_not_called()


class Resumen(unittest.TestCase):
    def comprobar(self, clase):
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(clase)
        resultado = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
        salida = io.StringIO()
        with redirect_stdout(salida):
            completo = ejecutor.resumir_resultado(resultado, "Comprobación")
        return completo, salida.getvalue()

    def test_todos_aprobados_permiten_exito(self):
        class Casos(unittest.TestCase):
            def test_correcto(self):
                self.assertEqual(2 + 2, 4)

        completo, salida = self.comprobar(Casos)
        self.assertTrue(completo)
        self.assertIn("1 ejecutadas, 1 aprobadas, 0 fallidas, 0 errores", salida)

    def test_omitidas_y_suite_vacia_no_permiten_exito(self):
        class Omitidos(unittest.TestCase):
            @unittest.skip("Prerrequisito ausente")
            def test_pendiente(self):
                pass

        completo, salida = self.comprobar(Omitidos)
        self.assertFalse(completo)
        self.assertIn("0 aprobadas", salida)
        self.assertIn("1 omitidas", salida)
        self.assertFalse(self.comprobar(unittest.TestCase)[0])

    def test_fallos_y_errores_no_permiten_exito(self):
        class Casos(unittest.TestCase):
            def test_fallo(self):
                self.fail("fallo simulado")

            def test_error(self):
                raise RuntimeError("error simulado")

        completo, salida = self.comprobar(Casos)
        self.assertFalse(completo)
        self.assertIn("2 ejecutadas, 0 aprobadas, 1 fallidas, 1 errores", salida)

    def test_subtests_fallidos_no_restan_dos_veces_el_mismo_caso(self):
        class Casos(unittest.TestCase):
            def test_varios_fallos(self):
                for numero in (1, 2):
                    with self.subTest(numero=numero):
                        self.fail("fallo simulado")

        completo, salida = self.comprobar(Casos)
        self.assertFalse(completo)
        self.assertIn("1 ejecutadas, 0 aprobadas, 2 fallidas", salida)


class SalidaDelEjecutor(unittest.TestCase):
    def ejecutar(self, argumentos=(), resultados=(True, True), error_limpieza=None):
        with (
            patch.object(ejecutor, "EntornoPostgresql") as clase,
            patch.object(ejecutor.sys, "argv", ["ejecutor", *argumentos]),
            patch.object(ejecutor.signal, "signal"),
            patch.object(ejecutor, "ejecutar_casos", side_effect=resultados) as casos,
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            entorno = clase.return_value
            entorno.configuracion.return_value = {}
            entorno.recursos.return_value = {
                "container": [],
                "volume": [],
                "network": [],
            }
            entorno.limpiar.side_effect = error_limpieza
            codigo = ejecutor.main()
            entorno.limpiar.assert_called_once()
            nombres = [llamada.args[2] for llamada in casos.call_args_list]
            return codigo, nombres

    def test_alcance_completo_no_aprueba_sin_recuperacion(self):
        codigo, nombres = self.ejecutar()
        self.assertEqual(codigo, 1)
        self.assertEqual(nombres, ["CasosPostgresql", "CasosSeguridad"])

    def test_disponibles_ejecuta_negocio_y_seguridad(self):
        codigo, nombres = self.ejecutar(["--solo-disponibles"])
        self.assertEqual(codigo, 0)
        self.assertEqual(nombres, ["CasosPostgresql", "CasosSeguridad"])

    def test_fallo_de_cualquier_grupo_devuelve_uno(self):
        for resultados in ((False, True), (True, False)):
            with self.subTest(resultados=resultados):
                codigo, nombres = self.ejecutar(["--solo-disponibles"], resultados)
                self.assertEqual(codigo, 1)
                self.assertEqual(len(nombres), 2)

    def test_solo_negocio_no_ejecuta_seguridad(self):
        codigo, nombres = self.ejecutar(["--solo-negocio"], (True,))
        self.assertEqual(codigo, 0)
        self.assertEqual(nombres, ["CasosPostgresql"])

    def test_fallo_de_limpieza_no_se_oculta_por_pruebas_aprobadas(self):
        codigo, _ = self.ejecutar(
            ["--solo-disponibles"], error_limpieza=RuntimeError("fallo simulado")
        )
        self.assertEqual(codigo, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
