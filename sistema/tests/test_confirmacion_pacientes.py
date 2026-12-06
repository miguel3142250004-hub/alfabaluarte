import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.controllers.controlador_pacientes import ControladorPacientes
from src.exceptions.errores import CampoVacio, DatoInvalido
from src.views import pagina_pacientes
from src.views.pagina_pacientes import PaginaPacientes
from src.views.components.entrada_texto import (
    calcular_inicio_palabra_anterior,
    borrar_palabra_anterior,
)
import tkinter as tk


class VistaCampo:
    def __init__(self, valor):
        self.valor = valor

    def get(self):
        return self.valor

    def configure(self, **kwargs):
        pass

    def delete(self, inicio, fin):
        self.valor = ""

    def insert(self, inicio, valor):
        self.valor = valor


def crear_vista(id_seleccionado=None):
    controlador = Mock()
    vista = SimpleNamespace(
        id_seleccionado=id_seleccionado,
        controlador=controlador,
        campo_nombre=VistaCampo("Ana"),
        campo_apellidos=VistaCampo("Ramírez"),
        campo_fecha=VistaCampo("21/11/2001"),
        campo_telefono=VistaCampo("6181234567"),
        campo_correo=VistaCampo("ana@example.com"),
        variable_sexo=SimpleNamespace(get=lambda: "F"),
        _nuevo_paciente=Mock(),
        _mostrar_mensaje=Mock(),
        _cargar_tabla=Mock(),
    )
    return vista, controlador


class EntradaFalsa:
    def __init__(self, texto, posicion, seleccion=None):
        self.texto = texto
        self.posicion = posicion
        self.seleccion = seleccion

    def selection_present(self):
        return self.seleccion is not None

    def delete(self, inicio, fin):
        if inicio == tk.SEL_FIRST:
            inicio, fin = self.seleccion
        inicio = int(inicio)
        fin = int(fin)
        self.texto = self.texto[:inicio] + self.texto[fin:]
        if fin <= self.posicion:
            self.posicion = max(inicio, 0)

    def get(self):
        return self.texto

    def index(self, _indice):
        return self.posicion


class BorradoPorPalabraTests(unittest.TestCase):
    def test_inicio_del_cursor_al_final(self):
        texto = "Ana Ramírez"
        inicio = calcular_inicio_palabra_anterior(texto, len(texto))
        self.assertEqual(inicio, 4)

    def test_cursor_en_centro_borra_palabra_anterior(self):
        texto = "Ana Ramírez"
        inicio = calcular_inicio_palabra_anterior(texto, 6)
        self.assertEqual(inicio, 4)

    def test_cursor_al_inicio_no_borra(self):
        entrada = EntradaFalsa("Ana", 0)
        evento = SimpleNamespace(widget=entrada)

        resultado = borrar_palabra_anterior(evento)

        self.assertEqual(entrada.texto, "Ana")
        self.assertEqual(resultado, "break")

    def test_borra_seleccion_activa(self):
        entrada = EntradaFalsa("Ana Ramírez", 7, seleccion=(4, 7))
        evento = SimpleNamespace(widget=entrada)

        borrar_palabra_anterior(evento)

        self.assertEqual(entrada.texto, "Ana írez")

    def test_borra_palabra_y_conserva_texto_derecha(self):
        entrada = EntradaFalsa("Ana López Treviño", 9)
        evento = SimpleNamespace(widget=entrada)

        borrar_palabra_anterior(evento)

        self.assertEqual(entrada.texto, "Ana  Treviño")


