import unittest
from unittest.mock import Mock

import bcrypt

from src.controllers.controlador_acceso import ControladorAcceso
from src.exceptions.errores import CredencialesInvalidas, UsuarioInactivo
from src.config.base_datos import ErrorConexionBaseDatos
from src.repositories.repositorio_usuarios import RepositorioUsuarios


class CursorFalso:
    def __init__(self, fila):
        self.fila = fila
        self.consulta = None
        self.parametros = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, consulta, parametros):
        self.consulta = consulta
        self.parametros = parametros

    def fetchone(self):
        return self.fila


class ConexionFalsa:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class RepositorioUsuariosTests(unittest.TestCase):
    def crear_repositorio(self, fila):
        cursor = CursorFalso(fila)
        fabrica = Mock()
        fabrica.conectar.return_value = ConexionFalsa(cursor)
        return RepositorioUsuarios(fabrica), fabrica, cursor

    def test_busca_usuario_en_postgresql_y_mapea_personal(self):
        hash_clave = bcrypt.hashpw(b"clave-valida", bcrypt.gensalt()).decode()
        fila = (7, "avilla", hash_clave, "profesional", "Andrés", "Villa", "Ruiz", True, True)
        repositorio, fabrica, cursor = self.crear_repositorio(fila)

        usuario = repositorio.buscar_por_nombre_usuario("AVILLA")

        self.assertEqual(usuario.id_usuario, 7)
        self.assertEqual(usuario.nombre_completo, "Andrés Villa Ruiz")
        self.assertTrue(usuario.activo)
        self.assertIn("clinica.usuarios", cursor.consulta)
        self.assertIn("clinica.personal", cursor.consulta)
        self.assertEqual(cursor.parametros, ("AVILLA",))
        fabrica.conectar.assert_called_once()

    def test_usuario_inexistente_no_se_autentica(self):
        repositorio, _fabrica, _cursor = self.crear_repositorio(None)

        with self.assertRaises(CredencialesInvalidas):
            ControladorAcceso(repositorio).iniciar_sesion("nadie", "clave")

    def test_contrasena_incorrecta_no_se_autentica(self):
        hash_clave = bcrypt.hashpw(b"clave-valida", bcrypt.gensalt()).decode()
        fila = (7, "avilla", hash_clave, "profesional", "Andrés", "Villa", "Ruiz", True, True)
        repositorio, _fabrica, _cursor = self.crear_repositorio(fila)

        with self.assertRaises(CredencialesInvalidas):
            ControladorAcceso(repositorio).iniciar_sesion("avilla", "incorrecta")

    def test_credenciales_validas_autentican_al_usuario(self):
        hash_clave = bcrypt.hashpw(b"clave-valida", bcrypt.gensalt()).decode()
        fila = (7, "avilla", hash_clave, "profesional", "Andrés", "Villa", "Ruiz", True, True)
        repositorio, _fabrica, _cursor = self.crear_repositorio(fila)

        usuario = ControladorAcceso(repositorio).iniciar_sesion(
            "avilla", "clave-valida"
        )

        self.assertEqual(usuario.nombre_usuario, "avilla")

    def test_error_de_base_de_datos_se_propaga(self):
        fabrica = Mock()
        fabrica.conectar.side_effect = ErrorConexionBaseDatos(
            "No fue posible conectar con la base PostgreSQL configurada."
        )

        with self.assertRaises(ErrorConexionBaseDatos):
            RepositorioUsuarios(fabrica).buscar_por_nombre_usuario("avilla")

    def test_usuario_inactivo_no_se_autentica(self):
        hash_clave = bcrypt.hashpw(b"clave-valida", bcrypt.gensalt()).decode()
        fila = (7, "avilla", hash_clave, "profesional", "Andrés", "Villa", "Ruiz", False, True)
        repositorio, _fabrica, _cursor = self.crear_repositorio(fila)

        with self.assertRaises(UsuarioInactivo):
            ControladorAcceso(repositorio).iniciar_sesion("avilla", "clave-valida")

    def test_personal_inactivo_invalida_el_acceso(self):
        hash_clave = bcrypt.hashpw(b"clave-valida", bcrypt.gensalt()).decode()
        fila = (7, "avilla", hash_clave, "profesional", "Andrés", "Villa", "Ruiz", True, False)
        repositorio, _fabrica, _cursor = self.crear_repositorio(fila)

        with self.assertRaises(UsuarioInactivo):
            ControladorAcceso(repositorio).iniciar_sesion("avilla", "clave-valida")


if __name__ == "__main__":
    unittest.main()
