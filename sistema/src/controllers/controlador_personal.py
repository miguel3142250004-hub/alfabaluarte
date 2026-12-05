"""
Controlador de Personal.

Reglas de negocio: nombre/apellidos obligatorios, el puesto debe ser uno
de los válidos (A09), y la cédula profesional es obligatoria SOLO para
los puestos que de verdad la requieren (Médico, Psicoterapeuta, Nutriólogo,
Fisioterapeuta). La vista nunca valida nada por su cuenta.

Cada alta, edición, baja o reactivación queda en el historial de
movimientos (repositorio_movimientos), con quién lo hizo y el motivo.
"""

import re

from src.exceptions.errores import CampoVacio, DatoInvalido
from src.models.personal import PUESTOS, PUESTOS_CON_CEDULA, TIPOS_VINCULACION
from src.models.movimiento import (
    ACCION_ALTA, ACCION_EDICION, ACCION_BAJA, ACCION_REACTIVACION,
)
from src.repositories.repositorio_personal import CedulaDuplicadaError

RE_NOMBRE = re.compile(
    r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$"
)
RE_LETRAS_NOMBRE = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]")
RE_CEDULA = re.compile(r"^[A-Za-z0-9\-]{5,20}$")


class ControladorPersonal:

    TABLA = "personal"  # nombre de la tabla en la BD (para el historial)

    # Campos que se comparan para describir qué cambió en una edición.
    CAMPOS_EDITABLES = (
        ("nombre", "nombre"), ("apellidos", "apellidos"), ("puesto", "puesto"),
        ("tipo_vinculacion", "vinculación"),
        ("cedula_profesional", "cédula"), ("especialidad", "especialidad"),
    )

    def __init__(self, repositorio, movimientos=None):
        self.repositorio = repositorio
        self.historial = movimientos

    def _registrar_movimiento(self, accion, empleado, descripcion, usuario):
        if self.historial is None:
            return
        self.historial.registrar(
            accion, self.TABLA, empleado.id_personal, empleado.num_empleado,
            empleado.nombre_completo, descripcion, usuario,
        )

    _CAMPO_AUSENTE = object()

    def _foto(self, empleado):
        """Copia los campos editables; None si el objeto está incompleto."""
        foto = {}
        for campo, _ in self.CAMPOS_EDITABLES:
            valor = getattr(empleado, campo, self._CAMPO_AUSENTE)
            if valor is self._CAMPO_AUSENTE:
                return None
            foto[campo] = valor
        return foto

    def _describir_cambios(self, antes, empleado):
        if antes is None:
            return ""
        cambios = []
        for campo, etiqueta in self.CAMPOS_EDITABLES:
            nuevo = getattr(empleado, campo, self._CAMPO_AUSENTE)
            if nuevo is self._CAMPO_AUSENTE:
                continue
            anterior = antes[campo]
            if anterior != nuevo:
                cambios.append(
                    f"{etiqueta}: \"{anterior or '—'}\" → \"{nuevo or '—'}\""
                )
        return "; ".join(cambios)

    # ---------- validaciones ----------

    @staticmethod
    def _nombre_valido(texto):
        texto = " ".join((texto or "").split())
        return (
            bool(RE_NOMBRE.fullmatch(texto))
            and len(RE_LETRAS_NOMBRE.findall(texto)) >= 2
        )

    def _validar_formulario(self, nombre, apellidos, puesto, tipo_vinculacion,
                              cedula_profesional):
        # CampoVacio recibe el NOMBRE del campo y arma el mensaje ella sola:
        # "El campo nombre es obligatorio." (mismo criterio que Pacientes).
        if not nombre.strip():
            raise CampoVacio("nombre")
        if not self._nombre_valido(nombre):
            raise DatoInvalido(
                "El nombre solo puede contener letras, espacios, apóstrofes "
                "o guiones (mínimo 2 letras)."
            )
        if not apellidos.strip():
            raise CampoVacio("apellidos")
        if not self._nombre_valido(apellidos):
            raise DatoInvalido(
                "Los apellidos solo pueden contener letras, espacios, "
                "apóstrofes o guiones (mínimo 2 letras)."
            )
        if puesto not in PUESTOS:
            raise DatoInvalido("Selecciona un puesto válido.")
        if tipo_vinculacion not in TIPOS_VINCULACION:
            raise DatoInvalido("Selecciona un tipo de vinculación válido.")
        if puesto in PUESTOS_CON_CEDULA and not cedula_profesional.strip():
            raise CampoVacio(f'cédula profesional (obligatoria para "{puesto}")')
        if cedula_profesional.strip() \
                and not RE_CEDULA.fullmatch(cedula_profesional.strip()):
            raise DatoInvalido(
                "La cédula profesional solo puede tener letras, números y "
                "guiones (entre 5 y 20 caracteres)."
            )

    # ---------- operaciones ----------

    def listar_personal(self, filtro="", incluir_bajas=False):
        if filtro:
            return self.repositorio.buscar(filtro, incluir_bajas)
        return self.repositorio.listar(incluir_bajas)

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
        try:
            actualizado = self.repositorio.reactivar(id_personal)
        except CedulaDuplicadaError as error:
            raise DatoInvalido(str(error))
        if actualizado is None:
            raise DatoInvalido("No se pudo reactivar al empleado.")
        self._registrar_movimiento(
            ACCION_REACTIVACION, actualizado,
            (motivo or "").strip() or "Reactivado desde el historial", usuario,
        )
        return actualizado