class ConfirmacionVistaPacientesTests(unittest.TestCase):
    def test_calendario_inicia_con_el_anio_de_la_fecha(self):
        fecha = PaginaPacientes._resolver_fecha_inicial_calendario(
            "21/11/2001", date(2026, 11, 18)
        )

        self.assertEqual(fecha, date(2001, 11, 21))

    def test_calendario_vacio_inicia_con_anio_actual(self):
        fecha = PaginaPacientes._resolver_fecha_inicial_calendario(
            "", date(2026, 11, 18)
        )

        self.assertEqual(fecha, date(2026, 11, 18))

    def test_calendario_fecha_invalida_inicia_con_anio_actual(self):
        fecha = PaginaPacientes._resolver_fecha_inicial_calendario(
            "31/02/2001", date(2026, 11, 18)
        )

        self.assertEqual(fecha, date(2026, 11, 18))

    def test_seleccionar_fecha_desde_calendario_actualiza_campo(self):
        vista, _controlador = crear_vista()
        ventana = Mock()

        PaginaPacientes._seleccionar_fecha_calendario(
            vista, date(2001, 11, 21), ventana
        )

        self.assertEqual(vista.campo_fecha.get(), "21/11/2001")
        ventana.destroy.assert_called_once()

    def test_confirmar_agregar_ejecuta_registro_una_vez(self):
        vista, controlador = crear_vista()

        with patch.object(pagina_pacientes.messagebox, "askyesno", return_value=True):
            PaginaPacientes._guardar(vista)

        controlador.validar_registro.assert_called_once()
        controlador.registrar_paciente.assert_called_once()
        vista._nuevo_paciente.assert_called_once()
        vista._cargar_tabla.assert_called_once()

    def test_rechazar_agregar_no_registra_ni_limpiar(self):
        vista, controlador = crear_vista()

        with patch.object(pagina_pacientes.messagebox, "askyesno", return_value=False):
            PaginaPacientes._guardar(vista)

        controlador.validar_registro.assert_called_once()
        controlador.registrar_paciente.assert_not_called()
        vista._nuevo_paciente.assert_not_called()
        vista._cargar_tabla.assert_not_called()

    def test_confirmar_actualizar_ejecuta_actualizacion_una_vez(self):
        vista, controlador = crear_vista(10)

        with patch.object(pagina_pacientes.messagebox, "askyesno", return_value=True):
            PaginaPacientes._guardar(vista)

        controlador.validar_actualizacion.assert_called_once()
        controlador.actualizar_paciente.assert_called_once()
        vista._cargar_tabla.assert_called_once()

    def test_rechazar_actualizar_no_modifica(self):
        vista, controlador = crear_vista(10)

        with patch.object(pagina_pacientes.messagebox, "askyesno", return_value=False):
            PaginaPacientes._guardar(vista)

        controlador.validar_actualizacion.assert_called_once()
        controlador.actualizar_paciente.assert_not_called()
        vista._cargar_tabla.assert_not_called()

    def test_actualizar_envia_el_sexo_elegido_en_el_formulario(self):
        vista, controlador = crear_vista(10)

        with patch.object(pagina_pacientes.messagebox, "askyesno", return_value=True):
            PaginaPacientes._guardar(vista)

        self.assertEqual(
            controlador.actualizar_paciente.call_args.kwargs["sexo"], "F"
        )

    def test_formulario_invalido_no_abre_confirmacion(self):
        vista, controlador = crear_vista()
        controlador.validar_registro.side_effect = CampoVacio("nombre")

        with patch.object(pagina_pacientes.messagebox, "askyesno") as confirmar:
            PaginaPacientes._guardar(vista)

        confirmar.assert_not_called()
        controlador.registrar_paciente.assert_not_called()
        vista._mostrar_mensaje.assert_called_once()


