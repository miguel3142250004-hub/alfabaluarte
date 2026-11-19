"""
Repositorio de Citas.

Mientras no se conecta PostgreSQL, guardamos las citas en una lista en
memoria. Empieza vacío (a diferencia de Personal, aquí no hay datos de
ejemplo porque las citas las va creando quien use el sistema).

La regla importante que vive aquí es la de TRASLAPE (A10: "aviso ámbar de
traslape"): un mismo profesional no puede tener dos citas que se crucen
en horario el mismo día.
"""

from src.models.cita import ESTADOS_QUE_OCUPAN_AGENDA


class TraslapeDeHorarioError(Exception):
    """El profesional ya tiene otra cita que se cruza en ese horario."""


class RepositorioCitas:

    def __init__(self):
        self._citas = []
        self._siguiente_id = 1
        self._siguiente_folio = 1

    def listar(self, fecha=None):
        citas = list(self._citas)
        if fecha is not None:
            citas = [c for c in citas if c.fecha == fecha]
        return sorted(citas, key=lambda c: (c.fecha, c.hora_inicio))

    def buscar_por_id(self, id_cita):
        for c in self._citas:
            if c.id_cita == id_cita:
                return c
        return None

    def existe_traslape(self, id_personal, fecha, hora_inicio, hora_fin,
                          excluir_id=None):
        """True si el profesional ya tiene, ese mismo día, una cita vigente
        cuyo horario se cruza con [hora_inicio, hora_fin)."""
        for c in self._citas:
            if c.id_cita == excluir_id:
                continue
            if c.id_personal != id_personal or c.fecha != fecha:
                continue
            if c.estado not in ESTADOS_QUE_OCUPAN_AGENDA:
                continue
            si_se_cruzan = hora_inicio < c.hora_fin and c.hora_inicio < hora_fin
            if si_se_cruzan:
                return True
        return False

    def agregar(self, id_paciente, id_personal, id_servicio, fecha,
                hora_inicio, hora_fin, consultorio="", modalidad="Presencial"):
        from src.models.cita import Cita

        if self.existe_traslape(id_personal, fecha, hora_inicio, hora_fin):
            raise TraslapeDeHorarioError(
                "El profesional ya tiene otra cita que se cruza con ese horario."
            )
        folio = f"CIT-{self._siguiente_folio:06d}"
        cita = Cita(
            self._siguiente_id, folio, id_paciente, id_personal, id_servicio,
            fecha, hora_inicio, hora_fin, consultorio, modalidad,
        )
        self._citas.append(cita)
        self._siguiente_id += 1
        self._siguiente_folio += 1
        return cita

    def cambiar_estado(self, id_cita, nuevo_estado, motivo_cancelacion=""):
        cita = self.buscar_por_id(id_cita)
        if cita is not None:
            cita.cambiar_estado(nuevo_estado, motivo_cancelacion)
        return cita
