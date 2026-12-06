"""Acceso persistente a pacientes y sus medios de contacto."""

import psycopg

from src.models.paciente import Paciente


class PacienteDuplicadoError(Exception):
    """Mismo nombre + apellidos + fecha de nacimiento ya registrados (RN-01)."""

SIN_CAMBIO = object()


CONSULTA_PACIENTES = """
    SELECT p.id_paciente, p.folio, p.nombre,
           concat_ws(' ', p.primer_apellido, p.segundo_apellido),
           p.fecha_nacimiento, p.sexo, telefono.valor, correo.valor, p.estatus
    FROM clinica.pacientes AS p
    LEFT JOIN LATERAL (
        SELECT valor
        FROM clinica.medios_contacto
        WHERE id_paciente = p.id_paciente
          AND tipo = 'telefono' AND estatus
        ORDER BY es_principal DESC, id_medio
        LIMIT 1
    ) AS telefono ON TRUE
    LEFT JOIN LATERAL (
        SELECT valor
        FROM clinica.medios_contacto
        WHERE id_paciente = p.id_paciente
          AND tipo = 'correo' AND estatus
        ORDER BY es_principal DESC, id_medio
        LIMIT 1
    ) AS correo ON TRUE
"""


class RepositorioPacientes:
    def __init__(self, fabrica_conexiones):
        self._fabrica_conexiones = fabrica_conexiones

    @staticmethod
    def _desde_fila(fila):
        return Paciente(
            fila[0],
            fila[1],
            fila[2],
            fila[3] or "",
            fila[4],
            fila[5] or "",
            fila[6] or "",
            fila[7] or "",
            "activo" if fila[8] else "baja",
        )

    @staticmethod
    def _duplicado(cursor, nombre, apellidos, fecha_nacimiento, excluir_id=None):
        cursor.execute(
            """
            SELECT 1
            FROM clinica.pacientes
            WHERE lower(nombre) = lower(%s)
              AND lower(concat_ws(' ', primer_apellido, segundo_apellido)) = lower(%s)
              AND fecha_nacimiento = %s
              AND (%s::integer IS NULL OR id_paciente <> %s)
            LIMIT 1
            """,
            (nombre.strip(), apellidos.strip(), fecha_nacimiento, excluir_id, excluir_id),
        )
        return cursor.fetchone() is not None

    @staticmethod
    def _guardar_contacto(cursor, id_paciente, tipo, valor, permitir_vacio=False):
        cursor.execute(
            """
            SELECT id_medio
            FROM clinica.medios_contacto
            WHERE id_paciente = %s AND tipo = %s AND estatus AND es_principal
            ORDER BY id_medio
            LIMIT 1
            FOR UPDATE
            """,
            (id_paciente, tipo),
        )
        contacto = cursor.fetchone()
        if not valor and permitir_vacio:
            if contacto is not None:
                cursor.execute(
                    """
                    UPDATE clinica.medios_contacto
                    SET estatus = FALSE, es_principal = FALSE
                    WHERE id_medio = %s
                    """,
                    (contacto[0],),
                )
            return
        if not valor:
            return
        if contacto is None:
            cursor.execute(
                """
                INSERT INTO clinica.medios_contacto
                    (id_paciente, tipo, valor, es_principal, estatus)
                VALUES (%s, %s, %s, TRUE, TRUE)
                """,
                (id_paciente, tipo, valor),
            )
        else:
            cursor.execute(
                "UPDATE clinica.medios_contacto SET valor = %s WHERE id_medio = %s",
                (valor, contacto[0]),
            )

    def listar(self, incluir_bajas=False):
        consulta = CONSULTA_PACIENTES
        if not incluir_bajas:
            consulta += " WHERE p.estatus"
        consulta += " ORDER BY p.id_paciente"
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta)
                return [self._desde_fila(fila) for fila in cursor.fetchall()]

    def buscar(self, texto, incluir_bajas=False):
        texto = texto.strip()
        if not texto:
            return self.listar(incluir_bajas)
        consulta = CONSULTA_PACIENTES + """
            WHERE (p.estatus OR %s)
              AND (
                    p.folio ILIKE %s
                    OR p.nombre ILIKE %s
                    OR concat_ws(' ', p.primer_apellido, p.segundo_apellido) ILIKE %s
                  )
            ORDER BY p.id_paciente
        """
        patron = f"%{texto}%"
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, (incluir_bajas, patron, patron, patron))
                return [self._desde_fila(fila) for fila in cursor.fetchall()]

    def buscar_por_id(self, id_paciente):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    CONSULTA_PACIENTES + " WHERE p.id_paciente = %s",
                    (id_paciente,),
                )
                fila = cursor.fetchone()
        return self._desde_fila(fila) if fila is not None else None

    def existe_duplicado(self, nombre, apellidos, fecha_nacimiento, excluir_id=None):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                return self._duplicado(
                    cursor, nombre, apellidos, fecha_nacimiento, excluir_id
                )

    def agregar(self, nombre, apellidos, fecha_nacimiento, sexo, telefono, correo=""):
        try:
            with self._fabrica_conexiones.conectar() as conexion:
                with conexion.cursor() as cursor:
                    if self._duplicado(cursor, nombre, apellidos, fecha_nacimiento):
                        raise PacienteDuplicadoError(
                            "Ya existe un paciente con ese nombre y esa fecha de nacimiento."
                        )
                    cursor.execute(
                        """
                        INSERT INTO clinica.pacientes
                            (nombre, primer_apellido, fecha_nacimiento, sexo)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id_paciente, folio
                        """,
                        (nombre, apellidos, fecha_nacimiento, sexo or None),
                    )
                    id_paciente, folio = cursor.fetchone()
                    self._guardar_contacto(cursor, id_paciente, "telefono", telefono)
                    self._guardar_contacto(
                        cursor, id_paciente, "correo", correo, permitir_vacio=True
                    )
        except psycopg.errors.UniqueViolation as error:
            if getattr(error.diag, "constraint_name", None) == "ux_pacientes_identidad":
                raise PacienteDuplicadoError(
                    "Ya existe un paciente con ese nombre y esa fecha de nacimiento."
                ) from error
            raise
        return Paciente(
            id_paciente,
            folio,
            nombre,
            apellidos,
            fecha_nacimiento,
            sexo,
            telefono,
            correo,
        )

    def actualizar(
        self,
        id_paciente,
        nombre=None,
        apellidos=None,
        telefono=None,
        correo=None,
        fecha_nacimiento=None,
        sexo=SIN_CAMBIO,
    ):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    CONSULTA_PACIENTES + " WHERE p.id_paciente = %s FOR UPDATE OF p",
                    (id_paciente,),
                )
                fila = cursor.fetchone()
                if fila is None:
                    return None

                nombre_final = nombre or fila[2]
                apellidos_final = apellidos or fila[3]
                fecha_final = fecha_nacimiento or fila[4]
                sexo_final = fila[5] if sexo is SIN_CAMBIO else (sexo or None)
                if self._duplicado(
                    cursor,
                    nombre_final,
                    apellidos_final,
                    fecha_final,
                    excluir_id=id_paciente,
                ):
                    raise PacienteDuplicadoError(
                        "Ya existe un paciente con ese nombre y esa fecha de nacimiento."
                    )
                cursor.execute(
                    """
                    UPDATE clinica.pacientes
                    SET nombre = %s, primer_apellido = %s, segundo_apellido = NULL,
                        fecha_nacimiento = %s, sexo = %s
                    WHERE id_paciente = %s
                    """,
                    (
                        nombre_final,
                        apellidos_final,
                        fecha_final,
                        sexo_final,
                        id_paciente,
                    ),
                )
                if telefono:
                    self._guardar_contacto(
                        cursor, id_paciente, "telefono", telefono
                    )
                if correo is not None:
                    self._guardar_contacto(
                        cursor,
                        id_paciente,
                        "correo",
                        correo,
                        permitir_vacio=True,
                    )
        return self.buscar_por_id(id_paciente)

    def dar_de_baja(self, id_paciente):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE clinica.pacientes
                    SET estatus = FALSE
                    WHERE id_paciente = %s
                    RETURNING id_paciente
                    """,
                    (id_paciente,),
                )
                existe = cursor.fetchone() is not None
        return self.buscar_por_id(id_paciente) if existe else None

    def reactivar(self, id_paciente):
        """Reactiva (estatus = TRUE) a un paciente dado de baja."""
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE clinica.pacientes
                    SET estatus = TRUE
                    WHERE id_paciente = %s
                    RETURNING id_paciente
                    """,
                    (id_paciente,),
                )
                existe = cursor.fetchone() is not None
        return self.buscar_por_id(id_paciente) if existe else None
