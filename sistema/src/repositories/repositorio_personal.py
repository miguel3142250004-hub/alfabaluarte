"""
Repositorio de Personal.

Mientras no se conecta PostgreSQL, guardamos al personal en una lista en
memoria — igual criterio que RepositorioPacientes y RepositorioUsuarios.

Los 10 registros de ejemplo son los MISMOS que ya existen en la base de
datos real del proyecto (clinica.personal), para que cuando se conecte
PostgreSQL los datos ya coincidan y no haya que inventar nada de nuevo.
"""

from src.models.personal import Personal


class CedulaDuplicadaError(Exception):
    """Ya existe otro empleado activo con esa misma cédula profesional."""


class RepositorioPersonal:

    def __init__(self):
        self._personal = [
            Personal(1, "EMP-001", "Marcela", "Ibarra Soto", "Administración",
                     "Empleado"),
            Personal(2, "EMP-002", "Laura", "Quintero Pérez", "Recepción",
                     "Empleado"),
            Personal(3, "EMP-003", "Andrés", "Villa Ruiz", "Terapeuta",
                     "Empleado", "CED-100003", "Psicología clínica"),
            Personal(4, "EMP-004", "Sofía", "Barraza", "Terapeuta",
                     "Empleado", "CED-100004", "Psicología infantil"),
            Personal(5, "EMP-005", "Diego", "Cuevas Lara", "Terapeuta",
                     "Prestador de servicios", "CED-100005", "Terapia de pareja"),
            Personal(6, "EMP-006", "Patricia", "Herrera Mora", "Médico",
                     "Empleado", "CED-100006", "Medicina general"),
            Personal(7, "EMP-007", "Ricardo", "Salas Vega", "Nutriólogo",
                     "Colaborador", "CED-100007", "Nutrición clínica"),
            Personal(8, "EMP-008", "Elena", "Rangel Cruz", "Trabajo social",
                     "Empleado"),
            Personal(9, "EMP-009", "Mario", "Gómez Díaz", "Fisioterapeuta",
                     "Prestador de servicios", "CED-100009", "Rehabilitación"),
            Personal(10, "EMP-010", "Carla", "Díaz Núñez", "Enfermería",
                     "Empleado", "CED-100010", "Enfermería general"),
        ]
        self._siguiente_id = 11
        self._siguiente_num_empleado = 11

    def listar(self, incluir_bajas=False):
        if incluir_bajas:
            return list(self._personal)
        return [p for p in self._personal if p.esta_activo]

    def buscar(self, texto):
        texto = texto.strip().lower()
        if not texto:
            return self.listar()
        return [
            p for p in self._personal
            if texto in p.num_empleado.lower()
            or texto in p.nombre_completo.lower()
            or texto in p.puesto.lower()
        ]

    def buscar_por_id(self, id_personal):
        for p in self._personal:
            if p.id_personal == id_personal:
                return p
        return None

    def listar_por_puesto(self, puesto, incluir_bajas=False):
        return [p for p in self.listar(incluir_bajas) if p.puesto == puesto]

    def existe_cedula_duplicada(self, cedula_profesional, excluir_id=None):
        cedula_profesional = (cedula_profesional or "").strip()
        if not cedula_profesional:
            return False
        for p in self._personal:
            if p.id_personal == excluir_id or not p.esta_activo:
                continue
            if p.cedula_profesional.strip().lower() == cedula_profesional.lower():
                return True
        return False

    def agregar(self, nombre, apellidos, puesto, tipo_vinculacion,
                cedula_profesional="", especialidad=""):
        if self.existe_cedula_duplicada(cedula_profesional):
            raise CedulaDuplicadaError(
                "Ya hay otro empleado activo registrado con esa cédula profesional."
            )
        num_empleado = f"EMP-{self._siguiente_num_empleado:03d}"
        empleado = Personal(
            self._siguiente_id, num_empleado, nombre, apellidos, puesto,
            tipo_vinculacion, cedula_profesional, especialidad,
        )
        self._personal.append(empleado)
        self._siguiente_id += 1
        self._siguiente_num_empleado += 1
        return empleado

    def actualizar(self, id_personal, nombre=None, apellidos=None, puesto=None,
                    tipo_vinculacion=None, cedula_profesional=None,
                    especialidad=None):
        empleado = self.buscar_por_id(id_personal)
        if empleado is None:
            return None
        if cedula_profesional is not None and self.existe_cedula_duplicada(
                cedula_profesional, excluir_id=id_personal):
            raise CedulaDuplicadaError(
                "Ya hay otro empleado activo registrado con esa cédula profesional."
            )
        empleado.actualizar_datos(
            nombre, apellidos, puesto, tipo_vinculacion,
            cedula_profesional, especialidad,
        )
        return empleado

    def dar_de_baja(self, id_personal):
        empleado = self.buscar_por_id(id_personal)
        if empleado is not None:
            empleado.dar_de_baja()
        return empleado
