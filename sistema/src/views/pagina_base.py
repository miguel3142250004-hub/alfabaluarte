"""
Clase base (molde) de todas las pantallas del sistema.

HERENCIA Y POLIMORFISMO
-----------------------
PaginaBase es una clase abstracta (ABC). De ella heredan:

    PaginaBase
    ├── PaginaInicio
    ├── PaginaPacientes
    ├── PaginaCitas
    ├── PaginaPersonal
    └── PaginaMovimientos  (Historial)

- Herencia: cada pantalla hereda el fondo, la referencia a la ventana
  principal (`app`) y el flujo de creación (__init__ llama a construir()).
- Polimorfismo: cada hija SOBRESCRIBE el método abstracto `construir()`
  con su propia interfaz. La ventana principal solo hace
  `ClasePagina(contenedor, app)` sin saber qué pantalla es, y cada una se
  dibuja a su manera.
"""

from abc import ABC, abstractmethod

import tkinter as tk
from src.views.theme import COLORES


class PaginaBase(tk.Frame, ABC):

    # `app` es la ventana principal: cualquier pantalla puede pedirle, por
    # ejemplo, cambiar de página o saber qué usuario inició sesión.

    def __init__(self, padre, app):
        super().__init__(padre, bg=COLORES["fondo"])

        self.app = app
        self.grid_columnconfigure(0, weight=1)

        self.construir()

    @abstractmethod
    def construir(self):
        """Método abstracto: cada pantalla hija lo SOBRESCRIBE para crear
        sus propios elementos (polimorfismo)."""
