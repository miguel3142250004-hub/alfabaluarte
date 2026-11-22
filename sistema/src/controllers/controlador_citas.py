"""
Controlador de Agenda (Citas).

Reglas de negocio: fecha y horas con formato válido, hora_fin > hora_inicio
(se calcula sola a partir de la duración del servicio elegido), el
paciente/profesional/servicio deben existir, y NO debe haber traslape de
horario para el mismo profesional (A10: "aviso ámbar de traslape"). La
vista nunca valida nada por su cuenta.
"""

from datetime import datetime, timedelta

from src.exceptions.errores import CampoVacio, DatoInvalido
from src.repositories.repositorio_citas import RepositorioCitas, TraslapeDeHorarioError
from src.repositories.repositorio_servicios import RepositorioServicios

# Mismo repositorio que ya usa el módulo de Pacientes: así Agenda muestra
# siempre la misma lista de pacientes, sin duplicar datos.
from src.repositories.repositorio_pacientes import RepositorioPacientes
from src.repositories.repositorio_personal import RepositorioPersonal


class ControladorCitas:

    def __init__(self):
        self.repositorio = RepositorioCitas()
        self.repositorio_servicios = RepositorioServicios()
        self.repositorio_pacientes = RepositorioPacientes()
        self.repositorio_personal = RepositorioPersonal()

    # ---------- datos para los combos de la vista ----------

    def listar_pacientes(self):
        return self.repositorio_pacientes.listar()

    def listar_personal(self):
        return self.repositorio_personal.listar()

    def listar_servicios(self):
        return self.repositorio_servicios.listar()

    # ---------- validaciones ----------

    @staticmethod
    def _fecha_desde_texto(texto):
        try:
            return datetime.strptime(texto.strip(), "%d/%m/%Y").date()
        except ValueError:
            raise DatoInvalido(
                "Fecha no válida. Usa el formato dd/mm/aaaa, por ejemplo 21/11/2026."
            )

    @staticmethod
    def _hora_desde_texto(texto):
        try:
            return datetime.strptime(texto.strip(), "%H:%M").time()
        except ValueError:
            raise DatoInvalido(
                "Hora no válida. Usa el formato HH:MM de 24 horas, por ejemplo 09:30."
            )

    # ---------- operaciones ----------

    def listar_citas(self, fecha_texto=""):
        fecha = self._fecha_desde_texto(fecha_texto) if fecha_texto.strip() else None
        return self.repositorio.listar(fecha)

    def agendar_cita(self, id_paciente, id_personal, nombre_servicio,
                       fecha_texto, hora_inicio_texto, consultorio="",
                       modalidad="Presencial"):
        # CampoVacio recibe el NOMBRE del campo y arma el mensaje ella sola
        # (mismo criterio que Pacientes y Personal).
        if id_paciente is None:
            raise CampoVacio("paciente")
        if id_personal is None:
            raise CampoVacio("profesional")

        servicio = self.repositorio_servicios.buscar_por_nombre(nombre_servicio)
        if servicio is None:
            raise CampoVacio("servicio")

        fecha = self._fecha_desde_texto(fecha_texto)
        hora_inicio = self._hora_desde_texto(hora_inicio_texto)

        inicio_dt = datetime.combine(fecha, hora_inicio)
        hora_fin = (inicio_dt + timedelta(minutes=servicio.duracion_minutos)).time()

        try:
            return self.repositorio.agregar(
                id_paciente, id_personal, servicio.id_servicio, fecha,
                hora_inicio, hora_fin, consultorio.strip(), modalidad,
            )
        except TraslapeDeHorarioError as error:
            raise DatoInvalido(str(error))

    def cancelar_cita(self, id_cita, motivo):
        if not motivo.strip():
            raise CampoVacio("motivo de la cancelación")
        return self.repositorio.cambiar_estado(id_cita, "cancelada", motivo.strip())

    def marcar_estado(self, id_cita, nuevo_estado):
        return self.repositorio.cambiar_estado(id_cita, nuevo_estado)
