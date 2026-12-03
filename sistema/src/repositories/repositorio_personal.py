"""Acceso persistente al personal de la clínica."""

import psycopg

from src.models.personal import Personal


class CedulaDuplicadaError(Exception):
    """Ya existe otro empleado activo con esa misma cédula profesional."""


class RepositorioPersonal:
    def __init__(self, fabrica_conexiones):
        self._fabrica_conexiones = fabrica_conexiones

    @staticmethod
    def _desde_fila(fila):
        apellidos = " ".join(parte for parte in fila[3:5] if parte)
        return Personal(
            fila[0],
            fila[1],
            fila[2],
            apellidos,
            fila[5],
            fila[6],
            fila[7] or "",
            fila[8] or "",
            "activo" if fila[9] else "baja",
        )

    @staticmethod
    def _consulta():
        return """
            SELECT id_personal, num_empleado, nombre, primer_apellido,
                   segundo_apellido, puesto, tipo_vinculacion,
                   cedula_profesional, especialidad, estatus
            FROM clinica.personal
        """

    @staticmethod
    def _comprobar_cedula(cursor, cedula_profesional, excluir_id=None):
        cedula_profesional = (cedula_profesional or "").strip()
        if not cedula_profesional:
            return False
        cursor.execute(
            """
            SELECT 1
            FROM clinica.personal
            WHERE estatus
              AND cedula_profesional IS NOT NULL
              AND lower(btrim(cedula_profesional)) = lower(%s)
              AND (%s::integer IS NULL OR id_personal <> %s)
            LIMIT 1
            """,
            (cedula_profesional, excluir_id, excluir_id),
        )
        return cursor.fetchone() is not None

    def listar(self, incluir_bajas=False):
        consulta = self._consulta()
        if not incluir_bajas:
            consulta += " WHERE estatus"
        consulta += " ORDER BY id_personal"
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta)
                return [self._desde_fila(fila) for fila in cursor.fetchall()]

    def buscar(self, texto, incluir_bajas=False):
        texto = texto.strip()
        if not texto:
            return self.listar(incluir_bajas)
        patron = f"%{texto}%"
        consulta = self._consulta() + """
            WHERE (estatus OR %s)
              AND (
                    num_empleado ILIKE %s
                    OR nombre ILIKE %s
                    OR concat_ws(' ', primer_apellido, segundo_apellido) ILIKE %s
                    OR puesto ILIKE %s
                  )
            ORDER BY id_personal
        """
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    consulta,
                    (incluir_bajas, patron, patron, patron, patron),
                )
                return [self._desde_fila(fila) for fila in cursor.fetchall()]

    def buscar_por_id(self, id_personal):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    self._consulta() + " WHERE id_personal = %s",
                    (id_personal,),
                )
                fila = cursor.fetchone()
        return self._desde_fila(fila) if fila is not None else None

    def listar_por_puesto(self, puesto, incluir_bajas=False):
        consulta = self._consulta() + " WHERE puesto = %s"
        if not incluir_bajas:
            consulta += " AND estatus"
        consulta += " ORDER BY id_personal"
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, (puesto,))
                return [self._desde_fila(fila) for fila in cursor.fetchall()]

    def existe_cedula_duplicada(self, cedula_profesional, excluir_id=None):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                return self._comprobar_cedula(
                    cursor, cedula_profesional, excluir_id
                )

    @staticmethod
    def _es_duplicado_de_cedula(error):
        return getattr(error.diag, "constraint_name", None) in (
            "personal_cedula_profesional_key",
            "ux_personal_cedula_activa",
        )

    @staticmethod
    def _error_cedula_duplicada():
        return CedulaDuplicadaError(
            "Ya hay otro empleado activo registrado con esa cédula profesional."
        )

    def agregar(
        self,
        nombre,
        apellidos,
        puesto,
        tipo_vinculacion,
        cedula_profesional="",
        especialidad="",
    ):
        try:
            with self._fabrica_conexiones.conectar() as conexion:
                with conexion.cursor() as cursor:
                    if self._comprobar_cedula(cursor, cedula_profesional):
                        raise self._error_cedula_duplicada()
                    cursor.execute(
                        """
                        INSERT INTO clinica.personal
                            (nombre, primer_apellido, puesto, tipo_vinculacion,
                             cedula_profesional, especialidad)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id_personal, num_empleado
                        """,
                        (
                            nombre,
                            apellidos,
                            puesto,
                            tipo_vinculacion,
                            cedula_profesional or None,
                            especialidad or None,
                        ),
                    )
                    id_personal, num_empleado = cursor.fetchone()
        except psycopg.errors.UniqueViolation as error:
            if self._es_duplicado_de_cedula(error):
                raise self._error_cedula_duplicada() from error
            raise
        return Personal(
            id_personal,
            num_empleado,
            nombre,
            apellidos,
            puesto,
            tipo_vinculacion,
            cedula_profesional,
            especialidad,
        )

    def actualizar(
        self,
        id_personal,
        nombre=None,
        apellidos=None,
        puesto=None,
        tipo_vinculacion=None,
        cedula_profesional=None,
        especialidad=None,
    ):
        try:
            with self._fabrica_conexiones.conectar() as conexion:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        self._consulta() + " WHERE id_personal = %s FOR UPDATE",
                        (id_personal,),
                    )
                    fila = cursor.fetchone()
                    if fila is None:
                        return None
                    actual = self._desde_fila(fila)
                    nombre = nombre or actual.nombre
                    apellidos = apellidos or actual.apellidos
                    puesto = puesto or actual.puesto
                    tipo_vinculacion = tipo_vinculacion or actual.tipo_vinculacion
                    cedula_profesional = (
                        actual.cedula_profesional
                        if cedula_profesional is None
                        else cedula_profesional
                    )
                    especialidad = (
                        actual.especialidad
                        if especialidad is None
                        else especialidad
                    )
                    if self._comprobar_cedula(
                        cursor, cedula_profesional, excluir_id=id_personal
                    ):
                        raise self._error_cedula_duplicada()
                    cursor.execute(
                        """
                        UPDATE clinica.personal
                        SET nombre = %s, primer_apellido = %s, segundo_apellido = NULL,
                            puesto = %s, tipo_vinculacion = %s,
                            cedula_profesional = %s, especialidad = %s
                        WHERE id_personal = %s
                        """,
                        (
                            nombre,
                            apellidos,
                            puesto,
                            tipo_vinculacion,
                            cedula_profesional or None,
                            especialidad or None,
                            id_personal,
                        ),
                    )
        except psycopg.errors.UniqueViolation as error:
            if self._es_duplicado_de_cedula(error):
                raise self._error_cedula_duplicada() from error
            raise
        return self.buscar_por_id(id_personal)

    def dar_de_baja(self, id_personal):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE clinica.personal
                    SET estatus = FALSE
                    WHERE id_personal = %s
                    RETURNING id_personal
                    """,
                    (id_personal,),
                )
                existe = cursor.fetchone() is not None
        return self.buscar_por_id(id_personal) if existe else None

    def reactivar(self, id_personal):
        """Reactiva (estatus = TRUE) a un empleado dado de baja.

        Si al reactivar choca con el índice único de cédula activa, se
        informa como CedulaDuplicadaError (mismo criterio que el alta).
        """
        try:
            with self._fabrica_conexiones.conectar() as conexion:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE clinica.personal
                        SET estatus = TRUE
                        WHERE id_personal = %s
                        RETURNING id_personal
                        """,
                        (id_personal,),
                    )
                    existe = cursor.fetchone() is not None
        except psycopg.errors.UniqueViolation as error:
            if self._es_duplicado_de_cedula(error):
                raise self._error_cedula_duplicada() from error
            raise
        return self.buscar_por_id(id_personal) if existe else None
