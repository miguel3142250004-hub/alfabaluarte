"""
Controlador de Personal.

Reglas de negocio: nombre/apellidos obligatorios, el puesto debe ser uno
de los válidos (A09), y la cédula profesional es obligatoria SOLO para
los puestos que de verdad la requieren (Médico, Terapeuta, Nutriólogo,
Fisioterapeuta). La vista nunca valida nada por su cuenta.

Cada alta, edición, baja o reactivación queda en el historial de
movimientos (repositorio_movimientos), con quién lo hizo y el motivo.
"""

from src.config.repositorios import repositorio_personal, repositorio_movimientos
from src.exceptions.errores import CampoVacio, DatoInvalido
from src.models.personal import PUESTOS, TIPOS_VINCULACION
from src.models.movimiento import (
    ACCION_ALTA, ACCION_EDICION, ACCION_BAJA, ACCION_REACTIVACION,
)
from src.repositories.repositorio_personal import CedulaDuplicadaError

class ControladorPersonal:

    TABLA = "personal"  # nombre de la tabla en la BD (para el historial)

    # Campos que se comparan para describir qué cambió en una edición.
    CAMPOS_EDITABLES = (
        ("nombre", "nombre"), ("apellidos", "apellidos"), ("puesto", "puesto"),
        ("tipo_vinculacion", "vinculación"),
        ("cedula_profesional", "cédula"), ("especialidad", "especialidad"),
    )

    def __init__(self):
        self.repositorio = repositorio_personal
        self.historial = repositorio_movimientos

    def _registrar_movimiento(self, accion, empleado, descripcion, usuario):
        self.historial.registrar(
            accion, self.TABLA, empleado.id_personal, empleado.num_empleado,
            empleado.nombre_completo, descripcion, usuario,
        )

    def _foto(self, empleado):
        return {campo: getattr(empleado, campo) for campo, _ in self.CAMPOS_EDITABLES}

    def _describir_cambios(self, antes, empleado):
        cambios = []
        for campo, etiqueta in self.CAMPOS_EDITABLES:
            anterior, nuevo = antes[campo], getattr(empleado, campo)
            if anterior != nuevo:
                cambios.append(
                    f"{etiqueta}: \"{anterior or '—'}\" → \"{nuevo or '—'}\""
                )
        return "; ".join(cambios)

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
                             cedula_profesional="", especialidad="",
                             usuario=None):
        self._validar_formulario(
            nombre, apellidos, puesto, tipo_vinculacion, cedula_profesional,
        )
        try:
            empleado = self.repositorio.agregar(
                nombre.strip(), apellidos.strip(), puesto, tipo_vinculacion,
                cedula_profesional.strip(), especialidad.strip(),
            )
        except CedulaDuplicadaError as error:
            raise DatoInvalido(str(error))
        self._registrar_movimiento(
            ACCION_ALTA, empleado, f"Alta como {empleado.puesto}", usuario,
        )
        return empleado

    def actualizar_personal(self, id_personal, nombre, apellidos, puesto,
                              tipo_vinculacion, cedula_profesional="",
                              especialidad="", usuario=None):
        self._validar_formulario(
            nombre, apellidos, puesto, tipo_vinculacion, cedula_profesional,
        )
        actual = self.repositorio.buscar_por_id(id_personal)
        antes = self._foto(actual) if actual else None
        try:
            empleado = self.repositorio.actualizar(
                id_personal, nombre.strip(), apellidos.strip(), puesto,
                tipo_vinculacion, cedula_profesional.strip(), especialidad.strip(),
            )
        except CedulaDuplicadaError as error:
            raise DatoInvalido(str(error))
        if empleado is not None and antes is not None:
            cambios = self._describir_cambios(antes, empleado)
            if cambios:  # si no cambió nada, no se ensucia el historial
                self._registrar_movimiento(ACCION_EDICION, empleado, cambios, usuario)
        return empleado

    def dar_de_baja_personal(self, id_personal, motivo, usuario=None):
        """Baja lógica: el empleado no se borra, se marca 'Baja' y queda
        en el historial con el motivo y quién lo hizo."""
        if not (motivo or "").strip():
            raise CampoVacio("motivo de la baja")
        if len(motivo.strip()) > 200:
            raise DatoInvalido("El motivo es muy largo (máximo 200 caracteres).")
        empleado = self.repositorio.buscar_por_id(id_personal)
        if empleado is None:
            raise DatoInvalido("No se encontró al empleado seleccionado.")
        if not empleado.esta_activo:
            raise DatoInvalido("Ese empleado ya estaba dado de baja.")
        self.repositorio.dar_de_baja(id_personal)
        self._registrar_movimiento(ACCION_BAJA, empleado, motivo.strip(), usuario)
        return empleado

    def reactivar_personal(self, id_personal, motivo="", usuario=None):
        empleado = self.repositorio.buscar_por_id(id_personal)
        if empleado is None:
            raise DatoInvalido("No se encontró al empleado.")
        if empleado.esta_activo:
            raise DatoInvalido("Ese empleado ya está activo.")
        if self.repositorio.existe_cedula_duplicada(
                empleado.cedula_profesional, excluir_id=id_personal):
            raise DatoInvalido(
                "No se puede reactivar: otro empleado activo ya usa esa "
                "cédula profesional."
            )
        empleado.reactivar()
        self._registrar_movimiento(
            ACCION_REACTIVACION, empleado,
            (motivo or "").strip() or "Reactivado desde el historial", usuario,
        )
        return empleado
