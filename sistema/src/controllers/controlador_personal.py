"""
Controlador de Personal.

Reglas de negocio: nombre/apellidos obligatorios, el puesto debe ser uno
de los válidos (A09), y la cédula profesional es obligatoria SOLO para
los puestos que de verdad la requieren (Médico, Terapeuta, Nutriólogo,
Fisioterapeuta). La vista nunca valida nada por su cuenta.
"""

from src.config.repositorios import repositorio_personal
from src.exceptions.errores import CampoVacio, DatoInvalido
from src.models.personal import PUESTOS, TIPOS_VINCULACION
from src.repositories.repositorio_personal import CedulaDuplicadaError

class ControladorPersonal:

    def __init__(self):
        self.repositorio = repositorio_personal
    # ---------- validaciones ----------

    def _validar_formulario(self, nombre, apellidos, puesto, tipo_vinculacion,
                              cedula_profesional):
        # CampoVacio recibe el NOMBRE del campo y arma el mensaje ella sola:
        # "El campo nombre es obligatorio." (mismo criterio que Pacientes).
        if not nombre.strip():
            raise CampoVacio("nombre")
        if not apellidos.strip():
            raise CampoVacio("apellidos")
        if puesto not in PUESTOS:
            raise DatoInvalido("Selecciona un puesto válido.")
        if tipo_vinculacion not in TIPOS_VINCULACION:
            raise DatoInvalido("Selecciona un tipo de vinculación válido.")
        if puesto in ("Médico", "Terapeuta", "Nutriólogo", "Fisioterapeuta") \
                and not cedula_profesional.strip():
            raise CampoVacio(f'cédula profesional (obligatoria para "{puesto}")')

    # ---------- operaciones ----------

    def listar_personal(self, filtro=""):
        if filtro:
            return self.repositorio.buscar(filtro)
        return self.repositorio.listar()

    def obtener_personal(self, id_personal):
        return self.repositorio.buscar_por_id(id_personal)

    def listar_por_puesto(self, puesto):
        """Para llenar el combo de "profesional asignado" en Agenda."""
        return self.repositorio.listar_por_puesto(puesto)

    def registrar_personal(self, nombre, apellidos, puesto, tipo_vinculacion,
                             cedula_profesional="", especialidad=""):
        self._validar_formulario(
            nombre, apellidos, puesto, tipo_vinculacion, cedula_profesional,
        )
        try:
            return self.repositorio.agregar(
                nombre.strip(), apellidos.strip(), puesto, tipo_vinculacion,
                cedula_profesional.strip(), especialidad.strip(),
            )
        except CedulaDuplicadaError as error:
            raise DatoInvalido(str(error))

    def actualizar_personal(self, id_personal, nombre, apellidos, puesto,
                              tipo_vinculacion, cedula_profesional="",
                              especialidad=""):
        self._validar_formulario(
            nombre, apellidos, puesto, tipo_vinculacion, cedula_profesional,
        )
        try:
            return self.repositorio.actualizar(
                id_personal, nombre.strip(), apellidos.strip(), puesto,
                tipo_vinculacion, cedula_profesional.strip(), especialidad.strip(),
            )
        except CedulaDuplicadaError as error:
            raise DatoInvalido(str(error))

    def dar_de_baja_personal(self, id_personal):
        return self.repositorio.dar_de_baja(id_personal)
