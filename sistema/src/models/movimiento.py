"""
Modelo Movimiento (historial de movimientos).

Cada vez que se da de alta, se edita, se da de baja o se reactiva a un
empleado o a un paciente, queda un registro aquí: QUÉ pasó, A QUIÉN, QUIÉN
lo hizo, CUÁNDO y POR QUÉ (motivo). Nada se borra del sistema; la baja es
lógica y este historial es la evidencia.

Los campos son los mismos de la tabla `bitacora` de la base de datos
(01_ddl.sql): id_usuario, accion, tabla, id_registro, descripcion,
fecha_hora. Así, cuando se conecte PostgreSQL, cada Movimiento se guarda
tal cual en esa tabla.
"""

ACCION_ALTA = "ALTA"
ACCION_EDICION = "EDICIÓN"
ACCION_BAJA = "BAJA"
ACCION_REACTIVACION = "REACTIVACIÓN"
ACCIONES = (ACCION_ALTA, ACCION_EDICION, ACCION_BAJA, ACCION_REACTIVACION)

# tabla (como en la BD) -> nombre que ve el usuario
MODULOS = {"personal": "Personal", "pacientes": "Pacientes"}

# Los datos de ejemplo de la BD (02_dml.sql) usan otras palabras para la
# misma acción; en pantalla se muestran con las del historial.
ACCIONES_EQUIVALENTES = {"INSERTAR": ACCION_ALTA, "ACTUALIZAR": ACCION_EDICION}


class Movimiento:

    def __init__(self, id_movimiento, fecha_hora, accion, tabla, id_registro,
                 referencia, nombre_registro, descripcion="",
                 id_usuario=None, nombre_usuario=""):
        self.__id_movimiento = id_movimiento
        self.__fecha_hora = fecha_hora
        self.__accion = accion
        self.__tabla = tabla
        self.__id_registro = id_registro
        self.__referencia = referencia            # EMP-003 / PAC-0001
        self.__nombre_registro = nombre_registro  # a quién se le hizo
        self.__descripcion = descripcion          # motivo o detalle
        self.__id_usuario = id_usuario
        self.__nombre_usuario = nombre_usuario    # quién lo hizo

    @property
    def id_movimiento(self):
        return self.__id_movimiento

    @property
    def fecha_hora(self):
        return self.__fecha_hora

    @property
    def fecha_hora_texto(self):
        return self.__fecha_hora.strftime("%d/%m/%Y %H:%M")

    @property
    def accion(self):
        return ACCIONES_EQUIVALENTES.get(self.__accion, self.__accion)

    @property
    def tabla(self):
        return self.__tabla

    @property
    def modulo(self):
        return MODULOS.get(self.__tabla, self.__tabla)

    @property
    def id_registro(self):
        return self.__id_registro

    @property
    def referencia(self):
        return self.__referencia

    @property
    def nombre_registro(self):
        return self.__nombre_registro

    @property
    def descripcion(self):
        return self.__descripcion

    @property
    def id_usuario(self):
        return self.__id_usuario

    @property
    def nombre_usuario(self):
        return self.__nombre_usuario or "Sistema"

    @property
    def es_baja(self):
        return self.__accion == ACCION_BAJA
