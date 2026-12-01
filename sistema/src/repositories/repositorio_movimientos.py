"""
Repositorio del historial de movimientos.

Mientras no se conecta PostgreSQL, el historial vive en una lista en
memoria (mismo criterio que los demás repositorios). Al conectar la BD,
`registrar` hará un INSERT en la tabla `bitacora` y `listar` un SELECT.

Solo se AGREGAN registros: un historial no se edita ni se borra.
"""

from datetime import datetime

from src.models.movimiento import Movimiento
from src.utils.texto import normalizar


# Igual que bitacora.descripcion VARCHAR(300) en 01_ddl.sql
LARGO_MAXIMO_DESCRIPCION = 300


class RepositorioMovimientos:

    def __init__(self):
        self._movimientos = []
        self._siguiente_id = 1

    def registrar(self, accion, tabla, id_registro, referencia,
                  nombre_registro, descripcion="", usuario=None,
                  fecha_hora=None):
        movimiento = Movimiento(
            self._siguiente_id,
            fecha_hora or datetime.now(),
            accion, tabla, id_registro, referencia, nombre_registro,
            (descripcion or "")[:LARGO_MAXIMO_DESCRIPCION],
            getattr(usuario, "id_usuario", None),
            getattr(usuario, "nombre_completo", ""),
        )
        self._movimientos.append(movimiento)
        self._siguiente_id += 1
        return movimiento

    def listar(self, tabla=None, accion=None, texto=""):
        """Del más reciente al más antiguo, con filtros opcionales."""
        resultado = [
            m for m in self._movimientos
            if (tabla is None or m.tabla == tabla)
            and (accion is None or m.accion == accion)
        ]
        texto = normalizar(texto)
        if texto:
            resultado = [
                m for m in resultado
                if texto in normalizar(m.referencia)
                or texto in normalizar(m.nombre_registro)
                or texto in normalizar(m.descripcion)
                or texto in normalizar(m.nombre_usuario)
            ]
        return sorted(resultado, key=lambda m: (m.fecha_hora, m.id_movimiento),
                      reverse=True)

    def buscar_por_id(self, id_movimiento):
        for m in self._movimientos:
            if m.id_movimiento == id_movimiento:
                return m
        return None
