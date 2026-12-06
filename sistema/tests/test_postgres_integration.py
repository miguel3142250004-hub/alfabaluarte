import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from pathlib import Path
import re
import subprocess
import sys
from threading import Barrier
import unittest
from uuid import uuid4

import bcrypt
import psycopg

from src.config.base_datos import ConfiguracionBaseDatos, FabricaConexiones
from src.config.repositorios import crear_repositorios
from src.controllers.controlador_acceso import ControladorAcceso
from src.repositories.repositorio_citas import TraslapeDeHorarioError


class IntegracionPostgreSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("ALFABALUARTE_RUN_POSTGRES_INTEGRATION") != "1":
            raise unittest.SkipTest(
                "Define ALFABALUARTE_RUN_POSTGRES_INTEGRATION=1 para habilitar "
                "las pruebas con datos temporales."
            )

        configuracion = ConfiguracionBaseDatos.desde_entorno()
        host = configuracion.host.strip("[]").lower()
        if configuracion.nombre != "alfabaluarte_test" or host not in (
            "localhost",
            "127.0.0.1",
            "::1",
        ):
            raise RuntimeError(
                "Las pruebas de integración solo se ejecutan contra "
                "alfabaluarte_test en localhost."
            )

        cls.fabrica = FabricaConexiones(configuracion)
        cls.fabrica.verificar_esquema()
        with cls.fabrica.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT indexname
                    FROM pg_indexes
                    WHERE schemaname = 'clinica'
                      AND indexname IN (
                          'ux_personal_cedula_activa',
                          'ux_citas_personal',
                          'ux_citas_paciente'
                      )
                    """
                )
                indices = {fila[0] for fila in cursor.fetchall()}

        requeridos = {
            "ux_personal_cedula_activa",
            "ux_citas_personal",
            "ux_citas_paciente",
        }
        if indices != requeridos:
            raise RuntimeError(
                "Faltan índices de la migración en alfabaluarte_test: "
                + ", ".join(sorted(requeridos - indices))
            )

    def setUp(self):
        self.repositorios = crear_repositorios(self.fabrica)
        self.token = uuid4().hex[:12]
        self.personal_id = None
        self.usuario_nombre = None
        self.servicio_id = None
        self.pacientes_ids = []
        self.fecha_citas = date.today() + timedelta(days=30)
        self.contrasena_prueba = "Solo-Integracion-" + self.token
        self.addCleanup(self._limpiar_datos)

        personal = self.repositorios.personal.agregar(
            "Personal",
            self.token,
            "Psicoterapeuta",
            "Empleado",
            "IT-" + self.token,
            "Pruebas de integración",
        )
        self.personal_id = personal.id_personal

        for numero in range(1, 4):
            telefono = f"{uuid4().int % 10**10:010d}"
            paciente = self.repositorios.pacientes.agregar(
                f"Paciente {numero}",
                self.token,
                date(1980 + numero, 1, 1),
                "F",
                telefono,
                f"it-{self.token}-{numero}@example.test",
            )
            self.pacientes_ids.append(paciente.id_paciente)

        with self.fabrica.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO clinica.servicios
                        (nombre, duracion_minutos, estatus)
                    VALUES (%s, 30, TRUE)
                    RETURNING id_servicio
                    """,
                    ("Integración " + self.token,),
                )
                self.servicio_id = cursor.fetchone()[0]

                self.usuario_nombre = "it_" + self.token
                hash_contrasena = bcrypt.hashpw(
                    self.contrasena_prueba.encode("utf-8"),
                    bcrypt.gensalt(),
                ).decode("utf-8")
                cursor.execute(
                    """
                    INSERT INTO clinica.usuarios
                        (id_personal, rol, nombre_usuario, contrasena_hash)
                    VALUES (%s, 'profesional', %s, %s)
                    """,
                    (self.personal_id, self.usuario_nombre, hash_contrasena),
                )

    def _limpiar_datos(self):
        if (
            self.personal_id is None
            and self.servicio_id is None
            and not self.pacientes_ids
        ):
            return

        with self.fabrica.conectar() as conexion:
            with conexion.cursor() as cursor:
                if self.personal_id is not None:
                    cursor.execute(
                        "DELETE FROM clinica.citas WHERE id_personal = %s",
                        (self.personal_id,),
                    )
                if self.pacientes_ids:
                    cursor.execute(
                        "DELETE FROM clinica.citas WHERE id_paciente = ANY(%s)",
                        (self.pacientes_ids,),
                    )
                if self.usuario_nombre is not None:
                    cursor.execute(
                        """
                        DELETE FROM clinica.usuarios
                        WHERE nombre_usuario = %s AND id_personal = %s
                        """,
                        (self.usuario_nombre, self.personal_id),
                    )
                if self.pacientes_ids:
                    cursor.execute(
                        "DELETE FROM clinica.contactos_pacientes "
                        "WHERE id_paciente = ANY(%s)",
                        (self.pacientes_ids,),
                    )
                    cursor.execute(
                        "DELETE FROM clinica.consentimientos_pacientes "
                        "WHERE id_paciente = ANY(%s)",
                        (self.pacientes_ids,),
                    )
                    cursor.execute(
                        "DELETE FROM clinica.medios_contacto "
                        "WHERE id_paciente = ANY(%s)",
                        (self.pacientes_ids,),
                    )
                    cursor.execute(
                        "DELETE FROM clinica.pacientes WHERE id_paciente = ANY(%s)",
                        (self.pacientes_ids,),
                    )
                if self.personal_id is not None:
                    cursor.execute(
                        "DELETE FROM clinica.medios_contacto WHERE id_personal = %s",
                        (self.personal_id,),
                    )
                    cursor.execute(
                        "DELETE FROM clinica.horarios_personal "
                        "WHERE id_personal = %s",
                        (self.personal_id,),
                    )
                    cursor.execute(
                        "DELETE FROM clinica.personal_servicios "
                        "WHERE id_personal = %s",
                        (self.personal_id,),
                    )
                    cursor.execute(
                        "DELETE FROM clinica.personal WHERE id_personal = %s",
                        (self.personal_id,),
                    )
                if self.servicio_id is not None:
                    cursor.execute(
                        "DELETE FROM clinica.personal_servicios "
                        "WHERE id_servicio = %s",
                        (self.servicio_id,),
                    )
                    cursor.execute(
                        "DELETE FROM clinica.servicios WHERE id_servicio = %s",
                        (self.servicio_id,),
                    )

    def test_acceso_crud_agenda_concurrencia_y_persistencia_tras_reinicio(self):
        usuario = ControladorAcceso(self.repositorios.usuarios).iniciar_sesion(
            self.usuario_nombre,
            self.contrasena_prueba,
        )
        self.assertEqual(usuario.nombre_usuario, self.usuario_nombre)

        paciente = self.repositorios.pacientes.actualizar(
            self.pacientes_ids[0],
            nombre="Paciente actualizado",
            telefono="5551234567",
                       correo=f"actualizado-{self.token}@example.test",
            sexo="O",
        )
        self.assertEqual(paciente.telefono, "5551234567")
        self.assertEqual(paciente.sexo, "O")
        self.assertEqual(
            self.repositorios.pacientes.buscar_por_id(paciente.id_paciente).correo,
            f"actualizado-{self.token}@example.test",
        )

        personal = self.repositorios.personal.actualizar(
            self.personal_id,
            nombre="Personal actualizado",
        )
        self.assertEqual(personal.nombre, "Personal actualizado")
        self.assertTrue(
            any(
                servicio.id_servicio == self.servicio_id
                for servicio in self.repositorios.servicios.listar()
            )
        )

        primera = self.repositorios.citas.agregar(
            self.pacientes_ids[0],
            self.personal_id,
            self.servicio_id,
            self.fecha_citas,
            time(9),
            time(9, 30),
        )
        consecutiva = self.repositorios.citas.agregar(
            self.pacientes_ids[1],
            self.personal_id,
            self.servicio_id,
            self.fecha_citas,
            time(9, 30),
            time(10),
        )
        self.assertEqual(consecutiva.hora_inicio, time(9, 30))

        cancelada = self.repositorios.citas.cambiar_estado(
            primera.id_cita,
            "cancelada",
            "Prueba de liberación de horario",
        )
        self.assertEqual(cancelada.motivo_cancelacion, "Prueba de liberación de horario")
        reusada = self.repositorios.citas.agregar(
            self.pacientes_ids[2],
            self.personal_id,
            self.servicio_id,
            self.fecha_citas,
            time(9),
            time(9, 30),
        )

        ausente = self.repositorios.citas.cambiar_estado(
            consecutiva.id_cita,
            "no_asistio",
        )
        self.assertEqual(ausente.estado, "no_asistio")
        self.repositorios.citas.agregar(
            self.pacientes_ids[0],
            self.personal_id,
            self.servicio_id,
            self.fecha_citas,
            time(9, 30),
            time(10),
        )

        barrera = Barrier(2)

        def reservar_concurrentemente(id_paciente):
            barrera.wait(timeout=10)
            try:
                cita = self.repositorios.citas.agregar(
                    id_paciente,
                    self.personal_id,
                    self.servicio_id,
                    self.fecha_citas,
                    time(11),
                    time(11, 30),
                )
                return cita, False
            except TraslapeDeHorarioError:
                return None, True

        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(
                executor.map(
                    reservar_concurrentemente,
                    self.pacientes_ids[1:3],
                )
            )
        ganadoras = [cita for cita, conflicto in resultados if not conflicto]
        conflictos = [resultado[1] for resultado in resultados if resultado[1]]
        self.assertEqual(len(ganadoras), 1)
        self.assertEqual(conflictos, [True])

        cita_persistida = self.repositorios.citas.buscar_por_id(
            ganadoras[0].id_cita
        )
        self.assertEqual(cita_persistida.estado, "pendiente")
        self.assertTrue(
            any(
                cita.id_cita == reusada.id_cita
                for cita in self.repositorios.citas.listar(self.fecha_citas)
            )
        )

        script = """
import sys
from src.config.base_datos import FabricaConexiones
from src.config.repositorios import crear_repositorios

repositorios = crear_repositorios(FabricaConexiones())
paciente = repositorios.pacientes.buscar_por_id(int(sys.argv[1]))
personal = repositorios.personal.buscar_por_id(int(sys.argv[2]))
servicio = repositorios.servicios.buscar_por_id(int(sys.argv[3]))
cita = repositorios.citas.buscar_por_id(int(sys.argv[4]))
usuario = repositorios.usuarios.buscar_por_nombre_usuario(sys.argv[5])
correcto = (
    paciente is not None
    and paciente.nombre == "Paciente actualizado"
    and personal is not None
    and personal.nombre == "Personal actualizado"
    and servicio is not None
    and cita is not None
    and usuario is not None
)
print("OK" if correcto else "MISSING")
"""
        resultado = subprocess.run(
            [
                sys.executable,
                "-c",
                script,
                str(self.pacientes_ids[0]),
                str(self.personal_id),
                str(self.servicio_id),
                str(ganadoras[0].id_cita),
                self.usuario_nombre,
            ],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        self.assertEqual(resultado.stdout.strip(), "OK", resultado.stderr)

    def test_migracion_detecta_duplicado_y_revierte_sin_alterar_filas_o_indice(self):
        ruta_migracion = (
            Path(__file__).resolve().parents[1]
            / "database"
            / "05_migracion_indices_persistencia.sql"
        )
        contenido = ruta_migracion.read_text(encoding="utf-8")
        guardia = re.search(
            r"DO\s+\$migration\$.*?\$migration\$;",
            contenido,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if guardia is None:
            self.fail("No se encontró el bloque de prevalidación de la migración.")

        with self.fabrica.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT indexdef
                    FROM pg_indexes
                    WHERE schemaname = 'clinica'
                      AND indexname = 'ux_personal_cedula_activa'
                    """
                )
                definicion_original = cursor.fetchone()[0]

        conexion = self.fabrica.conectar()
        try:
            with conexion.cursor() as cursor:
                cursor.execute("DROP INDEX clinica.ux_personal_cedula_activa")
                cursor.execute(
                    """
                    INSERT INTO clinica.personal
                        (id_personal, num_empleado, nombre, primer_apellido,
                         puesto, cedula_profesional, estatus)
                    OVERRIDING SYSTEM VALUE
                    VALUES (%s, %s, 'Temporal', 'Migración',
                            'Psicoterapeuta', %s, TRUE)
                    """,
                    (
                        -(int(self.token[:8], 16) % (2**31 - 1)) - 1,
                        "ITM-" + self.token,
                        "IT-" + self.token,
                    ),
                )
                with self.assertRaises(psycopg.errors.RaiseException) as error:
                    cursor.execute(guardia.group(0))
                self.assertIn("cédulas repetidas", str(error.exception))
        finally:
            conexion.rollback()
            conexion.close()

        with self.fabrica.conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT indexdef
                    FROM pg_indexes
                    WHERE schemaname = 'clinica'
                      AND indexname = 'ux_personal_cedula_activa'
                    """
                )
                self.assertEqual(cursor.fetchone()[0], definicion_original)
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM clinica.personal
                    WHERE estatus
                      AND lower(btrim(cedula_profesional)) = lower(%s)
                    """,
                    ("IT-" + self.token,),
                )
                self.assertEqual(cursor.fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
