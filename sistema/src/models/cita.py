"""
Modelo de la Cita.

Representa un registro de la tabla `citas` del esquema `clinica` (A09):
folio, paciente, profesional asignado, servicio, consultorio, modalidad,
fecha/hora y estado. `id_cita_origen` solo se usa cuando la cita viene de
una reprogramación.
"""

ESTADOS = (
    "pendiente",
    "confirmada",
    "completada",
    "cancelada",
    "no_asistio",
    "reprogramada",
)

# Estados que SÍ deben contar para detectar traslape de horario de un
# profesional (una cita cancelada o a la que no se presentó el paciente
# ya no ocupa esa hora).
ESTADOS_QUE_OCUPAN_AGENDA = ("pendiente", "confirmada", "completada", "reprogramada")

MODALIDADES = ("Presencial", "En línea")


class Cita:

    def __init__(self, id_cita, folio, id_paciente, id_personal, id_servicio,
                 fecha, hora_inicio, hora_fin, consultorio="",
                 modalidad="Presencial", estado="pendiente",
                 motivo_cancelacion="", id_cita_origen=None):
        self.__id_cita = id_cita
        self.__folio = folio
        self.__id_paciente = id_paciente
        self.__id_personal = id_personal
        self.__id_servicio = id_servicio
        self.__fecha = fecha              # objeto date
        self.__hora_inicio = hora_inicio  # objeto time
        self.__hora_fin = hora_fin        # objeto time
        self.__consultorio = consultorio
        self.__modalidad = modalidad
        self.__estado = estado
        self.__motivo_cancelacion = motivo_cancelacion
        self.__id_cita_origen = id_cita_origen

    @property
    def id_cita(self):
        return self.__id_cita

    @property
    def folio(self):
        return self.__folio

    @property
    def numero(self):
        """'CIT-000012' -> '12': el número de la cita sin prefijo ni ceros."""
        digitos = "".join(c for c in str(self.__folio or "") if c.isdigit())
        return str(int(digitos)) if digitos else str(self.__folio or "")

    @property
    def id_paciente(self):
        return self.__id_paciente

    @property
    def id_personal(self):
        return self.__id_personal

    @property
    def id_servicio(self):
        return self.__id_servicio

    @property
    def fecha(self):
        return self.__fecha

    @property
    def fecha_texto(self):
        return self.__fecha.strftime("%d/%m/%Y")

    @property
    def hora_inicio(self):
        return self.__hora_inicio

    @property
    def hora_fin(self):
        return self.__hora_fin

    @property
    def horario_texto(self):
        return f"{self.__hora_inicio.strftime('%H:%M')} - {self.__hora_fin.strftime('%H:%M')}"

    @property
    def consultorio(self):
        return self.__consultorio

    @property
    def modalidad(self):
        return self.__modalidad

    @property
    def estado(self):
        return self.__estado

    @property
    def motivo_cancelacion(self):
        return self.__motivo_cancelacion

    @property
    def id_cita_origen(self):
        return self.__id_cita_origen

    @property
    def ocupa_agenda(self):
        return self.__estado in ESTADOS_QUE_OCUPAN_AGENDA

    def cambiar_estado(self, nuevo_estado, motivo_cancelacion=""):
        self.__estado = nuevo_estado
        if nuevo_estado == "cancelada":
            self.__motivo_cancelacion = motivo_cancelacion
