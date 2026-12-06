import unittest

from src.controllers.controlador_citas import ControladorCitas
from src.repositories.repositorio_citas import RepositorioCitas


class _Cursor:
    def __init__(self, filas):
        self.filas = filas
        self.consultas = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, consulta, parametros=None):
        self.consultas.append((consulta, parametros))

    def fetchall(self):
        return self.filas


class _Conexion:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class _Fabrica:
    def __init__(self, conexion):
        self._conexion = conexion

    def conectar(self):
        return self._conexion


class _CitasFalso:
    def listar_consultorios(self):
        return ["Consultorio 1", "Sala de terapia"]


class ConsultoriosSugeridosTests(unittest.TestCase):
    def test_repositorio_devuelve_solo_los_nombres_usados(self):
        cursor = _Cursor([("Consultorio 1",), ("Sala de terapia",)])
        repositorio = RepositorioCitas(_Fabrica(_Conexion(cursor)))

        nombres = repositorio.listar_consultorios()

        self.assertEqual(nombres, ["Consultorio 1", "Sala de terapia"])
        self.assertIn("DISTINCT consultorio", cursor.consultas[0][0])
        self.assertIn("IS NOT NULL", cursor.consultas[0][0])

    def test_controlador_pasa_la_lista_del_repositorio(self):
        controlador = ControladorCitas(_CitasFalso(), None, None, None)

        self.assertEqual(
            controlador.listar_consultorios(), ["Consultorio 1", "Sala de terapia"]
        )


if __name__ == "__main__":
    unittest.main()