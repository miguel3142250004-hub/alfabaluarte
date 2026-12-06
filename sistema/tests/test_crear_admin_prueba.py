import unittest

from src.config.base_datos import ConfiguracionBaseDatos

try:
    from crear_admin_prueba import (
        ErrorAltaUsuarioPrueba,
        _configuracion_base_pruebas,
    )
except ModuleNotFoundError:
    # el script de apoyo no viene en el repositorio; sin él no hay nada que probar
    ErrorAltaUsuarioPrueba = _configuracion_base_pruebas = None


@unittest.skipIf(
    _configuracion_base_pruebas is None,
    "No existe crear_admin_prueba.py en este repositorio",
)
class AltaAdministradorPruebaTests(unittest.TestCase):
    def test_fija_la_base_de_pruebas_local(self):
        configuracion = ConfiguracionBaseDatos(
            host="localhost",
            nombre="alfabaluarte",
            usuario="app_test",
            contrasena="secret-value",
        )

        resultado = _configuracion_base_pruebas(configuracion)

        self.assertEqual(resultado.nombre, "alfabaluarte_test")
        self.assertEqual(resultado.host, "localhost")

    def test_rechaza_un_host_remoto(self):
        configuracion = ConfiguracionBaseDatos(
            host="db.example.test",
            nombre="alfabaluarte",
            usuario="app_test",
            contrasena="secret-value",
        )

        with self.assertRaises(ErrorAltaUsuarioPrueba):
            _configuracion_base_pruebas(configuracion)


if __name__ == "__main__":
    unittest.main()
