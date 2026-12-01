"""
Pruebas de: búsqueda en combos, entradas que solo aceptan números,
validación del consultorio y del profesional en Agenda, e historial de
movimientos (bajas con motivo y reactivación).

Ejecutar desde la carpeta sistema/:
    python -m unittest tests/test_agenda_y_historial.py
"""

import unittest
from types import SimpleNamespace

from src.config import repositorios
from src.controllers.controlador_citas import ControladorCitas
from src.controllers.controlador_movimientos import ControladorMovimientos
from src.controllers.controlador_pacientes import ControladorPacientes
from src.controllers.controlador_personal import ControladorPersonal
from src.exceptions.errores import CampoVacio, DatoInvalido
from src.repositories.repositorio_movimientos import RepositorioMovimientos
from src.utils.texto import normalizar
from src.views.components.combo_buscable import filtrar_opciones
from src.views.components.entrada_restringida import (
    acomodar_por_partes,
    es_fecha_parcial,
    es_hora_parcial,
    es_numero_parcial,
)

ADMIN = SimpleNamespace(id_usuario=1, nombre_completo="Marcela Ibarra Soto")


def reiniciar_repositorios():
    """Cada prueba arranca con datos limpios (los repositorios son compartidos)."""
    repositorios.repositorio_pacientes.__init__()
    repositorios.repositorio_personal.__init__()
    repositorios.repositorio_citas.__init__()
    repositorios.repositorio_movimientos.__init__()


class BusquedaEnComboTests(unittest.TestCase):
    OPCIONES = [
        "PAC-0001 · Jessica Cisley Ramírez",
        "PAC-0002 · Mario López Treviño",
        "PAC-0003 · Ana Ramírez Soto",
    ]

    def test_normalizar_quita_acentos_y_mayusculas(self):
        self.assertEqual(normalizar("  JÉSSICA   Ramírez "), "jessica ramirez")

    def test_busca_por_nombre_sin_acentos(self):
        self.assertEqual(filtrar_opciones(self.OPCIONES, "trevino"),
                         ["PAC-0002 · Mario López Treviño"])

    def test_busca_por_folio(self):
        self.assertEqual(filtrar_opciones(self.OPCIONES, "0003"),
                         ["PAC-0003 · Ana Ramírez Soto"])

    def test_varias_palabras_deben_coincidir_todas(self):
        self.assertEqual(filtrar_opciones(self.OPCIONES, "ramirez ana"),
                         ["PAC-0003 · Ana Ramírez Soto"])

    def test_texto_vacio_devuelve_todo(self):
        self.assertEqual(filtrar_opciones(self.OPCIONES, "  "), self.OPCIONES)

    def test_sin_coincidencias(self):
        self.assertEqual(filtrar_opciones(self.OPCIONES, "zzz"), [])


class EntradasSoloNumerosTests(unittest.TestCase):
    def test_fecha_acepta_formato_correcto(self):
        for texto in ("", "2", "21/", "21/11/", "21/11/2026"):
            self.assertTrue(es_fecha_parcial(texto), texto)

    def test_fecha_rechaza_letras_simbolos_y_largos(self):
        for texto in ("a", "21-11", "21/11/2026x", "21//", "/", "123",
                      "21/111", "21/11/20266", "2'; DROP", "１２"):
            self.assertFalse(es_fecha_parcial(texto), texto)

    def test_hora_acepta_formato_correcto(self):
        for texto in ("", "0", "09:", "09:30", "9:30"):
            self.assertTrue(es_hora_parcial(texto), texto)

    def test_hora_rechaza_letras_y_simbolos(self):
        for texto in ("a", "9.30", "09:30:00", "093", ":", "09::", "9 30"):
            self.assertFalse(es_hora_parcial(texto), texto)

    def test_texto_pegado_sin_separadores_se_acomoda(self):
        self.assertEqual(acomodar_por_partes("21112026", "/", (2, 2, 4)), "21/11/2026")
        self.assertEqual(acomodar_por_partes("211", "/", (2, 2, 4)), "21/1")
        self.assertEqual(acomodar_por_partes("0930", ":", (2, 2)), "09:30")
        self.assertIsNone(acomodar_por_partes("21a1", "/", (2, 2, 4)))
        self.assertIsNone(acomodar_por_partes("123456789", "/", (2, 2, 4)))

    def test_numero_solo_digitos_y_maximo(self):
        self.assertTrue(es_numero_parcial("", 2))
        self.assertTrue(es_numero_parcial("12", 2))
        self.assertFalse(es_numero_parcial("123", 2))
        self.assertFalse(es_numero_parcial("1a", 2))
        self.assertFalse(es_numero_parcial("-1", 2))


