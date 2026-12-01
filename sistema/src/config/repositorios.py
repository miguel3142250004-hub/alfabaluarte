""" 
Aqui se van a poner los repositorios compartidos
de todo el sistema, para separarlo de cada repositorio por separado
y asi poder herdarlo de una mejor manera

"""

from src.repositories.repositorio_citas import RepositorioCitas
from src.repositories.repositorio_movimientos import RepositorioMovimientos
from src.repositories.repositorio_pacientes import RepositorioPacientes
from src.repositories.repositorio_personal import RepositorioPersonal
from src.repositories.repositorio_servicios import RepositorioServicios

repositorio_pacientes = RepositorioPacientes()
repositorio_personal = RepositorioPersonal()
repositorio_servicios = RepositorioServicios()
repositorio_citas = RepositorioCitas()
repositorio_movimientos = RepositorioMovimientos()  # historial (bitácora)
