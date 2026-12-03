import unittest
from datetime import date, time

import psycopg

from src.repositories.repositorio_citas import (
    RepositorioCitas,
    TraslapeDeHorarioError,
)
from src.repositories.repositorio_servicios import RepositorioServicios
from src.models.cita import ESTADOS_QUE_OCUPAN_AGENDA


class CursorFalso:
    def __init__(self, resultados_uno=(), resultados_todos=(), error_sql=None):
        self.resultados_uno = list(resultados_uno)
        self.resultados_todos = list(resultados_todos)
        self.error_sql = error_sql
        self.consultas = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, consulta, parametros=None):
        self.consultas.append((consulta, parametros))
        if self.error_sql is not None and "INSERT INTO clinica.citas" in consulta:
            raise self.error_sql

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


class RepositorioServiciosTests(unittest.TestCase):
    def test_lista_solo_servicios_activos_desde_la_base(self):
        cursor = CursorFalso(
            resultados_todos=[(4, "Consulta médica", 30)]
        )
        repositorio = RepositorioServicios(
            FabricaFalsa(ConexionFalsa(cursor))
        )

        servicios = repositorio.listar()

        self.assertEqual(servicios[0].id_servicio, 4)
        self.assertIn("FROM clinica.servicios", cursor.consultas[0][0])
        self.assertIn("WHERE estatus", cursor.consultas[0][0])


class RepositorioCitasTests(unittest.TestCase):
    def test_alta_persistida_usa_folio_generado_y_bloqueo_transaccional(self):
        cursor = CursorFalso(resultados_uno=[None, (25, "CIT-000025")])
        repositorio = RepositorioCitas(FabricaFalsa(ConexionFalsa(cursor)))

        cita = repositorio.agregar(
            1, 3, 2, date(2026, 12, 1), time(9), time(9, 50)
        )

        self.assertEqual(cita.folio, "CIT-000025")
        self.assertIn("pg_advisory_xact_lock", cursor.consultas[0][0])
        self.assertIn("INSERT INTO clinica.citas", cursor.consultas[2][0])

    def test_traslape_impide_insertar_otra_cita(self):
        cursor = CursorFalso(resultados_uno=[(1,)])
        repositorio = RepositorioCitas(FabricaFalsa(ConexionFalsa(cursor)))

        with self.assertRaises(TraslapeDeHorarioError):
            repositorio.agregar(
                2, 3, 2, date(2026, 12, 1), time(9, 30), time(10, 20)
            )

        self.assertFalse(
            any("INSERT INTO clinica.citas" in sql for sql, _ in cursor.consultas)
        )

    def test_consulta_traslape_considera_solo_estados_que_ocupan_agenda(self):
        cursor = CursorFalso(resultados_uno=[None])
        repositorio = RepositorioCitas(FabricaFalsa(ConexionFalsa(cursor)))

        repositorio.existe_traslape(
            3, date(2026, 12, 1), time(10), time(10, 30)
        )

        consulta, parametros = cursor.consultas[0]
        self.assertEqual(parametros[2:2 + len(ESTADOS_QUE_OCUPAN_AGENDA)],
                         ESTADOS_QUE_OCUPAN_AGENDA)
        self.assertIn("hora_inicio < %s", consulta)
        self.assertIn("hora_fin > %s", consulta)

    def test_referencia_inexistente_se_propaga_y_no_finge_exito(self):
        cursor = CursorFalso(
            resultados_uno=[None],
            error_sql=psycopg.errors.ForeignKeyViolation("invalid reference"),
        )
        repositorio = RepositorioCitas(FabricaFalsa(ConexionFalsa(cursor)))

        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            repositorio.agregar(
                999, 3, 2, date(2026, 12, 1), time(9), time(9, 30)
            )

    def test_cambiar_estado_persiste_motivo_y_devuelve_cita(self):
        fila = (
            25, "CIT-000025", 1, 3, 2, date(2026, 12, 1),
            time(9), time(9, 50), "Consultorio 1", "Presencial",
            "cancelada", "Paciente avisó", None,
        )
        cursor_actualiza = CursorFalso(resultados_uno=[(25,)])
        cursor_lectura = CursorFalso(resultados_uno=[fila])
        repositorio = RepositorioCitas(
            FabricaFalsa(
                ConexionFalsa(cursor_actualiza),
                ConexionFalsa(cursor_lectura),
            )
        )

        cita = repositorio.cambiar_estado(25, "cancelada", "Paciente avisó")

        self.assertEqual(cita.estado, "cancelada")
        self.assertEqual(cita.motivo_cancelacion, "Paciente avisó")
        self.assertEqual(cursor_actualiza.consultas[0][1][2], "Paciente avisó")

    def test_listar_filtra_por_fecha_y_mapea_campos(self):
        fila = (
            25, "CIT-000025", 1, 3, 2, date(2026, 12, 1),
            time(9), time(9, 50), "Consultorio 1", "Presencial",
            "pendiente", None, None,
        )
        cursor = CursorFalso(resultados_todos=[fila])
        repositorio = RepositorioCitas(FabricaFalsa(ConexionFalsa(cursor)))

        citas = repositorio.listar(date(2026, 12, 1))

        self.assertEqual(citas[0].id_personal, 3)
        self.assertIn("WHERE fecha = %s", cursor.consultas[0][0])
        self.assertEqual(cursor.consultas[0][1], (date(2026, 12, 1),))


if __name__ == "__main__":
    unittest.main()
