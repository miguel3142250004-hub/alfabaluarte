from dataclasses import dataclass

from src.repositories.repositorio_citas import RepositorioCitas
from src.repositories.repositorio_movimientos import RepositorioMovimientos
from src.repositories.repositorio_pacientes import RepositorioPacientes
from src.repositories.repositorio_personal import RepositorioPersonal
from src.repositories.repositorio_servicios import RepositorioServicios
from src.repositories.repositorio_usuarios import RepositorioUsuarios


@dataclass(frozen=True)
class RepositoriosAplicacion:
    usuarios: RepositorioUsuarios
    pacientes: RepositorioPacientes
    personal: RepositorioPersonal
    servicios: RepositorioServicios
    citas: RepositorioCitas
    movimientos: RepositorioMovimientos


def crear_repositorios(fabrica_conexiones):
    """Crea todos los repositorios compartiendo UNA sola fábrica de conexiones.

    Así la conexión PostgreSQL se configura en un único punto y tanto los
    repositorios de Dylan como el historial de Karol usan la misma base.
    """
    return RepositoriosAplicacion(
        usuarios=RepositorioUsuarios(fabrica_conexiones),
        pacientes=RepositorioPacientes(fabrica_conexiones),
        personal=RepositorioPersonal(fabrica_conexiones),
        servicios=RepositorioServicios(fabrica_conexiones),
        citas=RepositorioCitas(fabrica_conexiones),
        movimientos=RepositorioMovimientos(fabrica_conexiones),
    )
