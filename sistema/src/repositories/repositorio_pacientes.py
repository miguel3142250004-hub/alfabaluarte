"""
Repositorio de Pacientes.

Mientras no se conecta PostgreSQL (A11), guardamos los pacientes en una
lista privada en memoria, igual que RepositorioUsuarios en el módulo de
login. Cuando se integre la base de datos, solo se reescribe el interior
de esta clase: los controladores y las vistas no cambian.
"""

from datetime import date

from src.models.paciente import Paciente


class PacienteDuplicadoError(Exception):
    """Mismo nombre + apellidos + fecha de nacimiento ya registrados (RN-01)."""


class RepositorioPacientes:

    def __init__(self):
        # Datos de ejemplo, igual que pide la guía de arquitectura
        # ("Datos simulados en repositorios").
        self._pacientes = [
            Paciente(
                1,
                "PAC-0001",
                "Jessica",
                "Cisley Ramírez",
                date(1990, 4, 12),
                "F",
                "6181234567",
                "jessica@example.com",
            ),
            Paciente(
                2,
                "PAC-0002",
                "Mario",
                "López Treviño",
                date(1985, 9, 3),
                "M",
                "6187654321",
                "",
            ),
        ]
        self._siguiente_id = 3
        self._siguiente_folio = 3

    def listar(self, incluir_bajas=False):
        if incluir_bajas:
            return list(self._pacientes)
        return [p for p in self._pacientes if p.esta_activo]

    def buscar(self, texto):
        """Filtra por folio, nombre o apellidos (A10: 'buscar por nombre/folio')."""
        texto = texto.strip().lower()
        if not texto:
            return self.listar()
        return [
            p
            for p in self._pacientes
            if texto in p.folio.lower()
            or texto in p.nombre.lower()
            or texto in p.apellidos.lower()
        ]

    def buscar_por_id(self, id_paciente):
        for p in self._pacientes:
            if p.id_paciente == id_paciente:
                return p
        return None

    def existe_duplicado(self, nombre, apellidos, fecha_nacimiento, excluir_id=None):
        for p in self._pacientes:
            if p.id_paciente == excluir_id:
                continue
            if (
                p.nombre.strip().lower() == nombre.strip().lower()
                and p.apellidos.strip().lower() == apellidos.strip().lower()
                and p.fecha_nacimiento == fecha_nacimiento
            ):
                return True
        return False

    def agregar(self, nombre, apellidos, fecha_nacimiento, sexo, telefono, correo=""):
        if self.existe_duplicado(nombre, apellidos, fecha_nacimiento):
            raise PacienteDuplicadoError(
                "Ya existe un paciente con ese nombre y esa fecha de nacimiento."
            )
        folio = f"PAC-{self._siguiente_folio:04d}"
        paciente = Paciente(
            self._siguiente_id,
            folio,
            nombre,
            apellidos,
            fecha_nacimiento,
            sexo,
            telefono,
            correo,
        )
        self._pacientes.append(paciente)
        self._siguiente_id += 1
        self._siguiente_folio += 1
        return paciente

    def actualizar(
        self,
        id_paciente,
        nombre=None,
        apellidos=None,
        telefono=None,
        correo=None,
        fecha_nacimiento=None,
    ):
        paciente = self.buscar_por_id(id_paciente)
        if paciente is None:
            return None
        paciente.actualizar_datos(
            nombre,
            apellidos,
            telefono,
            correo,
            fecha_nacimiento,
        )
        return paciente

    def dar_de_baja(self, id_paciente):
        paciente = self.buscar_por_id(id_paciente)
        if paciente is not None:
            paciente.dar_de_baja()
        return paciente