class AgendaValidacionesTests(unittest.TestCase):
    def setUp(self):
        reiniciar_repositorios()
        self.controlador = ControladorCitas()

    def agendar(self, consultorio="", id_personal=3, id_paciente=1,
                fecha="10/12/2026", hora="09:00"):
        return self.controlador.agendar_cita(
            id_paciente, id_personal, "Sesión individual de psicología",
            fecha, hora, consultorio, "Presencial",
        )

    def test_consultorio_numerico_se_guarda_como_en_la_bd(self):
        cita = self.agendar(consultorio="2")
        self.assertEqual(cita.consultorio, "Consultorio 2")

    def test_consultorio_vacio_es_opcional(self):
        self.assertEqual(self.agendar(consultorio="").consultorio, "")

    def test_consultorio_con_letras_o_simbolos_se_rechaza(self):
        for valor in ("A", "2b", "-1", "0", "100", "<script>", "１"):
            with self.assertRaises(DatoInvalido, msg=valor):
                self.agendar(consultorio=valor)

    def test_fecha_y_hora_vacias_dan_campo_obligatorio(self):
        with self.assertRaises(CampoVacio):
            self.agendar(fecha="")
        with self.assertRaises(CampoVacio):
            self.agendar(hora="")

    def test_fecha_imposible_se_rechaza(self):
        with self.assertRaises(DatoInvalido):
            self.agendar(fecha="31/02/2026")

    def test_hora_imposible_se_rechaza(self):
        with self.assertRaises(DatoInvalido):
            self.agendar(hora="25:00")

    def test_administracion_y_recepcion_no_son_profesionales(self):
        puestos = {p.puesto for p in self.controlador.listar_personal()}
        self.assertNotIn("Administración", puestos)
        self.assertNotIn("Recepción", puestos)
        with self.assertRaises(DatoInvalido):
            self.agendar(id_personal=1)  # EMP-001 es Administración

    def test_no_se_agenda_con_profesional_dado_de_baja(self):
        ControladorPersonal().dar_de_baja_personal(3, "Renuncia", ADMIN)
        with self.assertRaises(DatoInvalido):
            self.agendar(id_personal=3)

    def test_tabla_muestra_nombres_aunque_esten_de_baja(self):
        ControladorPersonal().dar_de_baja_personal(3, "Renuncia", ADMIN)
        _, personal = self.controlador.nombres_para_tabla()
        self.assertIn(3, personal)


