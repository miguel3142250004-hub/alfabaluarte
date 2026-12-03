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