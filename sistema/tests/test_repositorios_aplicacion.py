import unittest
from unittest.mock import Mock

from src.config.repositorios import crear_repositorios


class RepositoriosAplicacionTests(unittest.TestCase):
    def test_inyecta_la_misma_fabrica_en_todos_los_repositorios(self):
        fabrica = Mock()

        repositorios = crear_repositorios(fabrica)

        for repositorio in (
            repositorios.usuarios,
            repositorios.pacientes,
            repositorios.personal,
            repositorios.servicios,
            repositorios.citas,
            repositorios.movimientos,
        ):
            self.assertIs(repositorio._fabrica_conexiones, fabrica)


if __name__ == "__main__":
    unittest.main()
