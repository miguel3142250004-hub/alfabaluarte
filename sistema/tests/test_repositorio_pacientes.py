import unittest
from datetime import date

from src.repositories.repositorio_pacientes import (
    PacienteDuplicadoError,
    RepositorioPacientes,
)


class CursorFalso:
    def __init__(self, resultados_uno=(), resultados_todos=()):
        self.resultados_uno = list(resultados_uno)
        self.resultados_todos = list(resultados_todos)
        self.consultas = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, consulta, parametros=None):
        self.consultas.append((consulta, parametros))

    def fetchone(self):
        return self.resultados_uno.pop(0)

    def fetchall(self):
        return self.resultados_todos


class ConexionFalsa:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class FabricaFalsa:
    def __init__(self, *conexiones):
        self.conexiones = list(conexiones)

    def conectar(self):
        return self.conexiones.pop(0)


class RepositorioPacientesTests(unittest.TestCase):
    def test_lista_pacientes_y_mapea_contactos_y_estatus(self):
        fila = (
            3,
            "PAC-000003",
            "Ana",
            "López García",
            date(1990, 4, 12),
            "F",
            "6181234567",
            "ana@example.com",
            False,
        )
        cursor = CursorFalso(resultados_todos=[fila])
        repositorio = RepositorioPacientes(
            FabricaFalsa(ConexionFalsa(cursor))
        )

        pacientes = repositorio.listar(incluir_bajas=True)

        self.assertEqual(len(pacientes), 1)
        self.assertEqual(pacientes[0].apellidos, "López García")
        self.assertEqual(pacientes[0].telefono, "6181234567")
        self.assertEqual(pacientes[0].correo, "ana@example.com")
        self.assertFalse(pacientes[0].esta_activo)

    def test_alta_guarda_paciente_y_contactos_en_una_conexion(self):
        cursor = CursorFalso(
            resultados_uno=[None, (12, "PAC-000012"), None, None]
        )
        repositorio = RepositorioPacientes(
            FabricaFalsa(ConexionFalsa(cursor))
        )

        paciente = repositorio.agregar(
            "Ana", "López García", date(1990, 4, 12), "F",
            "6181234567", "ana@example.com",
        )

        self.assertEqual(paciente.folio, "PAC-000012")
        self.assertEqual(len(cursor.consultas), 6)
        self.assertTrue(
            any("INSERT INTO clinica.medios_contacto" in sql for sql, _ in cursor.consultas)
        )

    def test_alta_rechaza_paciente_duplicado_antes_de_insertar(self):
        cursor = CursorFalso(resultados_uno=[(1,)])
        repositorio = RepositorioPacientes(
            FabricaFalsa(ConexionFalsa(cursor))
        )

        with self.assertRaises(PacienteDuplicadoError):
            repositorio.agregar(
                "Ana", "López García", date(1990, 4, 12), "F",
                "6181234567",
            )

        self.assertEqual(len(cursor.consultas), 1)

    def _actualizar_con_sexo(self, **extra):
        fila = (
            8, "PAC-000008", "Ana", "López", date(1990, 4, 12), "F",
            "6181234567", "", True,
        )
        cursor = CursorFalso(resultados_uno=[fila, None])
        cursor_lectura = CursorFalso(resultados_uno=[fila])
        repositorio = RepositorioPacientes(
            FabricaFalsa(ConexionFalsa(cursor), ConexionFalsa(cursor_lectura))
        )

        repositorio.actualizar(8, nombre="Ana", **extra)

        sql, parametros = next(
            c for c in cursor.consultas if "UPDATE clinica.pacientes" in c[0]
        )
        self.assertIn("sexo = %s", sql)
        return parametros[3]

    def test_actualizar_guarda_el_sexo_nuevo(self):
        self.assertEqual(self._actualizar_con_sexo(sexo="M"), "M")

    def test_actualizar_con_none_guarda_prefiero_no_decir(self):
        self.assertIsNone(self._actualizar_con_sexo(sexo=None))

    def test_actualizar_sin_sexo_conserva_el_que_ya_tenia(self):
        self.assertEqual(self._actualizar_con_sexo(), "F")


        
    def test_baja_logica_conserva_el_registro(self):
        fila_baja = (
            8, "PAC-000008", "Luis", "Pérez", date(1980, 1, 1), "M",
            "6181234567", "", False,
        )
        cursor_baja = CursorFalso(resultados_uno=[(8,)])
        cursor_lectura = CursorFalso(resultados_uno=[fila_baja])
        repositorio = RepositorioPacientes(
            FabricaFalsa(
                ConexionFalsa(cursor_baja),
                ConexionFalsa(cursor_lectura),
            )
        )

        paciente = repositorio.dar_de_baja(8)

        self.assertIsNotNone(paciente)
        self.assertFalse(paciente.esta_activo)
        self.assertIn("SET estatus = FALSE", cursor_baja.consultas[0][0])


if __name__ == "__main__":
    unittest.main()
