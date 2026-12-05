"""
Modelo del Paciente.

Representa un registro de la tabla `pacientes` del esquema `clinica` (A09):
folio, nombre, apellidos, fecha de nacimiento, sexo, teléfono, correo
(opcional) y estatus (activo/baja).

Los atributos son privados y se exponen como propiedades de solo lectura,
igual que la clase Usuario del módulo de login, para no comparar ni
modificar los datos directamente desde las vistas.
"""

# Código guardado en la BD (clinica.pacientes.sexo) -> texto en pantalla.
# None = el paciente prefiere no decirlo (la columna acepta NULL).
SEXOS = {
    "F": "Femenino",
    "M": "Masculino",
    "O": "Otro",
    None: "Prefiero no decir",
}
ETIQUETAS_SEXO = list(SEXOS.values())


def etiqueta_sexo(codigo):
    """'F' -> 'Femenino'; None o vacío -> 'Prefiero no decir'."""
    return SEXOS.get(codigo or None, SEXOS[None])


def codigo_sexo(etiqueta):
    """'Femenino' -> 'F'. También acepta el código directo ('F')."""
    for codigo, texto in SEXOS.items():
        if etiqueta in (texto, codigo):
            return codigo
    return None


class Paciente:

    def __init__(
        self,
        id_paciente,
        folio,
        nombre,
        apellidos,
        fecha_nacimiento,
        sexo,
        telefono,
        correo="",
        estatus="activo",
    ):
        self.__id_paciente = id_paciente
        self.__folio = folio
        self.__nombre = nombre
        self.__apellidos = apellidos
        self.__fecha_nacimiento = fecha_nacimiento  # objeto date
        self.__sexo = sexo
        self.__telefono = telefono
        self.__correo = correo
        self.__estatus = estatus  # "activo" o "baja"

    @property
    def id_paciente(self):
        return self.__id_paciente

    @property
    def folio(self):
        return self.__folio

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
    def fecha_nacimiento(self):
        return self.__fecha_nacimiento

    @property
    def fecha_nacimiento_texto(self):
        """Fecha en formato dd/mm/aaaa, como se muestra en pantalla (A10)."""
        return self.__fecha_nacimiento.strftime("%d/%m/%Y")

    @property
    def sexo(self):
        return self.__sexo

    @property
    def telefono(self):
        return self.__telefono

    @property
    def correo(self):
        return self.__correo

    @property
    def estatus(self):
        return self.__estatus

    @property
    def esta_activo(self):
        return self.__estatus == "activo"

    def dar_de_baja(self):
        """Baja lógica: nunca se elimina al paciente de verdad (RN de A08/A09)."""
        self.__estatus = "baja"

    def reactivar(self):
        self.__estatus = "activo"

    def actualizar_datos(
        self,
        nombre=None,
        apellidos=None,
        telefono=None,
        correo=None,
        fecha_nacimiento=None,
    ):
        if nombre:
            self.__nombre = nombre
        if apellidos:
            self.__apellidos = apellidos
        if telefono:
            self.__telefono = telefono
        if correo is not None:
            self.__correo = correo
        if fecha_nacimiento is not None:
            self.__fecha_nacimiento = fecha_nacimiento
