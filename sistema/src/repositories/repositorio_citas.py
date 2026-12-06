"""Acceso persistente a citas y reglas de agenda."""

import psycopg

from src.models.cita import Cita, ESTADOS_QUE_OCUPAN_AGENDA


class TraslapeDeHorarioError(Exception):
    """El profesional ya tiene otra cita que se cruza en ese horario."""


class RepositorioCitas:
    _ESPACIO_BLOQUEO = 1464478794

    def __init__(self, fabrica_conexiones):
        self._fabrica_conexiones = fabrica_conexiones

    def listar_consultorios(self):
        """Nombres de consultorio que ya se han usado en alguna cita."""
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT DISTINCT consultorio
                    FROM clinica.citas
                    WHERE consultorio IS NOT NULL AND consultorio <> ''
                    ORDER BY consultorio
                    """
                )
                return [fila[0] for fila in cursor.fetchall()]

    @staticmethod
    def _desde_fila(fila):
        return Cita(
            fila[0],
            fila[1],
            fila[2],
            fila[3],
            fila[4],
            fila[5],
            fila[6],
            fila[7],
            fila[8] or "",
            fila[9],
            fila[10],
            fila[11] or "",
            fila[12],
        )

    @staticmethod
    def _consulta():
        return """
            SELECT id_cita, folio, id_paciente, id_personal, id_servicio,
                   fecha, hora_inicio, hora_fin, consultorio, modalidad,
                   estado, motivo_cancelacion, id_cita_origen
            FROM clinica.citas
        """

    @staticmethod
    def _existe_traslape(cursor, id_personal, fecha, hora_inicio, hora_fin,
                         excluir_id=None):
        estados = tuple(ESTADOS_QUE_OCUPAN_AGENDA)
        marcadores = ", ".join(["%s"] * len(estados))
        cursor.execute(
            f"""
            SELECT 1
            FROM clinica.citas
            WHERE id_personal = %s
              AND fecha = %s
              AND estado IN ({marcadores})
              AND hora_inicio < %s
              AND hora_fin > %s
              AND (%s::integer IS NULL OR id_cita <> %s)
            LIMIT 1
            """,
            (
                id_personal,
                fecha,
                *estados,
                hora_fin,
                hora_inicio,
                excluir_id,
                excluir_id,
            ),
        )
        return cursor.fetchone() is not None

    def listar(self, fecha=None, id_personal=None, id_paciente=None):
        """Citas ordenadas por fecha y hora, con filtros opcionales."""
        consulta = self._consulta()
        condiciones, parametros = [], []
        for columna, valor in (("fecha", fecha), ("id_personal", id_personal),
                               ("id_paciente", id_paciente)):
            if valor is not None:
                condiciones.append(f"{columna} = %s")
                parametros.append(valor)
        if condiciones:
            consulta += " WHERE " + " AND ".join(condiciones)
        consulta += " ORDER BY fecha, hora_inicio"
        parametros = tuple(parametros)
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, parametros)
                return [self._desde_fila(fila) for fila in cursor.fetchall()]

    def buscar_por_id(self, id_cita):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    self._consulta() + " WHERE id_cita = %s",
                    (id_cita,),
                )
                fila = cursor.fetchone()
        return self._desde_fila(fila) if fila is not None else None

    def existe_traslape(self, id_personal, fecha, hora_inicio, hora_fin,
                        excluir_id=None):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                return self._existe_traslape(
                    cursor,
                    id_personal,
                    fecha,
                    hora_inicio,
                    hora_fin,
                    excluir_id,
                )

    def agregar(self, id_paciente, id_personal, id_servicio, fecha,
                hora_inicio, hora_fin, consultorio="", modalidad="Presencial"):
        try:
            with self._fabrica_conexiones.conectar() as conexion:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_xact_lock(%s, %s)",
                        (self._ESPACIO_BLOQUEO, id_personal),
                    )
                    if self._existe_traslape(
                        cursor, id_personal, fecha, hora_inicio, hora_fin
                    ):
                        raise TraslapeDeHorarioError(
                            "El profesional ya tiene otra cita que se cruza con ese horario."
                        )
                    cursor.execute(
                        """
                        INSERT INTO clinica.citas
                            (id_paciente, id_personal, id_servicio, fecha,
                             hora_inicio, hora_fin, consultorio, modalidad)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id_cita, folio
                        """,
                        (
                            id_paciente,
                            id_personal,
                            id_servicio,
                            fecha,
                            hora_inicio,
                            hora_fin,
                            consultorio or None,
                            modalidad,
                        ),
                    )
                    id_cita, folio = cursor.fetchone()
        except psycopg.errors.UniqueViolation as error:
            if getattr(error.diag, "constraint_name", None) in (
                "ux_citas_personal",
                "ux_citas_paciente",
            ):
                raise TraslapeDeHorarioError(
                    "El horario solicitado ya está ocupado."
                ) from error
            raise
        return Cita(
            id_cita,
            folio,
            id_paciente,
            id_personal,
            id_servicio,
            fecha,
            hora_inicio,
            hora_fin,
            consultorio,
            modalidad,
        )

    def actualizar(self, id_cita, id_paciente, id_personal, id_servicio, fecha,
                   hora_inicio, hora_fin, consultorio="", modalidad="Presencial"):
        """Modifica los datos de una cita (no su estado).

        Usa el mismo candado y la misma revisión de traslape que `agregar`,
        excluyendo a la propia cita para que no choque consigo misma.
        """
        try:
            with self._fabrica_conexiones.conectar() as conexion:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_xact_lock(%s, %s)",
                        (self._ESPACIO_BLOQUEO, id_personal),
                    )
                    if self._existe_traslape(
                        cursor, id_personal, fecha, hora_inicio, hora_fin,
                        excluir_id=id_cita,
                    ):
                        raise TraslapeDeHorarioError(
                            "El profesional ya tiene otra cita que se cruza con ese horario."
                        )
                    cursor.execute(
                        """
                        UPDATE clinica.citas
                        SET id_paciente = %s, id_personal = %s,
                            id_servicio = %s, fecha = %s, hora_inicio = %s,
                            hora_fin = %s, consultorio = %s, modalidad = %s
                        WHERE id_cita = %s
                        RETURNING id_cita
                        """,
                        (
                            id_paciente, id_personal, id_servicio, fecha,
                            hora_inicio, hora_fin, consultorio or None,
                            modalidad, id_cita,
                        ),
                    )
                    existe = cursor.fetchone() is not None
        except psycopg.errors.UniqueViolation as error:
            if getattr(error.diag, "constraint_name", None) in (
                "ux_citas_personal",
                "ux_citas_paciente",
            ):
                raise TraslapeDeHorarioError(
                    "El horario solicitado ya está ocupado."
                ) from error
            raise
        return self.buscar_por_id(id_cita) if existe else None

    def cambiar_estado(self, id_cita, nuevo_estado, motivo_cancelacion=""):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE clinica.citas
                    SET estado = %s,
                        motivo_cancelacion = CASE
                            WHEN %s = 'cancelada' THEN %s
                            ELSE motivo_cancelacion
                        END
                    WHERE id_cita = %s
                    RETURNING id_cita
                    """,
                    (
                        nuevo_estado,
                        nuevo_estado,
                        motivo_cancelacion or None,
                        id_cita,
                    ),
                )
                existe = cursor.fetchone() is not None
        return self.buscar_por_id(id_cita) if existe else None
