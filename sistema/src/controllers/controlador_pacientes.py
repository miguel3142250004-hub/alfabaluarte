"""
Controlador de Pacientes.

Aquí viven las reglas de negocio (RN-01 duplicados, teléfono de 10 dígitos,
formato de fecha). La vista (pagina_pacientes.py) solo dibuja botones,
tablas y campos de texto; nunca valida nada por su cuenta — así lo pide la
guía de arquitectura ("Cero reglas de negocio en las vistas").

Cada alta, edición, baja o reactivación queda en el historial de
movimientos (repositorio_movimientos), con quién lo hizo y el motivo.
"""

from datetime import date, datetime
import re

from src.exceptions.errores import CampoVacio, DatoInvalido
from src.models.movimiento import (
    ACCION_ALTA, ACCION_EDICION, ACCION_BAJA, ACCION_REACTIVACION,
)
from src.models.paciente import ETIQUETAS_SEXO, SEXOS, codigo_sexo
from src.repositories.repositorio_pacientes import (
    SIN_CAMBIO,
    PacienteDuplicadoError,
)
RE_NOMBRE = re.compile(
    r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$"
)
RE_LETRAS_NOMBRE = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]")
RE_TELEFONO = re.compile(r"^\d{10}$")
RE_CORREO = re.compile(
    r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)


