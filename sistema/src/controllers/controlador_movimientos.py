"""
Controlador del Historial de movimientos.

Sirve a la pantalla "Historial": lista los movimientos con filtros y
permite REACTIVAR a un empleado o paciente que se dio de baja (como
nunca se borra nada, la baja se puede deshacer y eso también queda
registrado).

La reactivación no se hace aquí: se le pide al controlador del módulo
correspondiente (Personal o Pacientes), que es quien conoce sus reglas
(por ejemplo, que la cédula no esté repetida).
"""

from src.controllers.controlador_pacientes import ControladorPacientes
from src.controllers.controlador_personal import ControladorPersonal
from src.exceptions.errores import DatoInvalido
from src.models.movimiento import ACCIONES, MODULOS

TODOS = "Todos"


class ControladorMovimientos:

    def __init__(self, repositorios):
        self.repositorio = repositorios.movimientos
        self.controlador_personal = ControladorPersonal(
            repositorios.personal, repositorios.movimientos,
        )
        self.controlador_pacientes = ControladorPacientes(
            repositorios.pacientes, repositorios.movimientos,
        )

    # ---------- datos para los filtros de la vista ----------

    @staticmethod
    def opciones_modulo():
        return [TODOS] + list(MODULOS.values())

    @staticmethod
    def opciones_accion():
        return [TODOS] + list(ACCIONES)

    # ---------- consultas ----------

    def listar(self, modulo=TODOS, accion=TODOS, texto=""):
        tabla = next((t for t, nombre in MODULOS.items() if nombre == modulo), None)
        accion = None if accion in (TODOS, "", None) else accion
        movimientos = self.repositorio.listar(tabla=tabla, texto=texto)
        # Solo movimientos de Pacientes y Personal: la bitácora también
        # guarda inicios de sesión, citas o notas, que no van en esta pantalla.
        return [
            m for m in movimientos
            if m.tabla in MODULOS and (accion is None or m.accion == accion)
        ]

    def obtener(self, id_movimiento):
        return self.repositorio.buscar_por_id(id_movimiento)

    def esta_dado_de_baja(self, movimiento):
        """¿El registro de ese movimiento sigue dado de baja HOY?"""
        registro = self._buscar_registro(movimiento)
        return registro is not None and not registro.esta_activo

    # ---------- acciones ----------

    def reactivar(self, id_movimiento, motivo="", usuario=None):
        movimiento = self.repositorio.buscar_por_id(id_movimiento)
        if movimiento is None:
            raise DatoInvalido("Selecciona un movimiento de la tabla primero.")
        if not movimiento.es_baja:
            raise DatoInvalido("Solo se puede reactivar desde un movimiento de BAJA.")
        if movimiento.tabla == "personal":
            return self.controlador_personal.reactivar_personal(
                movimiento.id_registro, motivo, usuario)
        if movimiento.tabla == "pacientes":
            return self.controlador_pacientes.reactivar_paciente(
                movimiento.id_registro, motivo, usuario)
        raise DatoInvalido("Ese tipo de registro no se puede reactivar.")

    def _buscar_registro(self, movimiento):
        if movimiento.tabla == "personal":
            return self.controlador_personal.obtener_personal(movimiento.id_registro)
        if movimiento.tabla == "pacientes":
            return self.controlador_pacientes.obtener_paciente(movimiento.id_registro)
        return None
