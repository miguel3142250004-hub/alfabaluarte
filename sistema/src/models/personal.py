"""
Modelo del Personal.

Representa un registro de la tabla `personal` del esquema `clinica` (A09):
num_empleado, nombre, apellidos, puesto, tipo de vinculación, cédula
profesional (solo obligatoria para los puestos que la requieren) y
especialidad.

Igual que Paciente, guardamos nombre y apellidos como un solo campo
"apellidos" para simplificar el formulario (la tabla real separa
primer_apellido/segundo_apellido; se puede volver a separar cuando se
conecte PostgreSQL, sin tocar el controlador ni la vista).
"""

from src.exceptions.errores import CampoVacio, DatoInvalido

PUESTOS = (
    "Administración",
    "Recepción",
    "Psicoterapeuta",
    "Médico",
    "Nutriólogo",
    "Fisioterapeuta",
    "Enfermería",
    "Trabajo social",
)

# Puestos que, en A09, sí tienen una cédula_profesional registrada en la
# base real — los demás (Administración, Recepción, Trabajo social,
# Enfermería) la dejan en blanco.
PUESTOS_CON_CEDULA = ("Médico", "Psicoterapeuta", "Nutriólogo", "Fisioterapeuta")

TIPOS_VINCULACION = ("Empleado", "Prestador de servicios", "Colaborador")


def _texto_obligatorio(valor, campo):
    """Regresa el texto sin espacios de más o lanza CampoVacio."""
    texto = (valor or "").strip()
    if not texto:
        raise CampoVacio(campo)
    return texto


class Personal:
    """Empleado o colaborador de la clínica.

    ENCAPSULAMIENTO: atributos privados; se crean con el constructor, se
    leen con getters (@property) y los datos editables solo se cambian con
    setters que validan el valor. id_personal y num_empleado no tienen
    setter porque los asigna la base de datos.
    """

    def __init__(self, id_personal, num_empleado, nombre, apellidos, puesto,
                 tipo_vinculacion, cedula_profesional="", especialidad="",
                 estatus="activo"):
        self.__id_personal = id_personal
        self.__num_empleado = num_empleado
        self.__nombre = nombre
        self.__apellidos = apellidos
        self.__puesto = puesto
        self.__tipo_vinculacion = tipo_vinculacion
        self.__cedula_profesional = cedula_profesional
        self.__especialidad = especialidad
        self.__estatus = estatus  # "activo" o "baja"

    @property
    def id_personal(self):
        return self.__id_personal

    @property
    def num_empleado(self):
        return self.__num_empleado

    @property
    def nombre(self):
        return self.__nombre

    @nombre.setter
    def nombre(self, valor):
        self.__nombre = _texto_obligatorio(valor, "Nombre(s)")

    @property
    def apellidos(self):
        return self.__apellidos

    @apellidos.setter
    def apellidos(self, valor):
        self.__apellidos = _texto_obligatorio(valor, "Apellidos")

    @property
    def nombre_completo(self):
        return f"{self.__nombre} {self.__apellidos}"

    @property
    def puesto(self):
        return self.__puesto

    @puesto.setter
    def puesto(self, valor):
        if valor not in PUESTOS:
            raise DatoInvalido("Selecciona un puesto válido.")
        self.__puesto = valor

    @property
    def tipo_vinculacion(self):
        return self.__tipo_vinculacion

    @tipo_vinculacion.setter
    def tipo_vinculacion(self, valor):
        if valor not in TIPOS_VINCULACION:
            raise DatoInvalido("Selecciona un tipo de vinculación válido.")
        self.__tipo_vinculacion = valor

    @property
    def cedula_profesional(self):
        return self.__cedula_profesional

    @cedula_profesional.setter
    def cedula_profesional(self, valor):
        cedula = (valor or "").strip()
        if self.requiere_cedula and not cedula:
            raise CampoVacio("Cédula profesional")
        self.__cedula_profesional = cedula

    @property
    def especialidad(self):
        return self.__especialidad

    @especialidad.setter
    def especialidad(self, valor):
        self.__especialidad = (valor or "").strip()

    @property
    def estatus(self):
        return self.__estatus

    @property
    def esta_activo(self):
        return self.__estatus == "activo"

    @property
    def requiere_cedula(self):
        return self.__puesto in PUESTOS_CON_CEDULA

    def dar_de_baja(self):
        """Baja lógica: nunca se elimina al empleado de verdad (mismo
        criterio que Paciente.dar_de_baja)."""
        self.__estatus = "baja"

    def reactivar(self):
        self.__estatus = "activo"

    def actualizar_datos(self, nombre=None, apellidos=None, puesto=None,
                         tipo_vinculacion=None, cedula_profesional=None,
                         especialidad=None):
        """Cambia varios datos a la vez usando los setters (y sus validaciones).
        El puesto va primero porque decide si la cédula es obligatoria."""
        if puesto is not None:
            self.puesto = puesto
        if nombre is not None:
            self.nombre = nombre
        if apellidos is not None:
            self.apellidos = apellidos
        if tipo_vinculacion is not None:
            self.tipo_vinculacion = tipo_vinculacion
        if cedula_profesional is not None:
            self.cedula_profesional = cedula_profesional
        if especialidad is not None:
            self.especialidad = especialidad
