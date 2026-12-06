"""
Modelo del Paciente.

Representa un registro de la tabla `pacientes` del esquema `clinica` (A09):
folio, nombre, apellidos, fecha de nacimiento, sexo, teléfono, correo
(opcional) y estatus (activo/baja).

ENCAPSULAMIENTO: los atributos son privados (doble guion bajo) y no se
pueden modificar desde fuera de la clase. Se crean con el constructor, se
leen con getters (@property) y los datos editables se cambian solo con
setters (@<atributo>.setter), que validan el valor antes de guardarlo.
El identificador y el folio no tienen setter: los asigna la base de datos.
"""

import re
from datetime import date

from src.exceptions.errores import CampoVacio, DatoInvalido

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


def _texto_obligatorio(valor, campo):
    """Regresa el texto sin espacios de más o lanza CampoVacio."""
    texto = (valor or "").strip()
    if not texto:
        raise CampoVacio(campo)
    return texto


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
    def fecha_nacimiento(self):
        return self.__fecha_nacimiento

    @fecha_nacimiento.setter
    def fecha_nacimiento(self, valor):
        if not isinstance(valor, date):
            raise DatoInvalido("La fecha de nacimiento no es válida.")
        if valor > date.today():
            raise DatoInvalido("La fecha de nacimiento no puede ser futura.")
        self.__fecha_nacimiento = valor

    @property
    def fecha_nacimiento_texto(self):
        """Fecha en formato dd/mm/aaaa, como se muestra en pantalla (A10)."""
        return self.__fecha_nacimiento.strftime("%d/%m/%Y")

    @property
    def sexo(self):
        return self.__sexo

    @property
    def sexo_texto(self):
       
        return etiqueta_sexo(self.__sexo)

    @sexo.setter
    def sexo(self, valor):
        """Acepta el código ('F') o la etiqueta ('Femenino')."""
        if valor not in SEXOS and valor not in ETIQUETAS_SEXO:
            raise DatoInvalido("Selecciona una opción de sexo válida.")
        self.__sexo = codigo_sexo(valor)

    @property
    def telefono(self):
        return self.__telefono

    @telefono.setter
    def telefono(self, valor):
        telefono = (valor or "").strip()
        if telefono and not re.fullmatch(r"[0-9]{10}", telefono):
            raise DatoInvalido("El teléfono debe tener 10 dígitos.")
        self.__telefono = telefono

    @property
    def correo(self):
        return self.__correo

    @correo.setter
    def correo(self, valor):
        correo = (valor or "").strip()
        if correo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            raise DatoInvalido("El correo no tiene un formato válido.")
        self.__correo = correo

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
        """Cambia varios datos a la vez usando los setters (y sus validaciones)."""
        if nombre is not None:
            self.nombre = nombre
        if apellidos is not None:
            self.apellidos = apellidos
        if telefono is not None:
            self.telefono = telefono
        if correo is not None:
            self.correo = correo
        if fecha_nacimiento is not None:
            self.fecha_nacimiento = fecha_nacimiento
