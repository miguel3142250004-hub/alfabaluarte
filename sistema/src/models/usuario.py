ROL_ADMINISTRACION = "administracion"


class Usuario:
    """Persona con acceso al sistema (recepción o administración).

    Encapsulamiento: todos los atributos son privados (doble guion bajo)
    y solo se leen con propiedades. No hay setters porque una sesión no
    debe poder cambiar su rol ni su contraseña desde la interfaz.
    """

    def __init__(self, id_usuario, nombre_usuario, contrasena_hash,
                 rol, nombre_completo, activo=True):
        self.__id_usuario = id_usuario
        self.__nombre_usuario = nombre_usuario
        self.__contrasena_hash = contrasena_hash
        self.__rol = rol
        self.__nombre_completo = nombre_completo
        self.__activo = activo

    @property
    def id_usuario(self):
        return self.__id_usuario

    @property
    def nombre_usuario(self):
        return self.__nombre_usuario

    @property
    def contrasena_hash(self):
        return self.__contrasena_hash

    @property
    def rol(self):
        return self.__rol

    @property
    def nombre_completo(self):
        return self.__nombre_completo

    @property
    def activo(self):
        return self.__activo

    @property
    def es_administrador(self):
        return self.__rol == ROL_ADMINISTRACION

    @property
    def etiqueta_rol(self):
        return "ADMINISTRACIÓN" if self.es_administrador else "TRABAJADOR"
