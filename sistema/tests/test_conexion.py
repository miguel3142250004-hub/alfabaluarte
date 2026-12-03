import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

import psycopg

from src.config.base_datos import (
    ConfiguracionBaseDatos,
    ErrorConexionBaseDatos,
    ErrorConfiguracionBaseDatos,
    FabricaConexiones,
    _leer_archivo_conexion,
)


class ConfiguracionBaseDatosTests(unittest.TestCase):
    def test_requiere_variables_sin_incluir_valores_secretos_en_error(self):
        with self.assertRaises(ErrorConfiguracionBaseDatos) as contexto:
            ConfiguracionBaseDatos.desde_entorno({})

        self.assertIn("PGPASSWORD", str(contexto.exception))

    def test_carga_connection_local_y_usa_la_base_por_defecto(self):
        with patch.dict(os.environ, {}, clear=True), patch(
            "src.config.base_datos._leer_archivo_conexion",
            return_value={
                "PGUSER": "app_test",
                "PGPASSWORD": "secret-value",
            },
        ):
            configuracion = ConfiguracionBaseDatos.desde_entorno()

        self.assertEqual(configuracion.host, "localhost")
        self.assertEqual(configuracion.nombre, "alfabaluarte")
        self.assertEqual(configuracion.usuario, "app_test")
        self.assertEqual(configuracion.contrasena, "secret-value")

    def test_variables_del_proceso_tienen_precedencia_sobre_connection_local(self):
        with patch.dict(
            os.environ,
            {"PGDATABASE": "alfabaluarte_test"},
            clear=True,
        ), patch(
            "src.config.base_datos._leer_archivo_conexion",
            return_value={
                "PGUSER": "app_test",
                "PGPASSWORD": "secret-value",
            },
        ):
            configuracion = ConfiguracionBaseDatos.desde_entorno()

        self.assertEqual(configuracion.nombre, "alfabaluarte_test")

    def test_crea_connection_local_desde_plantilla(self):
        with tempfile.TemporaryDirectory() as directorio:
            directorio = Path(directorio)
            ruta = directorio / "connection.py"
            plantilla = directorio / "connection.example.py"
            plantilla.write_text(
                'PGDATABASE = "alfabaluarte"\nPGPASSWORD = ""\n',
                encoding="utf-8",
            )

            valores = _leer_archivo_conexion(ruta, plantilla)
            self.assertTrue(ruta.exists())

        self.assertEqual(
            valores,
            {
                "PGDATABASE": "alfabaluarte",
                "PGPASSWORD": "",
            },
        )

    def test_lee_connection_sin_alterar_caracteres_de_contrasena(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "connection.py"
            ruta.write_text(
                'PGPASSWORD = "clave=con#caracteres"\n',
                encoding="utf-8",
            )

            valores = _leer_archivo_conexion(ruta, ruta)

        self.assertEqual(
            valores,
            {"PGPASSWORD": "clave=con#caracteres"},
        )

    def test_rechaza_puerto_fuera_de_rango(self):
        entorno = {
            "PGHOST": "localhost",
            "PGDATABASE": "clinica_test",
            "PGUSER": "app_test",
            "PGPASSWORD": "secret-value",
            "PGPORT": "70000",
        }

        with self.assertRaises(ErrorConfiguracionBaseDatos):
            ConfiguracionBaseDatos.desde_entorno(entorno)

    def test_no_muestra_contrasena_en_representacion(self):
        configuracion = ConfiguracionBaseDatos(
            host="localhost",
            nombre="clinica_test",
            usuario="app_test",
            contrasena="secret-value",
        )

        self.assertNotIn("secret-value", repr(configuracion))

    @patch("src.config.base_datos.psycopg.connect")
    def test_fabrica_conecta_con_parametros_configurados(self, conectar):
        configuracion = ConfiguracionBaseDatos(
            host="localhost",
            nombre="clinica_test",
            usuario="app_test",
            contrasena="secret-value",
            puerto=5433,
        )
        conexion = Mock()
        conectar.return_value = conexion

        resultado = FabricaConexiones(configuracion).conectar()

        self.assertIs(resultado, conexion)
        conectar.assert_called_once_with(
            host="localhost",
            port=5433,
            dbname="clinica_test",
            user="app_test",
            password="secret-value",
            connect_timeout=5,
        )

    @patch("src.config.base_datos.psycopg.connect")
    def test_falla_con_mensaje_seguro_si_no_conecta(self, conectar):
        conectar.side_effect = psycopg.OperationalError("detalle interno")
        configuracion = ConfiguracionBaseDatos(
            host="localhost",
            nombre="clinica_test",
            usuario="app_test",
            contrasena="secret-value",
        )

        with self.assertRaises(ErrorConexionBaseDatos) as contexto:
            FabricaConexiones(configuracion).conectar()

        self.assertNotIn("secret-value", str(contexto.exception))
        self.assertNotIn("detalle interno", str(contexto.exception))

    @patch("src.config.base_datos.psycopg.connect")
    def test_verifica_que_existan_las_tablas_del_esquema(self, conectar):
        conexion = MagicMock()
        conexion.__enter__.return_value = conexion
        cursor = MagicMock()
        conexion.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = ("usuarios", "personal", "pacientes",
                                        "medios_contacto", "servicios", "citas")
        conectar.return_value = conexion
        fabrica = FabricaConexiones(
            ConfiguracionBaseDatos("localhost", "clinica_test", "app_test", "secret")
        )

        fabrica.verificar_esquema()

        cursor.execute.assert_called_once()

    @patch("src.config.base_datos.psycopg.connect")
    def test_falla_si_falta_una_tabla_requerida(self, conectar):
        conexion = MagicMock()
        conexion.__enter__.return_value = conexion
        cursor = MagicMock()
        conexion.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = ("usuarios", "personal", None,
                                        "medios_contacto", "servicios", "citas")
        conectar.return_value = conexion
        fabrica = FabricaConexiones(
            ConfiguracionBaseDatos("localhost", "clinica_test", "app_test", "secret")
        )

        with self.assertRaises(ErrorConfiguracionBaseDatos) as contexto:
            fabrica.verificar_esquema()

        self.assertIn("clinica.pacientes", str(contexto.exception))


if __name__ == "__main__":
    unittest.main()
