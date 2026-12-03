"""Consulta del catálogo activo de servicios."""


class Servicio:
    def __init__(self, id_servicio, nombre, duracion_minutos):
        self.id_servicio = id_servicio
        self.nombre = nombre
        self.duracion_minutos = duracion_minutos


class RepositorioServicios:
    def __init__(self, fabrica_conexiones):
        self._fabrica_conexiones = fabrica_conexiones

    @staticmethod
    def _desde_fila(fila):
        return Servicio(*fila)

    def listar(self):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id_servicio, nombre, duracion_minutos
                    FROM clinica.servicios
                    WHERE estatus
                    ORDER BY nombre
                    """
                )
                return [self._desde_fila(fila) for fila in cursor.fetchall()]

    def buscar_por_id(self, id_servicio):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id_servicio, nombre, duracion_minutos
                    FROM clinica.servicios
                    WHERE id_servicio = %s AND estatus
                    """,
                    (id_servicio,),
                )
                fila = cursor.fetchone()
        return self._desde_fila(fila) if fila is not None else None

    def buscar_por_nombre(self, nombre):
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id_servicio, nombre, duracion_minutos
                    FROM clinica.servicios
                    WHERE nombre = %s AND estatus
                    """,
                    (nombre,),
                )
                fila = cursor.fetchone()
        return self._desde_fila(fila) if fila is not None else None
