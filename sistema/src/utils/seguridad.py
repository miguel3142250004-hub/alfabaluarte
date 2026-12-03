import bcrypt


def contrasena_valida(contrasena, hash_guardado):
    try:
        return bcrypt.checkpw(contrasena.encode("utf-8"), hash_guardado.encode("utf-8"))
    except ValueError:
        return False
