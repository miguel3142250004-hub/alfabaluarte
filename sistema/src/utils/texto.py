"""Funciones de texto que usan varias capas (vistas y repositorios)."""

import unicodedata


def normalizar(texto):
    """'Jéssica  RAMÍREZ' -> 'jessica ramirez' (sin acentos, minúsculas).

    Sirve para buscar sin que importen mayúsculas, acentos o espacios de más.
    """
    texto = unicodedata.normalize("NFD", texto or "")
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(texto.lower().split())
