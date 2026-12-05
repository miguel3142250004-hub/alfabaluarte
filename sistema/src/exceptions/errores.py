"""
Excepciones propias del sistema.

HERENCIA Y POLIMORFISMO
-----------------------
    Exception
    └── ErrorDeAplicacion        (clase base de los errores del sistema)
        ├── CampoVacio           (falta un dato obligatorio)
        ├── DatoInvalido         (formato incorrecto o regla de negocio)
        ├── CredencialesInvalidas
        └── UsuarioInactivo

Las vistas atrapan `except ErrorDeAplicacion as error` y muestran
`str(error)`: gracias al polimorfismo, cada hija trae su propio mensaje
(cada una SOBRESCRIBE __init__ para armarlo) y la vista no necesita saber
cuál fue.
"""


class ErrorDeAplicacion(Exception):
    """Clase base de los errores propios del sistema."""


# Nombre anterior (con errata). Se conserva para no romper código que aún
# lo importe; usar ErrorDeAplicacion en código nuevo.
ErorDeAplicacion = ErrorDeAplicacion


class CampoVacio(ErrorDeAplicacion):
    """Falta un campo obligatorio. Sobrescribe __init__ para armar el mensaje."""

    def __init__(self, campo):
        super().__init__(f"El campo {campo} es obligatorio.")
        self.campo = campo


class DatoInvalido(ErrorDeAplicacion):
    """Un dato tiene formato incorrecto o rompe una regla de negocio."""


class CredencialesInvalidas(ErrorDeAplicacion):
    def __init__(self):
        super().__init__("Usuario o contraseña incorrectos. Verifica tus datos e intenta de nuevo.")


class UsuarioInactivo(ErrorDeAplicacion):
    def __init__(self):
        super().__init__("Tu usuario está dado de baja. Comunícate con Administración.")
