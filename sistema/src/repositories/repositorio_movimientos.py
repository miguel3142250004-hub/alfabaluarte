"""
Repositorio del historial de movimientos (bitácora) en PostgreSQL.

Cada alta, edición, baja o reactivación queda en `clinica.bitacora`.
Solo se AGREGAN registros: un historial no se edita ni se borra.

La tabla `bitacora` guarda id_usuario, accion, tabla, id_registro,
descripcion y fecha_hora. Los datos "de presentación" (referencia,
nombre del registro y nombre del usuario) se obtienen aquí con LEFT JOIN,
tal como pide el diseño de Karol.
"""

from datetime import datetime

from src.models.movimiento import Movimiento
from src.utils.texto import normalizar


# Igual que bitacora.descripcion VARCHAR(300) en 01_ddl.sql
LARGO_MAXIMO_DESCRIPCION = 300

# El DDL no tiene CHECK sobre accion/tabla, así que se guardan tal cual
# (incluye "EDICIÓN" y "REACTIVACIÓN" con acento).
CONSULTA_MOVIMIENTOS = """
    SELECT b.id_bitacora,
           b.fecha_hora,
           b.accion,
           b.tabla,
           b.id_registro,
           COALESCE(p.num_empleado, pa.folio, '') AS referencia,
           CASE
               WHEN b.tabla = 'personal'
                   THEN concat_ws(' ', p.nombre, p.primer_apellido,
                                  p.segundo_apellido)
               WHEN b.tabla = 'pacientes'
                   THEN concat_ws(' ', pa.nombre, pa.primer_apellido,
                                  pa.segundo_apellido)
               ELSE ''
           END AS nombre_registro,
           COALESCE(b.descripcion, '') AS descripcion,
           b.id_usuario,
           COALESCE(
               concat_ws(' ', up.nombre, up.primer_apellido,
                         up.segundo_apellido),
               'Sistema'
           ) AS nombre_usuario
    FROM clinica.bitacora AS b
    LEFT JOIN clinica.usuarios AS u
        ON u.id_usuario = b.id_usuario
    LEFT JOIN clinica.personal AS up
        ON up.id_personal = u.id_personal
    LEFT JOIN clinica.personal AS p
        ON b.tabla = 'personal' AND p.id_personal = b.id_registro
    LEFT JOIN clinica.pacientes AS pa
        ON b.tabla = 'pacientes' AND pa.id_paciente = b.id_registro
"""


class RepositorioMovimientos:

    def __init__(self, fabrica_conexiones):
        self._fabrica_conexiones = fabrica_conexiones

    @staticmethod
    def _desde_fila(fila):
        return Movimiento(
            fila[0],
            fila[1],
            fila[2],
            fila[3],
            fila[4],
            fila[5],
            fila[6],
            fila[7],
            fila[8],
            fila[9],
        )

    def registrar(self, accion, tabla, id_registro, referencia,
                  nombre_registro, descripcion="", usuario=None,
                  fecha_hora=None):
        id_usuario = getattr(usuario, "id_usuario", None)
        descripcion = (descripcion or "")[:LARGO_MAXIMO_DESCRIPCION]
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO clinica.bitacora
                        (id_usuario, accion, tabla, id_registro,
                         descripcion, fecha_hora)
                    VALUES (%s, %s, %s, %s, %s,
                            COALESCE(%s::timestamp, CURRENT_TIMESTAMP))
                    RETURNING id_bitacora, fecha_hora
                    """,
                    (
                        id_usuario,
                        accion,
                        tabla,
                        id_registro,
                        descripcion,
                        fecha_hora,
                    ),
                )
                id_movimiento, fecha = cursor.fetchone()
        return Movimiento(
            id_movimiento,
            fecha,
            accion,
            tabla,
            id_registro,
            referencia,
            nombre_registro,
            descripcion,
            id_usuario,
            getattr(usuario, "nombre_completo", ""),
        )

    def listar(self, tabla=None, accion=None, texto=""):
        """Del más reciente al más antiguo, con filtros opcionales.

        `tabla` y `accion` se filtran en SQL. La búsqueda de `texto` se hace
        en Python con `normalizar` para ignorar mayúsculas y acentos sin
        depender de extensiones como `unaccent` en PostgreSQL.
        """
        consulta = CONSULTA_MOVIMIENTOS
        condiciones = []
        parametros = []
        if tabla:
            condiciones.append("b.tabla = %s")
            parametros.append(tabla)
        if accion:
            condiciones.append("b.accion = %s")
            parametros.append(accion)
        if condiciones:
            consulta += " WHERE " + " AND ".join(condiciones)
        consulta += " ORDER BY b.fecha_hora DESC, b.id_bitacora DESC"

        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, tuple(parametros))
                resultado = [self._desde_fila(fila) for fila in cursor.fetchall()]

        texto = normalizar(texto)
        if texto:
            resultado = [
                m for m in resultado
                if texto in normalizar(m.referencia)
                or texto in normalizar(m.nombre_registro)
                or texto in normalizar(m.descripcion)
                or texto in normalizar(m.nombre_usuario)
            ]
        return resultado

    def buscar_por_id(self, id_movimiento):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    CONSULTA_MOVIMIENTOS + " WHERE b.id_bitacora = %s",
                    (id_movimiento,),
                )
                fila = cursor.fetchone()
        return self._desde_fila(fila) if fila is not None else None
