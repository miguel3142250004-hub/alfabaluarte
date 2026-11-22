"""
Controlador de la pantalla de Inicio.

Junta los datos de Pacientes, Personal y Agenda y los entrega ya listos
para que la vista solo los dibuje. Toda la logica del Inicio vive aqui,
la vista no calcula nada (misma regla que en los demas modulos).
"""

from dataclasses import dataclass, field
from datetime import datetime, time

from src.config.repositorios import (
    repositorio_citas,
    repositorio_pacientes,
    repositorio_personal,
)

HORA_APERTURA = 9
HORA_CIERRE = 18
MINUTOS_POR_BLOQUE = 60

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


TEXTO_ESTADO = {
    "pendiente": "Pendiente",
    "confirmada": "Confirmada",
    "completada": "Completada",
    "reprogramada": "Reprogramada",
    "cancelada": "Cancelada",
    "no_asistio": "No asistió",
}


@dataclass
class Tarjeta:
    titulo: str
    valor: str


@dataclass
class FilaCita:
    hora: str
    paciente: str
    especialista: str
    estado: str


@dataclass
class Acceso:
    texto: str
    clave: str


@dataclass
class ResumenInicio:
    descripcion: str
    titulo_tabla: str
    tarjetas: list = field(default_factory=list)
    citas: list = field(default_factory=list)
    accesos: list = field(default_factory=list)
    puede_crear_cita: bool = True


def fecha_en_texto(dia):
    return f"{DIAS[dia.weekday()].capitalize()} {dia.day} de {MESES[dia.month - 1]} de {dia.year}"


class ControladorInicio:

    def __init__(self):
        self.repositorio_citas = repositorio_citas
        self.repositorio_pacientes = repositorio_pacientes
        self.repositorio_personal = repositorio_personal

    def resumen(self, usuario, ahora=None):
        ahora = ahora or datetime.now()
        if usuario.rol == "profesional":
            return self._resumen_profesional(usuario, ahora)
        return self._resumen_general(usuario, ahora)

    def _resumen_general(self, usuario, ahora):
        hoy = ahora.date()
        citas_hoy = self._citas_que_ocupan(hoy)

        tarjetas = [
            Tarjeta("Citas de hoy", str(len(citas_hoy))),
            Tarjeta("Pacientes activos", str(len(self.repositorio_pacientes.listar()))),
        ]
        accesos = [Acceso("Registrar paciente", "pacientes"),
                   Acceso("Abrir agenda", "citas")]

        if usuario.es_administrador:
            tarjetas.append(Tarjeta("Personal activo",
                                    str(len(self.repositorio_personal.listar()))))
            accesos.append(Acceso("Administrar personal", "personal"))

        tarjetas.append(Tarjeta("Horarios libres hoy",
                                str(self._horarios_libres(hoy, ahora, citas_hoy))))
        return ResumenInicio(
            descripcion=f"Resumen operativo del día · {fecha_en_texto(hoy)}",
            titulo_tabla="Próximas citas del día",
            tarjetas=tarjetas,
            citas=self._filas(citas_hoy),
            accesos=accesos,
            puede_crear_cita=True,
        )

    def _resumen_profesional(self, usuario, ahora):
        hoy = ahora.date()
        id_personal = self._id_personal_de(usuario)
        mias = [c for c in self._citas_que_ocupan(hoy) if c.id_personal == id_personal]

        pendientes = sum(1 for c in mias if c.estado == "pendiente")
        por_atender = [c for c in mias
                       if c.hora_inicio > ahora.time() and c.estado != "completada"]
        siguiente = por_atender[0].hora_inicio.strftime("%H:%M") if por_atender else "—"

        return ResumenInicio(
            descripcion=f"Resumen de tu día · {fecha_en_texto(hoy)}",
            titulo_tabla="Mis citas de hoy",
            tarjetas=[Tarjeta("Mis citas de hoy", str(len(mias))),
                      Tarjeta("Pendientes de confirmar", str(pendientes)),
                      Tarjeta("Siguiente cita", siguiente)],
            citas=self._filas(mias),
            accesos=[Acceso("Abrir mi agenda", "citas")],
            puede_crear_cita=False,
        )

    def _id_personal_de(self, usuario):
        for persona in self.repositorio_personal.listar():
            if persona.nombre_completo.strip().lower() == usuario.nombre_completo.strip().lower():
                return persona.id_personal
        return None

    def _citas_que_ocupan(self, dia):
        return [c for c in self.repositorio_citas.listar(dia) if c.ocupa_agenda]

    def _filas(self, citas, limite=8):
        filas = []
        for cita in citas[:limite]:
            paciente = self.repositorio_pacientes.buscar_por_id(cita.id_paciente)
            profesional = self.repositorio_personal.buscar_por_id(cita.id_personal)
            filas.append(FilaCita(
                hora=cita.hora_inicio.strftime("%H:%M"),
                paciente=paciente.nombre_completo if paciente else "—",
                especialista=profesional.nombre_completo if profesional else "—",
                estado=TEXTO_ESTADO.get(cita.estado, cita.estado),
            ))
        return filas

    def _horarios_libres(self, dia, ahora, citas_del_dia):
        total = 0
        for persona in self.repositorio_personal.listar():
            if not persona.requiere_cedula:
                continue
            ocupadas = [c for c in citas_del_dia if c.id_personal == persona.id_personal]
            minuto = HORA_APERTURA * 60
            while minuto + MINUTOS_POR_BLOQUE <= HORA_CIERRE * 60:
                inicio = time(minuto // 60, minuto % 60)
                fin_minuto = minuto + MINUTOS_POR_BLOQUE
                fin = time(fin_minuto // 60, fin_minuto % 60)
                ya_paso = dia == ahora.date() and inicio <= ahora.time()
                choca = any(inicio < c.hora_fin and c.hora_inicio < fin for c in ocupadas)
                if not ya_paso and not choca:
                    total += 1
                minuto += MINUTOS_POR_BLOQUE
        return total