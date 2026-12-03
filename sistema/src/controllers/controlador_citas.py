"""
Controlador de Agenda (Citas).

Reglas de negocio: fecha y horas con formato válido, hora_fin > hora_inicio
(se calcula sola a partir de la duración del servicio elegido), el
paciente/profesional/servicio deben existir, y NO debe haber traslape de
horario para el mismo profesional (A10: "aviso ámbar de traslape"). La
vista nunca valida nada por su cuenta.
"""

from datetime import datetime, timedelta
import re

from src.exceptions.errores import CampoVacio, DatoInvalido
from src.repositories.repositorio_citas import TraslapeDeHorarioError

# Puestos que NO atienden pacientes: no aparecen como "profesional".
PUESTOS_SIN_AGENDA = ("Administración", "Recepción")

RE_FECHA = re.compile(r"^\d{2}/\d{2}/\d{4}$")
RE_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

class ControladorCitas:

    def __init__(
        self,
        repositorio_citas,
        repositorio_pacientes,
        repositorio_personal,
        repositorio_servicios,
    ):
        self.repositorio = repositorio_citas
        self.repositorio_servicios = repositorio_servicios
        self.repositorio_pacientes = repositorio_pacientes
        self.repositorio_personal = repositorio_personal
    # ---------- datos para los combos de la vista ----------

    def listar_pacientes(self):
        return self.repositorio_pacientes.listar()

    def listar_personal(self):
        """Solo personal activo que atiende pacientes (no Administración
        ni Recepción)."""
        return [p for p in self.repositorio_personal.listar()
                if p.puesto not in PUESTOS_SIN_AGENDA]

    def nombres_para_tabla(self):
        """Pacientes y personal INCLUYENDO bajas, para que las citas viejas
        sigan mostrando el nombre aunque esa persona ya se haya dado de baja."""
        pacientes = self.repositorio_pacientes.listar(incluir_bajas=True)
        personal = self.repositorio_personal.listar(incluir_bajas=True)
        return (
            {p.id_paciente: p for p in pacientes},
            {p.id_personal: p for p in personal},
        )

    def listar_servicios(self):
        return self.repositorio_servicios.listar()

    # ---------- validaciones ----------

    @staticmethod
    def _fecha_desde_texto(texto):
        texto = (texto or "").strip()
        if not RE_FECHA.fullmatch(texto):
            raise DatoInvalido(
                "Fecha no válida. Usa exactamente el formato dd/mm/aaaa, "
                "por ejemplo 21/11/2026."
            )
        try:
            return datetime.strptime(texto, "%d/%m/%Y").date()
        except ValueError:
            raise DatoInvalido(
                "Fecha no válida. Usa el formato dd/mm/aaaa, por ejemplo 21/11/2026."
            )

    @staticmethod
    def _hora_desde_texto(texto):
        texto = (texto or "").strip()
        if not RE_HORA.fullmatch(texto):
            raise DatoInvalido(
                "Hora no válida. Usa exactamente el formato HH:MM de 24 horas, "
                "por ejemplo 09:30."
            )
        return datetime.strptime(texto, "%H:%M").time()

    @staticmethod
    def _consultorio_desde_texto(texto):
        """'2' -> 'Consultorio 2' (como en la BD). Vacío = sin consultorio.

        Solo números del 1 al 99: así nadie puede guardar letras o
        símbolos aunque los pegue o se salte la pantalla.
        """
        texto = (texto or "").strip()
        if not texto:
            return ""
        if not (texto.isascii() and texto.isdigit()) or not 1 <= int(texto) <= 99:
            raise DatoInvalido(
                "El consultorio debe ser un número del 1 al 99, por ejemplo 2."
            )
        return f"Consultorio {int(texto)}"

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
        if id_paciente not in {p.id_paciente for p in self.listar_pacientes()}:
            raise DatoInvalido("El paciente elegido no existe o está dado de baja.")
        if id_personal not in {p.id_personal for p in self.listar_personal()}:
            raise DatoInvalido(
                "El profesional elegido no existe, está dado de baja "
                "o no atiende citas."
            )

        servicio = self.repositorio_servicios.buscar_por_nombre(nombre_servicio)
        if servicio is None:
            raise CampoVacio("servicio")

        if not (fecha_texto or "").strip():
            raise CampoVacio("fecha")
        if not (hora_inicio_texto or "").strip():
            raise CampoVacio("hora de inicio")
        fecha = self._fecha_desde_texto(fecha_texto)
        hora_inicio = self._hora_desde_texto(hora_inicio_texto)
        consultorio = self._consultorio_desde_texto(consultorio)

        inicio_dt = datetime.combine(fecha, hora_inicio)
        hora_fin = (inicio_dt + timedelta(minutes=servicio.duracion_minutos)).time()

        try:
            return self.repositorio.agregar(
                id_paciente, id_personal, servicio.id_servicio, fecha,
                hora_inicio, hora_fin, consultorio, modalidad,
            )
        except TraslapeDeHorarioError as error:
            raise DatoInvalido(str(error))

    def cancelar_cita(self, id_cita, motivo):
        if not motivo.strip():
            raise CampoVacio("motivo de la cancelación")
        return self.repositorio.cambiar_estado(id_cita, "cancelada", motivo.strip())

    def marcar_estado(self, id_cita, nuevo_estado):
        return self.repositorio.cambiar_estado(id_cita, nuevo_estado)
