from src.models.usuario import Usuario


class RepositorioUsuarios:
    def __init__(self, fabrica_conexiones):
        self._fabrica_conexiones = fabrica_conexiones

    def buscar_por_nombre_usuario(self, nombre_usuario):
        consulta = """
            SELECT u.id_usuario, u.nombre_usuario, u.contrasena_hash, u.rol,
                   p.nombre, p.primer_apellido, p.segundo_apellido,
                   u.estatus, p.estatus
            FROM clinica.usuarios AS u
            JOIN clinica.personal AS p ON p.id_personal = u.id_personal
            WHERE lower(u.nombre_usuario) = lower(%s)
        """
        with self._fabrica_conexiones.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, (nombre_usuario,))
                fila = cursor.fetchone()

        if fila is None:
            return None

        nombre_completo = " ".join(
            parte for parte in fila[4:7] if parte
        )
        return Usuario(
            fila[0],
            fila[1],
            fila[2],
            fila[3],
            nombre_completo,
            activo=fila[7] and fila[8],
        )