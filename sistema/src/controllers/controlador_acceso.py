from src.exceptions.errores import CampoVacio, CredencialesInvalidas, UsuarioInactivo
from src.utils.seguridad import contrasena_valida

class ControladorAcceso:
    def __init__(self, repositorio_usuarios):

        self.__repositorio = repositorio_usuarios

    def iniciar_sesion(self, nombre_usuario, contrasena):

        nombre_usuario = nombre_usuario.strip()

        if not nombre_usuario:
            raise CampoVacio("Usuario")
        if not contrasena:
            raise CampoVacio("Contraseña")

        usuario = self.__repositorio.buscar_por_nombre_usuario(nombre_usuario)

        if usuario is None or not contrasena_valida(contrasena, usuario.contrasena_hash):
            raise CredencialesInvalidas

        if not usuario.activo:
            raise UsuarioInactivo()

        return usuario

    