class ControladorPacientes:

    TABLA = "pacientes"  # nombre de la tabla en la BD (para el historial)

    CAMPOS_EDITABLES = (
        ("nombre", "nombre"), ("apellidos", "apellidos"),
        ("telefono", "teléfono"), ("correo", "correo"),
        ("fecha_nacimiento_texto", "fecha de nacimiento"),
        ("sexo_texto", "sexo"),
    )    

    def __init__(self, repositorio, movimientos=None):
        self.repositorio = repositorio
        self.historial = movimientos

    def _registrar_movimiento(self, accion, paciente, descripcion, usuario):
        if self.historial is None:
            return
        self.historial.registrar(
            accion, self.TABLA, paciente.id_paciente, paciente.folio,
            paciente.nombre_completo, descripcion, usuario,
        )

    _CAMPO_AUSENTE = object()

    def _foto(self, paciente):
        """Copia los campos editables para comparar antes/después de editar.

        Devuelve None si el objeto no expone todos los campos (por ejemplo,
        un doble de prueba parcial o un repositorio incompleto), para no
        describir cambios con datos que no existen.
        """
        foto = {}
        for campo, _ in self.CAMPOS_EDITABLES:
            valor = getattr(paciente, campo, self._CAMPO_AUSENTE)
            if valor is self._CAMPO_AUSENTE:
                return None
            foto[campo] = valor
        return foto

    def _describir_cambios(self, antes, paciente):
        if antes is None:
            return ""
        cambios = []
        for campo, etiqueta in self.CAMPOS_EDITABLES:
            nuevo = getattr(paciente, campo, self._CAMPO_AUSENTE)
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
    def _telefono_valido(telefono):
        return bool(RE_TELEFONO.fullmatch(telefono)) and len(set(telefono)) > 1

    @staticmethod
    def _correo_valido(correo):
        return not correo or bool(RE_CORREO.fullmatch(correo))

    @staticmethod
    def _nombre_valido(texto):
        texto = " ".join((texto or "").split())
        return (
            bool(RE_NOMBRE.fullmatch(texto))
            and len(RE_LETRAS_NOMBRE.findall(texto)) >= 2
        )

    @staticmethod
    def _validar_correo(correo):
        correo = (correo or "").strip()
        if not ControladorPacientes._correo_valido(correo):
            raise DatoInvalido(
                "El correo no tiene un formato válido, por ejemplo "
                "nombre@dominio.com."
            )

    @staticmethod
    def _fecha_desde_texto(texto):
        """Convierte dd/mm/aaaa (lo que ve el usuario en pantalla) a date."""
        try:
            fecha = datetime.strptime(texto.strip(), "%d/%m/%Y").date()
        except ValueError:
            raise DatoInvalido(
                "Fecha no válida. Usa el formato dd/mm/aaaa, por ejemplo 21/11/2001."
            )
        # la BD también lo exige (CHECK fecha_nacimiento <= CURRENT_DATE),
        # aquí se avisa antes para que no truene con error de PostgreSQL
        if fecha > date.today():
            raise DatoInvalido("La fecha de nacimiento no puede ser futura.")
        return fecha

    @staticmethod
    def _validar_nombre(nombre, apellidos):
        # CampoVacio recibe el NOMBRE del campo y arma el mensaje:
        # "El campo nombre es obligatorio."
        if not nombre.strip():
            raise CampoVacio("nombre")
        if not ControladorPacientes._nombre_valido(nombre):
            raise DatoInvalido(
                "El nombre solo puede contener letras, espacios, apóstrofes "
                "o guiones (mínimo 2 letras)."
            )
        if not apellidos.strip():
            raise CampoVacio("apellidos")
        if not ControladorPacientes._nombre_valido(apellidos):
            raise DatoInvalido(
                "Los apellidos solo pueden contener letras, espacios, "
                "apóstrofes o guiones (mínimo 2 letras)."
            )

    def _validar_formulario(self, nombre, apellidos, fecha_texto, telefono):
        self._validar_nombre(nombre, apellidos)
        if not fecha_texto.strip():
            raise CampoVacio("fecha de nacimiento")
        if not telefono.strip():
            raise CampoVacio("teléfono")
        if not self._telefono_valido(telefono.strip()):
            raise DatoInvalido(
                "El teléfono debe tener exactamente 10 dígitos y no puede "
                "ser una secuencia de dígitos repetidos."
            )
        return self._fecha_desde_texto(fecha_texto)

    def validar_registro(self, nombre, apellidos, fecha_texto, telefono):
        fecha_nacimiento = self._validar_formulario(
            nombre, apellidos, fecha_texto, telefono
        )
        if self.repositorio.existe_duplicado(
            nombre.strip(), apellidos.strip(), fecha_nacimiento
        ):
            raise DatoInvalido(
                "Ya existe un paciente con ese nombre y esa fecha de nacimiento."
            )

    def validar_actualizacion(self, nombre, apellidos, telefono, fecha_texto=None):
        self._validar_nombre(nombre, apellidos)
        if telefono.strip() and not self._telefono_valido(telefono.strip()):
            raise DatoInvalido(
                "El teléfono debe tener exactamente 10 dígitos y no puede "
                "ser una secuencia de dígitos repetidos."
            )
        if fecha_texto is not None:
            if not fecha_texto.strip():
                raise CampoVacio("fecha de nacimiento")
            return self._fecha_desde_texto(fecha_texto)

    # ---------- operaciones ----------

    def listar_pacientes(self, filtro="", incluir_bajas=False):
        if filtro:
            return self.repositorio.buscar(filtro, incluir_bajas)
        return self.repositorio.listar(incluir_bajas)

    def obtener_paciente(self, id_paciente):
        return self.repositorio.buscar_por_id(id_paciente)

    def registrar_paciente(
        self, nombre, apellidos, fecha_texto, sexo, telefono, correo="",
        usuario=None,
    ):
        fecha_nacimiento = self._validar_formulario(
            nombre, apellidos, fecha_texto, telefono
        )
        self._validar_correo(correo)
        try:
            paciente = self.repositorio.agregar(
                nombre.strip(),
                apellidos.strip(),
                fecha_nacimiento,
                sexo,
                telefono.strip(),
                correo.strip(),
            )
        except PacienteDuplicadoError as error:
            raise DatoInvalido(str(error))
        self._registrar_movimiento(ACCION_ALTA, paciente, "Alta de paciente", usuario)
        return paciente

    def actualizar_paciente(
        self,
        id_paciente,
        nombre,
        apellidos,
        telefono,
        correo="",
        fecha_texto=None,
        usuario=None,
        sexo=SIN_CAMBIO,
    ):
        # sexo: 'F', 'M', 'O', la etiqueta ("Femenino"...) o None (prefiere
        # no decir). Si no se manda, se queda el que ya tenía.
        fecha_nacimiento = self.validar_actualizacion(
            nombre, apellidos, telefono, fecha_texto
        )
        self._validar_correo(correo)
        argumentos_extra = {}
        if sexo is not SIN_CAMBIO:
            if sexo not in SEXOS and sexo not in ETIQUETAS_SEXO:
                raise DatoInvalido("Selecciona una opción de sexo válida.")
            argumentos_extra["sexo"] = codigo_sexo(sexo)
        actual = self.repositorio.buscar_por_id(id_paciente)
        antes = self._foto(actual) if actual else None
        paciente = self.repositorio.actualizar(
            id_paciente,
            nombre.strip(),
            apellidos.strip(),
            telefono.strip(),
            correo.strip(),
            fecha_nacimiento,
            **argumentos_extra,
        )
        if paciente is not None and antes is not None:
            cambios = self._describir_cambios(antes, paciente)
            if cambios:
                self._registrar_movimiento(ACCION_EDICION, paciente, cambios, usuario)
        return paciente

    def dar_de_baja_paciente(self, id_paciente, motivo, usuario=None):
        """Baja lógica: el paciente no se borra, se marca 'Baja' y queda
        en el historial con el motivo y quién lo hizo."""
        if not (motivo or "").strip():
            raise CampoVacio("motivo de la baja")
        if len(motivo.strip()) > 200:
            raise DatoInvalido("El motivo es muy largo (máximo 200 caracteres).")
        paciente = self.repositorio.buscar_por_id(id_paciente)
        if paciente is None:
            raise DatoInvalido("No se encontró al paciente seleccionado.")
        if not paciente.esta_activo:
            raise DatoInvalido("Ese paciente ya estaba dado de baja.")
        self.repositorio.dar_de_baja(id_paciente)
        self._registrar_movimiento(ACCION_BAJA, paciente, motivo.strip(), usuario)
        return paciente

    def reactivar_paciente(self, id_paciente, motivo="", usuario=None):
        paciente = self.repositorio.buscar_por_id(id_paciente)
        if paciente is None:
            raise DatoInvalido("No se encontró al paciente.")
        if paciente.esta_activo:
            raise DatoInvalido("Ese paciente ya está activo.")
        actualizado = self.repositorio.reactivar(id_paciente)
        if actualizado is None:
            raise DatoInvalido("No se pudo reactivar al paciente.")
        self._registrar_movimiento(
            ACCION_REACTIVACION, actualizado,
            (motivo or "").strip() or "Reactivado desde el historial", usuario,
        )
        return actualizado
