"""
Pruebas de encapsulamiento (getters/setters con validación) y de las
jerarquías de herencia que pide la rúbrica de POO.
"""

import unittest
from datetime import date, time, timedelta

from src.exceptions.errores import (
    CampoVacio,
    CredencialesInvalidas,
    DatoInvalido,
    ErrorDeAplicacion,
    UsuarioInactivo,
)
from src.models.cita import Cita
from src.models.paciente import Paciente
from src.models.personal import Personal


def crear_paciente():
    return Paciente(1, "PAC-000001", "Ana", "López García", date(1990, 4, 12),
                    "F", "6181230001", "ana@correo.com")


def crear_personal(puesto="Psicoterapeuta"):
    return Personal(3, "EMP-003", "Andrés", "Villa Ruiz", puesto, "Empleado",
                    "CED-100003", "Psicología clínica")


def crear_cita():
    return Cita(4, "CIT-000004", 1, 3, 2, date(2026, 12, 10), time(10, 0),
                time(10, 50), "Consultorio 1", "Presencial", "pendiente")


class EncapsulamientoPacienteTests(unittest.TestCase):

    def test_atributos_privados_no_se_leen_directo(self):
        paciente = crear_paciente()
        with self.assertRaises(AttributeError):
            paciente.__nombre  # noqa: B018 - el nombre real está "mangled"

    def test_id_y_folio_no_tienen_setter(self):
        paciente = crear_paciente()
        with self.assertRaises(AttributeError):
            paciente.folio = "PAC-999999"
        with self.assertRaises(AttributeError):
            paciente.id_paciente = 99

    def test_setter_nombre_limpia_espacios(self):
        paciente = crear_paciente()
        paciente.nombre = "  Ana María  "
        self.assertEqual(paciente.nombre, "Ana María")

    def test_setter_nombre_vacio_lanza_campo_vacio(self):
        paciente = crear_paciente()
        with self.assertRaises(CampoVacio):
            paciente.nombre = "   "
        self.assertEqual(paciente.nombre, "Ana")  # no cambió

    def test_setter_telefono_valida_10_digitos(self):
        paciente = crear_paciente()
        paciente.telefono = "6189998877"
        self.assertEqual(paciente.telefono, "6189998877")
        paciente.telefono = ""  # el teléfono puede quedar vacío
        with self.assertRaises(DatoInvalido):
            paciente.telefono = "61812"
        with self.assertRaises(DatoInvalido):
            paciente.telefono = "61812abc90"

    def test_setter_correo(self):
        paciente = crear_paciente()
        paciente.correo = ""
        paciente.correo = "nuevo@clinica.mx"
        self.assertEqual(paciente.correo, "nuevo@clinica.mx")
        with self.assertRaises(DatoInvalido):
            paciente.correo = "sin-arroba.com"

    def test_setter_fecha_nacimiento_no_futura(self):
        paciente = crear_paciente()
        with self.assertRaises(DatoInvalido):
            paciente.fecha_nacimiento = date.today() + timedelta(days=1)
        with self.assertRaises(DatoInvalido):
            paciente.fecha_nacimiento = "12/04/1990"

    def test_setter_sexo_acepta_codigo_o_etiqueta(self):
        paciente = crear_paciente()
        paciente.sexo = "Masculino"
        self.assertEqual(paciente.sexo, "M")
        paciente.sexo = "O"
        self.assertEqual(paciente.sexo, "O")
        with self.assertRaises(DatoInvalido):
            paciente.sexo = "X"

    def test_actualizar_datos_usa_setters(self):
        paciente = crear_paciente()
        with self.assertRaises(DatoInvalido):
            paciente.actualizar_datos(telefono="123")


class EncapsulamientoPersonalTests(unittest.TestCase):

    def test_setter_puesto_y_vinculacion(self):
        empleado = crear_personal()
        empleado.puesto = "Médico"
        self.assertEqual(empleado.puesto, "Médico")
        with self.assertRaises(DatoInvalido):
            empleado.puesto = "Terapeuta"  # ya no existe en el catálogo
        with self.assertRaises(DatoInvalido):
            empleado.tipo_vinculacion = "Becario"

    def test_cedula_obligatoria_segun_puesto(self):
        empleado = crear_personal("Psicoterapeuta")
        with self.assertRaises(CampoVacio):
            empleado.cedula_profesional = ""
        recepcion = crear_personal("Recepción")
        recepcion.cedula_profesional = ""
        self.assertEqual(recepcion.cedula_profesional, "")

    def test_num_empleado_no_tiene_setter(self):
        with self.assertRaises(AttributeError):
            crear_personal().num_empleado = "EMP-999"


class EncapsulamientoCitaTests(unittest.TestCase):

    def test_setters_consultorio_y_modalidad(self):
        cita = crear_cita()
        cita.consultorio = " Psicoterapeuta A "
        self.assertEqual(cita.consultorio, "Psicoterapeuta A")
        cita.modalidad = "En línea"
        with self.assertRaises(DatoInvalido):
            cita.modalidad = "Telepatía"
        with self.assertRaises(DatoInvalido):
            cita.consultorio = "x" * 41

    def test_fecha_no_tiene_setter(self):
        """La fecha solo se cambia con editar_cita (revisa traslapes)."""
        with self.assertRaises(AttributeError):
            crear_cita().fecha = date(2026, 12, 11)

    def test_cambiar_estado_valida(self):
        cita = crear_cita()
        with self.assertRaises(DatoInvalido):
            cita.cambiar_estado("perdida")
        with self.assertRaises(CampoVacio):
            cita.cambiar_estado("cancelada", "  ")
        cita.cambiar_estado("cancelada", "El paciente avisó")
        self.assertEqual(cita.estado, "cancelada")
        self.assertEqual(cita.motivo_cancelacion, "El paciente avisó")


class HerenciaYPolimorfismoTests(unittest.TestCase):

    def test_excepciones_heredan_de_error_de_aplicacion(self):
        for error in (CampoVacio("Nombre"), DatoInvalido("x"),
                      CredencialesInvalidas(), UsuarioInactivo()):
            self.assertIsInstance(error, ErrorDeAplicacion)

    def test_cada_excepcion_arma_su_propio_mensaje(self):
        self.assertEqual(str(CampoVacio("Teléfono")), "El campo Teléfono es obligatorio.")
        self.assertIn("contraseña", str(CredencialesInvalidas()))
        self.assertIn("baja", str(UsuarioInactivo()))

    def test_entradas_restringidas_sobrescriben_permite(self):
        from src.views.components.entrada_restringida import (
            EntradaFecha, EntradaHora, EntradaNumerica, EntradaRestringida)
        for hija in (EntradaFecha, EntradaHora, EntradaNumerica):
            self.assertTrue(issubclass(hija, EntradaRestringida))
            self.assertIsNot(hija.permite, EntradaRestringida.permite)

    def test_pagina_base_es_abstracta(self):
        from src.views.pagina_base import PaginaBase
        from src.views.pagina_pacientes import PaginaPacientes
        self.assertTrue(issubclass(PaginaPacientes, PaginaBase))
        self.assertIn("construir", PaginaBase.__abstractmethods__)
        self.assertIsNot(PaginaPacientes.construir, PaginaBase.construir)


if __name__ == "__main__":
    unittest.main()
