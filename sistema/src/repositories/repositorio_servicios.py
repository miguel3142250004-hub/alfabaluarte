"""
Catálogo de Servicios.

No es un módulo con alta/edición propio todavía (eso no se pidió);
solo sirve para llenar el combo de "servicio" en Agenda con los mismos
10 servicios que ya existen en clinica.servicios, y para calcular la
hora_fin de una cita a partir de la duración de cada servicio.
"""


class Servicio:

    def __init__(self, id_servicio, nombre, duracion_minutos):
        self.id_servicio = id_servicio
        self.nombre = nombre
        self.duracion_minutos = duracion_minutos


class RepositorioServicios:

    def __init__(self):
        self._servicios = [
            Servicio(1, "Primera consulta de psicología", 60),
            Servicio(2, "Sesión individual de psicología", 50),
            Servicio(3, "Terapia de pareja", 60),
            Servicio(4, "Consulta de medicina general", 30),
            Servicio(5, "Consulta de nutrición", 45),
            Servicio(6, "Sesión de fisioterapia", 45),
            Servicio(7, "Psiquiatría", 50),
            Servicio(8, "Terapia familiar", 60),
            Servicio(9, "Evaluación psicométrica", 90),
            Servicio(10, "Consulta de seguimiento", 30),
        ]

    def listar(self):
        return list(self._servicios)

    def buscar_por_id(self, id_servicio):
        for s in self._servicios:
            if s.id_servicio == id_servicio:
                return s
        return None

    def buscar_por_nombre(self, nombre):
        for s in self._servicios:
            if s.nombre == nombre:
                return s
        return None
