import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, inspect

from proyectobackend.database.init_db import init_db


class TestInicializacionSQLite(unittest.TestCase):
    def test_verificar_no_crea_tablas_y_el_arranque_es_repetible(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with patch("proyectobackend.database.init_db.engine", engine):
            init_db(verificar=True)
            self.assertEqual(inspect(engine).get_table_names(), [])
            init_db()
            tablas = inspect(engine).get_table_names()
            self.assertIn("sesiones", tablas)
            with engine.begin() as conn:
                conn.exec_driver_sql(
                    "INSERT INTO clientes (nombre, apellido, telefono, email, direccion) "
                    "VALUES ('Ana', 'Rojas', '12345678', 'ana@example.com', 'Calle 123')"
                )
            init_db()
            init_db(verificar=True)
            self.assertEqual(inspect(engine).get_table_names(), tablas)
            with engine.connect() as conn:
                self.assertEqual(
                    conn.exec_driver_sql("SELECT count(*) FROM clientes").scalar_one(),
                    1,
                )
