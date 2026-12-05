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


class Personal:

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

    @property
    def apellidos(self):
        return self.__apellidos

    @property
    def nombre_completo(self):
        return f"{self.__nombre} {self.__apellidos}"

    @property
    def puesto(self):
        return self.__puesto

    @property
    def tipo_vinculacion(self):
        return self.__tipo_vinculacion

    @property
    def cedula_profesional(self):
        return self.__cedula_profesional

    @property
    def especialidad(self):
        return self.__especialidad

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
        if nombre:
            self.__nombre = nombre
        if apellidos:
            self.__apellidos = apellidos
        if puesto:
            self.__puesto = puesto
        if tipo_vinculacion:
            self.__tipo_vinculacion = tipo_vinculacion
        if cedula_profesional is not None:
            self.__cedula_profesional = cedula_profesional
        if especialidad is not None:
            self.__especialidad = especialidad
