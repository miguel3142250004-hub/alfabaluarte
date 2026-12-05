"""
es lo misma razon de los otros
reutilizaremos este boton para no estarlo creando siempre
es como cuando el profe dago hacia su archivo de funciones
donee guardaba todas las de presine tecla y eso el señor profesor
"""

import tkinter as tk
from src.views.theme import COLORES, FUENTES


class Boton(tk.Button):


    def __init__(self, padre, texto, comando, tipo ="primario"):

        if tipo == "primario":
            fondo = COLORES["turquesa"]
            color_texto = "white"
            fondo_activo = COLORES["turquesa_oscuro"]
        else:
            fondo = COLORES["blanco"]
            color_texto = COLORES["texto"]
            fondo_activo = "#EAF0F6"


        super().__init__(
            padre,
            text=texto,
            command=comando,
            bg=fondo,
            fg=color_texto,
            activebackground=fondo_activo,
            activeforeground=color_texto,
            font=FUENTES["boton"],
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=10,
            highlightthickness=0,
        )


def configurar_boton_secundario(boton, color, color_hover):
    boton._color_secundario = color
    boton._color_hover_secundario = color_hover
    boton.configure(
        bg=COLORES["blanco"],
        fg=color,
        activebackground=color_hover,
        activeforeground=color,
        disabledforeground=COLORES["texto_secundario"],
        highlightbackground=color,
        highlightcolor=color,
        highlightthickness=1,
        bd=0,
        relief="flat",
        cursor="hand2",
        font=FUENTES["boton"],
        padx=12,
        pady=6,
    )
    boton.bind("<Enter>", _entrar_boton_secundario)
    boton.bind("<Leave>", _salir_boton_secundario)
    return boton


def habilitar_boton_secundario(boton, habilitado):
    if isinstance(boton, BotonContorno):
        boton.habilitar(habilitado)
        return
    if habilitado:
        color = getattr(boton, "_color_secundario", COLORES["texto"])
        boton.configure(
            state="normal",
            bg=COLORES["blanco"],
            fg=color,
            highlightbackground=color,
            highlightcolor=color,
            cursor="hand2",
        )
    else:
        boton.configure(
            state="disabled",
            bg=COLORES["blanco"],
            fg=COLORES["texto_secundario"],
            highlightbackground=COLORES["borde"],
            highlightcolor=COLORES["borde"],
            cursor="arrow",
        )


def _entrar_boton_secundario(evento):
    boton = evento.widget
    if str(boton.cget("state")) == "disabled":
        return
    boton.configure(
        bg=getattr(boton, "_color_hover_secundario", COLORES["blanco"])
    )


def _salir_boton_secundario(evento):
    boton = evento.widget
    if str(boton.cget("state")) == "disabled":
        return
    boton.configure(bg=COLORES["blanco"])

class BotonContorno(tk.Frame):
    """Botón blanco con contorno de color (Calendario, Dar de baja, Cerrar
    sesión, etc.).

    En Windows, tk.Button no dibuja el contorno de "highlightbackground"
    (solo en Linux/Mac), por eso el botón se veía como texto suelto.
    Aquí el contorno es un Frame del color del botón con 1 px de margen,
    así se ve igual en cualquier sistema operativo.
    """

    def __init__(self, padre, texto, comando, color, color_hover, **opciones):
        super().__init__(padre, bg=color)
        self.color = color
        self.boton = tk.Button(self, text=texto, command=comando, **opciones)
        configurar_boton_secundario(self.boton, color, color_hover)
        self.boton.configure(highlightthickness=0)
        self.boton.pack(fill="both", expand=True, padx=1, pady=1)

    def habilitar(self, habilitado):
        habilitar_boton_secundario(self.boton, habilitado)
        self.boton.configure(highlightthickness=0)
        self.configure(bg=self.color if habilitado else COLORES["borde_campo"])

    def cambiar_texto(self, texto):
        self.boton.configure(text=texto)
