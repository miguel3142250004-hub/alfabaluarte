class ErorDeAplicacion(Exception):
    """Clase base de los errores propios del sistema."""

class CampoVacio(ErorDeAplicacion):
    def __init__(self, campo):
        super().__init__(f"El campo {campo} es obligatorio.")
        self.campo = campo

class DatoInvalido(ErorDeAplicacion):
    """Un dato tiene formato incorrecto o rompe una regla de negocio."""

class CredencialesInvalidas(ErorDeAplicacion):
    def __init__(self):
        super().__init__("Usuario o contraseña incorrectos. Verifica tus datos e intenta de nuevo.")

class UsuarioInactivo(ErorDeAplicacion):
    def __init__(self):
        super().__init__("Tu usuario esta dado de baja. Comunicate con Administracion.")

