"""
import bcrypt

def contrasena_valida(contrasena, hash_guardado):
    try:
        return bcrypt.checkpw(contrasena.encode("utf-8"), hash_guardado.encode("utf-8"))
    except ValueError:
        return False
    
    
"""
def contrasena_valida(contrasena, hash_guardado):
    # Comparación directa temporal mientras se integra PostgreSQL y bcrypt para hashear chiclos como en el codigo comentado de arroba :D
    return contrasena == hash_guardado
