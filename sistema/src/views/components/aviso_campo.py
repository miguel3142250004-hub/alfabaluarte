import tkinter as tk

from src.views.theme import COLORES

DURACION_AVISO_MS = 2500


def crear_aviso(padre, wraplength=260, columnspan=1):
    etiqueta = tk.Label(
        padre,
        text="",
        bg=COLORES["blanco"],
        fg=COLORES["rojo"],
        font=("Arial", 8),
        anchor="w",
        justify="left",
        wraplength=wraplength,
    )
    etiqueta.grid(
        row=1, column=0, columnspan=columnspan, sticky="w", pady=(2, 0)
    )
    etiqueta.grid_remove()
    return etiqueta


def mostrar_aviso(etiqueta, mensaje, milisegundos=DURACION_AVISO_MS):
    if not mensaje:
        ocultar_aviso(etiqueta)
        return
    etiqueta.configure(text=mensaje)
    etiqueta.grid()

    tarea = getattr(etiqueta, "_tarea_aviso", None)
    if tarea is not None:
        try:
            etiqueta.after_cancel(tarea)
        except tk.TclError:
            pass
    etiqueta._tarea_aviso = etiqueta.after(
        milisegundos, lambda: ocultar_aviso(etiqueta)
    )


def ocultar_aviso(etiqueta):
    tarea = getattr(etiqueta, "_tarea_aviso", None)
    if tarea is not None:
        try:
            etiqueta.after_cancel(tarea)
        except tk.TclError:
            pass
        etiqueta._tarea_aviso = None
    etiqueta.configure(text="")
    etiqueta.grid_remove()


def ocultar_aviso_si_caracter_valido(evento, etiqueta, caracteres_validos):
    if evento.char and evento.char in caracteres_validos:
        ocultar_aviso(etiqueta)