class ValidacionControladorPacientesTests(unittest.TestCase):
    def test_registro_rechaza_telefono_invalido(self):
        controlador = ControladorPacientes(Mock())

        with self.assertRaises(DatoInvalido):
            controlador.validar_registro(
                "Ana", "Ramírez", "21/11/2001", "123"
            )

    def test_actualizacion_rechaza_nombre_vacio(self):
        controlador = ControladorPacientes(Mock())

        with self.assertRaises(CampoVacio):
            controlador.validar_actualizacion("", "Ramírez", "6181234567")

    def test_actualizacion_valida_fecha_escrita(self):
        controlador = ControladorPacientes(Mock())

        fecha = controlador.validar_actualizacion(
            "Ana", "Ramírez", "6181234567", "21/11/2001"
        )

        self.assertEqual(fecha, date(2001, 11, 21))

    def test_actualizacion_rechaza_fecha_invalida(self):
        controlador = ControladorPacientes(Mock())

        with self.assertRaises(DatoInvalido):
            controlador.validar_actualizacion(
                "Ana", "Ramírez", "6181234567", "31/02/2001"
            )

    def test_actualizacion_envia_fecha_convertida_al_repositorio(self):
        repositorio = Mock()
        repositorio.actualizar.return_value = SimpleNamespace(
            fecha_nacimiento=date(1991, 5, 13)
        )
        controlador = ControladorPacientes(repositorio)

        paciente = controlador.actualizar_paciente(
            1,
            "Jessica",
            "Cisley Ramírez",
            "6181234567",
            "jessica@example.com",
            "13/05/1991",
        )

        self.assertEqual(paciente.fecha_nacimiento, date(1991, 5, 13))
        repositorio.actualizar.assert_called_once_with(
            1,
            "Jessica",
            "Cisley Ramírez",
            "6181234567",
            "jessica@example.com",
            date(1991, 5, 13),
        )

    def _actualizar(self, repositorio, **extra):
        controlador = ControladorPacientes(repositorio)
        return controlador.actualizar_paciente(
            1, "Ana", "López", "6181234567", "", "12/04/1990", **extra
        )

    def test_actualizacion_envia_el_sexo_al_repositorio(self):
        repositorio = Mock()
        repositorio.actualizar.return_value = SimpleNamespace()

        self._actualizar(repositorio, sexo="Masculino")
        self.assertEqual(repositorio.actualizar.call_args.kwargs["sexo"], "M")

        self._actualizar(repositorio, sexo="O")
        self.assertEqual(repositorio.actualizar.call_args.kwargs["sexo"], "O")

    def test_actualizacion_acepta_prefiero_no_decir_como_none(self):
        repositorio = Mock()
        repositorio.actualizar.return_value = SimpleNamespace()

        self._actualizar(repositorio, sexo="Prefiero no decir")

        self.assertIn("sexo", repositorio.actualizar.call_args.kwargs)
        self.assertIsNone(repositorio.actualizar.call_args.kwargs["sexo"])

    def test_actualizacion_sin_sexo_no_lo_manda_al_repositorio(self):
        repositorio = Mock()
        repositorio.actualizar.return_value = SimpleNamespace()

        self._actualizar(repositorio)

        self.assertNotIn("sexo", repositorio.actualizar.call_args.kwargs)

    def test_actualizacion_rechaza_sexo_invalido(self):
        repositorio = Mock()

        with self.assertRaises(DatoInvalido):
            self._actualizar(repositorio, sexo="X")

        repositorio.actualizar.assert_not_called()

    def test_cambio_de_sexo_queda_en_el_historial(self):
        def paciente(sexo_texto):
            return SimpleNamespace(
                id_paciente=1, folio="PAC-000001", nombre_completo="Ana López",
                nombre="Ana", apellidos="López", telefono="6181234567",
                correo="", fecha_nacimiento_texto="12/04/1990",
                sexo_texto=sexo_texto,
            )

        repositorio = Mock()
        repositorio.buscar_por_id.return_value = paciente("Femenino")
        repositorio.actualizar.return_value = paciente("Masculino")
        historial = Mock()
        controlador = ControladorPacientes(repositorio, historial)

        controlador.actualizar_paciente(
            1, "Ana", "López", "6181234567", "", "12/04/1990", sexo="M"
        )

        descripcion = historial.registrar.call_args.args[5]
        self.assertIn('sexo: "Femenino" → "Masculino"', descripcion)

    def test_rechaza_fecha_de_nacimiento_futura_al_registrar(self):
        repositorio = Mock()
        controlador = ControladorPacientes(repositorio)

        with self.assertRaises(DatoInvalido):
            controlador.validar_registro(
                "Ana", "López", "01/01/2999", "6181234567"
            )

        repositorio.existe_duplicado.assert_not_called()

    def test_rechaza_fecha_de_nacimiento_futura_al_actualizar(self):
        controlador = ControladorPacientes(Mock())

        with self.assertRaises(DatoInvalido):
            controlador.validar_actualizacion(
                "Ana", "López", "6181234567", "01/01/2999"
            )


if __name__ == "__main__":
    unittest.main()
