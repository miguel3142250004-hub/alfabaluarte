"""
Controlador de Pacientes.

Aquí viven las reglas de negocio (RN-01 duplicados, teléfono de 10 dígitos,
formato de fecha). La vista (pagina_pacientes.py) solo dibuja botones,
tablas y campos de texto; nunca valida nada por su cuenta — así lo pide la
guía de arquitectura ("Cero reglas de negocio en las vistas").
"""

from datetime import datetime

from src.config.repositorios import repositorio_pacientes
from src.exceptions.errores import CampoVacio, DatoInvalido
from src.repositories.repositorio_pacientes import PacienteDuplicadoError

class ControladorPacientes:

    def __init__(self):
        self.repositorio = repositorio_pacientes
    # ---------- validaciones ----------

    @staticmethod
    def _telefono_valido(telefono):
        return len(telefono) == 10 and telefono.isdigit()

    @staticmethod
    def _fecha_desde_texto(texto):
        """Convierte dd/mm/aaaa (lo que ve el usuario en pantalla) a date."""
        try:
            return datetime.strptime(texto.strip(), "%d/%m/%Y").date()
        except ValueError:
            raise DatoInvalido(
                "Fecha no válida. Usa el formato dd/mm/aaaa, por ejemplo 21/11/2001."
            )

    @staticmethod
    def _validar_nombre(nombre, apellidos):
        # CampoVacio recibe el NOMBRE del campo y arma el mensaje:
        # "El campo nombre es obligatorio."
        if not nombre.strip():
            raise CampoVacio("nombre")
        if not apellidos.strip():
            raise CampoVacio("apellidos")

    def _validar_formulario(self, nombre, apellidos, fecha_texto, telefono):
        self._validar_nombre(nombre, apellidos)
        if not fecha_texto.strip():
            raise CampoVacio("fecha de nacimiento")
        if not telefono.strip():
            raise CampoVacio("teléfono")
        if not self._telefono_valido(telefono.strip()):
            raise DatoInvalido("El teléfono debe tener exactamente 10 dígitos.")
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
            raise DatoInvalido("El teléfono debe tener exactamente 10 dígitos.")
        if fecha_texto is not None:
            if not fecha_texto.strip():
                raise CampoVacio("fecha de nacimiento")
            return self._fecha_desde_texto(fecha_texto)

    # ---------- operaciones ----------

    def listar_pacientes(self, filtro=""):
        if filtro:
            return self.repositorio.buscar(filtro)
        return self.repositorio.listar()

    def obtener_paciente(self, id_paciente):
        return self.repositorio.buscar_por_id(id_paciente)

    def registrar_paciente(
        self, nombre, apellidos, fecha_texto, sexo, telefono, correo=""
    ):
        fecha_nacimiento = self._validar_formulario(
            nombre, apellidos, fecha_texto, telefono
        )
        try:
            return self.repositorio.agregar(
                nombre.strip(),
                apellidos.strip(),
                fecha_nacimiento,
                sexo,
                telefono.strip(),
                correo.strip(),
            )
        except PacienteDuplicadoError as error:
            raise DatoInvalido(str(error))

    def actualizar_paciente(
        self,
        id_paciente,
        nombre,
        apellidos,
        telefono,
        correo="",
        fecha_texto=None,
    ):
        fecha_nacimiento = self.validar_actualizacion(
            nombre, apellidos, telefono, fecha_texto
        )
        return self.repositorio.actualizar(
            id_paciente,
            nombre.strip(),
            apellidos.strip(),
            telefono.strip(),
            correo.strip(),
            fecha_nacimiento,
        )

    def dar_de_baja_paciente(self, id_paciente):
        return self.repositorio.dar_de_baja(id_paciente)
