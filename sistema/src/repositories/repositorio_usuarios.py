from src.models.usuario import Usuario


class RepositorioUsuarios:
   

    def __init__(self):
        self.__usuarios = [
            Usuario(1, "admin", "admin123", "administracion", "Marcela Ibarra Soto"),
            
            Usuario(2, "recepcion", "usuario123", "recepcion", "Laura Quintero Pérez"),
            
            Usuario(3, "avilla", "usuario123", "profesional", "Andrés Villa Ruiz"),
            Usuario(4, "sbarraza", "usuario123", "profesional", "Sofía Barraza"),
            Usuario(5, "dcuevas", "usuario123", "profesional", "Diego Cuevas Lara"),
            Usuario(6, "pherrera", "usuario123", "profesional", "Patricia Herrera Mora"),
        ]

    def buscar_por_nombre_usuario(self, nombre_usuario):
        for usuario in self.__usuarios:
            if usuario.nombre_usuario.lower() == nombre_usuario.lower():
                return usuario
        return None