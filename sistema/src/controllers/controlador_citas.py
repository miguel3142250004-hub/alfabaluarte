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
# Consultorio: letras, números, espacios y . - # / (máx. 40, como la BD).
RE_CONSULTORIO = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 .#/\-]{1,40}$")
# Si la cita no tiene servicio, dura esto:
DURACION_SIN_SERVICIO_MIN = 60
# Estados en los que una cita todavía se puede modificar.
ESTADOS_EDITABLES = ("pendiente", "confirmada", "reprogramada")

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

    def listar_consultorios(self):
        return self.repositorio.listar_consultorios()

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
        """Acepta nombres como 'Psicoterapia A' o 'Cubículo 3'.

        Si solo se escribe un número ('2'), se guarda como 'Consultorio 2',
        igual que los datos que ya existen en la BD. Vacío = sin consultorio.
        """
        texto = " ".join((texto or "").split())
        if not texto:
            return ""
        if not RE_CONSULTORIO.match(texto):
            raise DatoInvalido(
                "El consultorio solo admite letras, números, espacios y . - # / "
                "(máximo 40 caracteres)."
            )
        if texto.isdigit():
            return f"Consultorio {int(texto)}"
        return texto

    # ---------- operaciones ----------

    def listar_citas(self, fecha_texto="", id_personal=None, id_paciente=None):
        """Filtra por fecha, profesional y/o paciente (cualquiera puede ir vacío)."""
        fecha = self._fecha_desde_texto(fecha_texto) if fecha_texto.strip() else None
        return self.repositorio.listar(fecha, id_personal, id_paciente)

    def _validar_datos_cita(self, id_paciente, id_personal, nombre_servicio,
                            fecha_texto, hora_inicio_texto, consultorio):
        """Reglas comunes a agendar y editar. Devuelve los datos ya listos
        para el repositorio: (id_servicio, fecha, hora_inicio, hora_fin,
        consultorio)."""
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

        # El servicio es opcional: sin servicio la cita dura
        # DURACION_SIN_SERVICIO_MIN minutos.
        servicio = None
        if (nombre_servicio or "").strip():
            servicio = self.repositorio_servicios.buscar_por_nombre(nombre_servicio)
            if servicio is None:
                raise DatoInvalido("El servicio elegido no existe.")
        duracion = (
            servicio.duracion_minutos if servicio else DURACION_SIN_SERVICIO_MIN
        )

        if not (fecha_texto or "").strip():
            raise CampoVacio("fecha")
        if not (hora_inicio_texto or "").strip():
            raise CampoVacio("hora de inicio")
        fecha = self._fecha_desde_texto(fecha_texto)
        hora_inicio = self._hora_desde_texto(hora_inicio_texto)
        consultorio = self._consultorio_desde_texto(consultorio)

        inicio_dt = datetime.combine(fecha, hora_inicio)
        fin_dt = inicio_dt + timedelta(minutes=duracion)
        if fin_dt.date() != fecha:
            raise DatoInvalido("La cita debe terminar el mismo día.")
        return (
            servicio.id_servicio if servicio else None,
            fecha, hora_inicio, fin_dt.time(), consultorio,
        )

    def agendar_cita(self, id_paciente, id_personal, nombre_servicio,
                       fecha_texto, hora_inicio_texto, consultorio="",
                       modalidad="Presencial"):
        id_servicio, fecha, hora_inicio, hora_fin, consultorio = (
            self._validar_datos_cita(
                id_paciente, id_personal, nombre_servicio,
                fecha_texto, hora_inicio_texto, consultorio,
            )
        )
        try:
            return self.repositorio.agregar(
                id_paciente, id_personal, id_servicio, fecha,
                hora_inicio, hora_fin, consultorio, modalidad,
            )
        except TraslapeDeHorarioError as error:
            raise DatoInvalido(str(error))

    def obtener_cita(self, id_cita):
        return self.repositorio.buscar_por_id(id_cita)

    @staticmethod
    def se_puede_editar(cita):
        """Solo se editan citas que todavía no pasan: pendientes,
        confirmadas o reprogramadas."""
        return cita is not None and cita.estado in ESTADOS_EDITABLES

    def editar_cita(self, id_cita, id_paciente, id_personal, nombre_servicio,
                    fecha_texto, hora_inicio_texto, consultorio="",
                    modalidad="Presencial"):
        cita = self.repositorio.buscar_por_id(id_cita)
        if cita is None:
            raise DatoInvalido("Selecciona una cita de la tabla primero.")
        if not self.se_puede_editar(cita):
            raise DatoInvalido(
                f"Una cita \"{cita.estado}\" ya no se puede modificar."
            )
        id_servicio, fecha, hora_inicio, hora_fin, consultorio = (
            self._validar_datos_cita(
                id_paciente, id_personal, nombre_servicio,
                fecha_texto, hora_inicio_texto, consultorio,
            )
        )
        try:
            return self.repositorio.actualizar(
                id_cita, id_paciente, id_personal, id_servicio, fecha,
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
