import unittest

from src.repositories.repositorio_personal import (
    CedulaDuplicadaError,
    RepositorioPersonal,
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


class RepositorioPersonalTests(unittest.TestCase):
    def test_lista_personal_y_combina_apellidos(self):
        fila = (
            3, "EMP-003", "Andrés", "Villa", "Ruiz", "Psicoterapeuta",
            "Empleado", "CED-100003", "Psicología clínica", True,
        )
        cursor = CursorFalso(resultados_todos=[fila])
        repositorio = RepositorioPersonal(FabricaFalsa(ConexionFalsa(cursor)))

        personal = repositorio.listar()

        self.assertEqual(len(personal), 1)
        self.assertEqual(personal[0].apellidos, "Villa Ruiz")
        self.assertEqual(personal[0].cedula_profesional, "CED-100003")
        self.assertIn("WHERE estatus", cursor.consultas[0][0])

    def test_alta_usa_identificadores_generados_por_postgresql(self):
        cursor = CursorFalso(resultados_uno=[(11, "EMP-011")])
        repositorio = RepositorioPersonal(FabricaFalsa(ConexionFalsa(cursor)))

        empleado = repositorio.agregar(
            "Elena", "Rangel Cruz", "Trabajo social", "Empleado"
        )

        self.assertEqual(empleado.id_personal, 11)
        self.assertEqual(empleado.num_empleado, "EMP-011")
        self.assertEqual(cursor.consultas[0][1][-2:], (None, None))

    def test_alta_rechaza_cedula_duplicada(self):
        cursor = CursorFalso(resultados_uno=[(1,)])
        repositorio = RepositorioPersonal(FabricaFalsa(ConexionFalsa(cursor)))

        with self.assertRaises(CedulaDuplicadaError):
            repositorio.agregar(
                "Andrés", "Villa Ruiz", "Psicoterapeuta", "Empleado", "CED-100003"
            )

        self.assertEqual(len(cursor.consultas), 1)

    def test_comprueba_cedulas_activas_ignorando_mayusculas_y_espacios(self):
        cursor = CursorFalso(resultados_uno=[(1,)])
        repositorio = RepositorioPersonal(FabricaFalsa(ConexionFalsa(cursor)))

        duplicada = repositorio.existe_cedula_duplicada(" CED-100003 ")

        self.assertTrue(duplicada)
        consulta, parametros = cursor.consultas[0]
        self.assertIn("WHERE estatus", consulta)
        self.assertIn("lower(btrim(cedula_profesional)) = lower(%s)", consulta)
        self.assertEqual(parametros[0], "CED-100003")

    def test_actualizacion_persiste_datos_y_devuelve_fila_actualizada(self):
        fila_actual = (
            3, "EMP-003", "Andrés", "Villa", "Ruiz", "Psicoterapeuta",
            "Empleado", "CED-100003", "Psicología clínica", True,
        )
        fila_actualizada = (
            3, "EMP-003", "Andrés", "Villa Ruiz", None, "Psicoterapeuta",
            "Empleado", "CED-100003", "Psicología clínica", True,
        )
        cursor_edicion = CursorFalso(resultados_uno=[fila_actual, None])
        cursor_lectura = CursorFalso(resultados_uno=[fila_actualizada])
        repositorio = RepositorioPersonal(
            FabricaFalsa(
                ConexionFalsa(cursor_edicion),
                ConexionFalsa(cursor_lectura),
            )
        )

        empleado = repositorio.actualizar(
            3, apellidos="Villa Ruiz", cedula_profesional="CED-100003"
        )

        self.assertEqual(empleado.apellidos, "Villa Ruiz")
        self.assertIn("UPDATE clinica.personal", cursor_edicion.consultas[-1][0])

    def test_baja_logica_mantiene_disponible_el_registro(self):
        fila_baja = (
            3, "EMP-003", "Andrés", "Villa", "Ruiz", "Psicoterapeuta",
            "Empleado", "CED-100003", "Psicología clínica", False,
        )
        cursor_baja = CursorFalso(resultados_uno=[(3,)])
        cursor_lectura = CursorFalso(resultados_uno=[fila_baja])
        repositorio = RepositorioPersonal(
            FabricaFalsa(
                ConexionFalsa(cursor_baja),
                ConexionFalsa(cursor_lectura),
            )
        )

        empleado = repositorio.dar_de_baja(3)

        self.assertFalse(empleado.esta_activo)


if __name__ == "__main__":
    unittest.main()
