import ast
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

import psycopg


class ErrorConfiguracionBaseDatos(RuntimeError):
    """La configuración necesaria para conectar a PostgreSQL es inválida."""


class ErrorConexionBaseDatos(RuntimeError):
    """No se pudo establecer una conexión con PostgreSQL."""


def _leer_archivo_conexion(ruta=None, plantilla=None):
    if getattr(sys, "frozen", False):
        # en el .exe, connection.py va junto al ejecutable
        directorio = Path(sys.executable).resolve().parent
    else:
        directorio = Path(__file__).resolve().parents[2]
    if ruta is None:
        ruta = directorio / "connection.py"
    if plantilla is None:
        plantilla = directorio / "connection.example.py"
    ruta = Path(ruta)
    plantilla = Path(plantilla)

    try:
        if not ruta.exists():
            shutil.copyfile(plantilla, ruta)
        contenido = ruta.read_text(encoding="utf-8")
    except OSError:
        raise ErrorConfiguracionBaseDatos(
            "No se pudo crear o leer sistema/connection.py."
        ) from None

    try:
        arbol = ast.parse(contenido, filename=str(ruta))
    except SyntaxError:
        raise ErrorConfiguracionBaseDatos(
            "sistema/connection.py contiene un error de sintaxis."
        ) from None

    nombres_permitidos = {
        "PGHOST",
        "PGPORT",
        "PGDATABASE",
        "PGUSER",
        "PGPASSWORD",
    }
    valores = {}
    for instruccion in arbol.body:
        if (
            not isinstance(instruccion, ast.Assign)
            or len(instruccion.targets) != 1
            or not isinstance(instruccion.targets[0], ast.Name)
        ):
            continue
        nombre = instruccion.targets[0].id
        if nombre not in nombres_permitidos:
            continue
        try:
            valor = ast.literal_eval(instruccion.value)
        except (TypeError, ValueError):
            raise ErrorConfiguracionBaseDatos(
                f"El valor de {nombre} en sistema/connection.py debe ser texto."
            )

        if not isinstance(valor, str):
            raise ErrorConfiguracionBaseDatos(
                f"El valor de {nombre} en sistema/connection.py debe ser texto."
            )
        valores[nombre] = valor

    return valores


@dataclass(frozen=True)
class ConfiguracionBaseDatos:
    host: str
    nombre: str
    usuario: str
    contrasena: str = field(repr=False)
    puerto: int = 5432

    @classmethod
    def desde_entorno(cls, entorno=None):
        if entorno is None:
            variables = _leer_archivo_conexion()
            variables.update(os.environ)
            variables.setdefault("PGHOST", "localhost")
            variables.setdefault("PGDATABASE", "alfabaluarte")
        else:
            variables = entorno

        nombres_requeridos = {
            "host": "PGHOST",
            "nombre": "PGDATABASE",
            "usuario": "PGUSER",
            "contrasena": "PGPASSWORD",
        }
        valores = {
            campo: variables.get(nombre, "").strip()
            for campo, nombre in nombres_requeridos.items()
        }
        faltantes = [
            nombre
            for campo, nombre in nombres_requeridos.items()
            if not valores[campo]
        ]
        if faltantes:
            raise ErrorConfiguracionBaseDatos(
                "Faltan valores de conexión: "
                + ", ".join(faltantes)
                + ". Edita sistema/connection.py o define las variables de entorno."
            )

        texto_puerto = variables.get("PGPORT", "5432").strip()
        try:
            puerto = int(texto_puerto)
        except ValueError:
            raise ErrorConfiguracionBaseDatos(
                "La variable PGPORT debe ser un número entre 1 y 65535."
            ) from None
        if not 1 <= puerto <= 65535:
            raise ErrorConfiguracionBaseDatos(
                "La variable PGPORT debe ser un número entre 1 y 65535."
            )

        return cls(puerto=puerto, **valores)


class FabricaConexiones:
    def __init__(self, configuracion=None):
        self._configuracion = (
            configuracion
            if configuracion is not None
            else ConfiguracionBaseDatos.desde_entorno()
        )

    def conectar(self):
        try:
            return psycopg.connect(
                host=self._configuracion.host,
                port=self._configuracion.puerto,
                dbname=self._configuracion.nombre,
                user=self._configuracion.usuario,
                password=self._configuracion.contrasena,
                connect_timeout=5,
            )
        except psycopg.Error:
            raise ErrorConexionBaseDatos(
                "No fue posible conectar con la base PostgreSQL configurada."
            ) from None

    def verificar_esquema(self):
        tablas = (
            "clinica.usuarios",
            "clinica.personal",
            "clinica.pacientes",
            "clinica.medios_contacto",
            "clinica.servicios",
            "clinica.citas",
        )
        consulta = """
            SELECT to_regclass('clinica.usuarios'),
                   to_regclass('clinica.personal'),
                   to_regclass('clinica.pacientes'),
                   to_regclass('clinica.medios_contacto'),
                   to_regclass('clinica.servicios'),
                   to_regclass('clinica.citas')
        """
        try:
            with self.conectar() as conexion:
                with conexion.cursor() as cursor:
                    cursor.execute(consulta)
                    presentes = cursor.fetchone()
        except psycopg.Error:
            raise ErrorConexionBaseDatos(
                "No fue posible validar el esquema PostgreSQL requerido."
            ) from None
        faltantes = [
            tabla for tabla, presente in zip(tablas, presentes) if presente is None
        ]
        if faltantes:
            raise ErrorConfiguracionBaseDatos(
                "La base configurada no contiene todas las tablas requeridas: "
                + ", ".join(faltantes)
                + "."
            )