class HistorialMovimientosTests(unittest.TestCase):
    def setUp(self):
        reiniciar_repositorios()
        self.personal = ControladorPersonal()
        self.pacientes = ControladorPacientes()
        self.historial = ControladorMovimientos()

    def test_baja_de_personal_exige_motivo(self):
        with self.assertRaises(CampoVacio):
            self.personal.dar_de_baja_personal(3, "   ", ADMIN)
        self.assertTrue(self.personal.obtener_personal(3).esta_activo)
        self.assertEqual(self.historial.listar(), [])

    def test_baja_de_personal_queda_en_historial_sin_borrarse(self):
        self.personal.dar_de_baja_personal(3, "Renuncia voluntaria", ADMIN)

        empleado = self.personal.obtener_personal(3)
        self.assertIsNotNone(empleado)          # no se borró
        self.assertFalse(empleado.esta_activo)  # solo se marcó Baja

        movimiento = self.historial.listar()[0]
        self.assertEqual(movimiento.accion, "BAJA")
        self.assertEqual(movimiento.modulo, "Personal")
        self.assertEqual(movimiento.referencia, "EMP-003")
        self.assertEqual(movimiento.descripcion, "Renuncia voluntaria")
        self.assertEqual(movimiento.nombre_usuario, "Marcela Ibarra Soto")

    def test_motivo_demasiado_largo_se_rechaza(self):
        with self.assertRaises(DatoInvalido):
            self.personal.dar_de_baja_personal(3, "x" * 201, ADMIN)

    def test_no_se_puede_dar_de_baja_dos_veces(self):
        self.personal.dar_de_baja_personal(3, "Renuncia", ADMIN)
        with self.assertRaises(DatoInvalido):
            self.personal.dar_de_baja_personal(3, "Otra vez", ADMIN)

    def test_baja_de_paciente_queda_en_historial(self):
        self.pacientes.dar_de_baja_paciente(1, "Se mudó de ciudad", ADMIN)
        movimientos = self.historial.listar(modulo="Pacientes")
        self.assertEqual(len(movimientos), 1)
        self.assertEqual(movimientos[0].referencia, "PAC-0001")

    def test_alta_y_edicion_tambien_se_registran(self):
        empleado = self.personal.registrar_personal(
            "Luis", "Macías Salas", "Recepción", "Empleado", usuario=ADMIN)
        self.personal.actualizar_personal(
            empleado.id_personal, "Luis", "Macías Salas", "Administración",
            "Empleado", usuario=ADMIN)
        acciones = [m.accion for m in self.historial.listar()]
        self.assertEqual(acciones, ["EDICIÓN", "ALTA"])  # el más reciente primero
        self.assertIn("puesto", self.historial.listar()[0].descripcion)

    def test_guardar_sin_cambios_no_ensucia_el_historial(self):
        e = self.personal.obtener_personal(2)
        self.personal.actualizar_personal(
            2, e.nombre, e.apellidos, e.puesto, e.tipo_vinculacion, usuario=ADMIN)
        self.assertEqual(self.historial.listar(), [])

    def test_filtros_por_accion_y_texto(self):
        self.personal.dar_de_baja_personal(3, "Renuncia", ADMIN)
        self.pacientes.dar_de_baja_paciente(2, "Cambio de clínica", ADMIN)
        self.assertEqual(len(self.historial.listar(accion="BAJA")), 2)
        self.assertEqual(len(self.historial.listar(accion="ALTA")), 0)
        self.assertEqual(len(self.historial.listar(texto="clinica")), 1)  # sin acento

    def test_reactivar_desde_historial(self):
        self.personal.dar_de_baja_personal(3, "Renuncia", ADMIN)
        baja = self.historial.listar()[0]
        self.assertTrue(self.historial.esta_dado_de_baja(baja))

        self.historial.reactivar(baja.id_movimiento, "Regresó", ADMIN)

        self.assertTrue(self.personal.obtener_personal(3).esta_activo)
        self.assertEqual(self.historial.listar()[0].accion, "REACTIVACIÓN")
        self.assertFalse(self.historial.esta_dado_de_baja(baja))

    def test_no_reactiva_si_otro_activo_tiene_la_cedula(self):
        self.personal.dar_de_baja_personal(3, "Renuncia", ADMIN)
        self.personal.registrar_personal(
            "Otro", "Terapeuta", "Terapeuta", "Empleado", "CED-100003", usuario=ADMIN)
        baja = self.historial.listar(accion="BAJA")[0]
        with self.assertRaises(DatoInvalido):
            self.historial.reactivar(baja.id_movimiento, "", ADMIN)

    def test_solo_se_reactiva_desde_una_baja(self):
        self.personal.registrar_personal(
            "Luis", "Macías", "Recepción", "Empleado", usuario=ADMIN)
        alta = self.historial.listar()[0]
        with self.assertRaises(DatoInvalido):
            self.historial.reactivar(alta.id_movimiento, "", ADMIN)


class RepositorioMovimientosTests(unittest.TestCase):
    def test_sin_usuario_aparece_como_sistema(self):
        repo = RepositorioMovimientos()
        m = repo.registrar("BAJA", "personal", 3, "EMP-003", "Andrés Villa Ruiz", "x")
        self.assertEqual(m.nombre_usuario, "Sistema")
        self.assertIsNone(m.id_usuario)


if __name__ == "__main__":
    unittest.main()
