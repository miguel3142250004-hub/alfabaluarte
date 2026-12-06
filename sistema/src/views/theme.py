"""
Tema visual del sistema: colores, fuentes y estilos de ttk.

Todas las vistas toman sus colores de COLORES y FUENTES para que la
interfaz sea consistente y se pueda cambiar desde un solo lugar.
"""

import tkinter as tk
from tkinter import ttk

COLORES = {
     "fondo": "#F4F7FB",             # gris muy claro: fondo de toda la app
    "blanco": "#FFFFFF",            # tarjetas y cabecera
    "navy": "#14233B",              # azul marino: menú lateral
    "navy_hover": "#243D5D",        # azul marino más claro: botón activo del menú
    "turquesa": "#0F766E",          # color principal de la clínica
    "turquesa_oscuro": "#0D6468",   # al presionar un botón
    "turquesa_claro": "#E2F6F2",    # turquesa suave: etiquetas
    "seleccion_fila": "#DCEEEF",    # fila seleccionada de las tablas
    "acento_menu": "#14B8A6",       # barra de la opción activa del menú
    "texto": "#172B4D",             # texto principal (casi negro)
    "texto_secundario": "#748198",  # texto gris para descripciones
    "borde": "#E3EAF2",             # líneas finas alrededor de tarjetas
    "campo": "#FFFFFF",             # fondo de campos de texto (blanco para que resalte)
    "borde_campo": "#A7B4C4",       # contorno de campos y tablas: más marcado que "borde"
    "fila_par": "#F5F8FB",          # fondo de las filas pares de las tablas (rayado)
    "encabezado_tabla": "#E4EAF1",  # fondo de los encabezados de las tablas
    "azul": "#377DCC",              # acento azul
    "amarillo": "#A86D00",          # acento amarillo (pendiente)
    "verde": "#16794B",             # acento verde (confirmada)
    "rojo": "#B83B3B",              # acento rojo (errores)
    "azul_claro": "#EAF2FB",
    "verde_claro": "#E8F5EF",
    "amarillo_claro": "#FFF6E5",
    "rojo_claro": "#FBEDED",
    "gris_claro": "#F1F5F9",
}

FUENTES = {
    "titulo": ("Arial", 22, "bold"),
    "subtitulo": ("Arial", 10),
    "tarjeta_titulo": ("Arial", 12, "bold"),
    "etiqueta": ("Arial", 9, "bold"),
    "texto": ("Arial", 10),
    "numero": ("Arial", 26, "bold"),
    "boton": ("Arial", 10, "bold"),
    "menu": ("Arial", 11),
    "menu_activo": ("Arial", 11, "bold"),
}

def configurar_estilos(ventana):

    """Configura los estilos de ttk (tablas, listas desplegables y
    barras de desplazamiento) con los colores de la clínica."""

    estilo = ttk.Style(ventana)

    try:
        estilo.theme_use("clam")  # "clam" permite cambiar colores de ttk en Windows y Linux
    except tk.TclError:
        pass

#Ahora se configuran los estilos dentro de los parameteos de una tabla

#FILAs:
    estilo.configure(
        "Treeview",
        background = COLORES["blanco"],
        foreground = COLORES["texto"],
        fieldbackground = COLORES["blanco"],
        rowheight = 34,
        borderwidth = 1,
        bordercolor = COLORES["borde_campo"],
        lightcolor = COLORES["borde_campo"],
        darkcolor = COLORES["borde_campo"],
        font = ("Arial", 10),
    )

#ENCABEZADOS:
    estilo.configure(
        "Treeview.Heading",
        background=COLORES["encabezado_tabla"],
        foreground=COLORES["texto"],
        font=("Arial", 9, "bold"),
        relief="flat",
        bordercolor=COLORES["borde_campo"],
        lightcolor=COLORES["encabezado_tabla"],
        darkcolor=COLORES["borde_campo"],
        padding=(10, 10),
    )

    estilo.map(
        "Treeview",
        background = [("selected", COLORES["seleccion_fila"])],
        foreground = [("selected", COLORES["texto"])],
    )
    estilo.map("Treeview.Heading", background = [("active", "#D8E1EB")])

#LISTAS DESPLEGABLES (Combobox): blancas y con contorno visible,
#turquesa cuando tienen el foco, igual que los campos de texto
    estilo.configure(
        "TCombobox",
        fieldbackground=COLORES["campo"],
        background=COLORES["blanco"],
        foreground=COLORES["texto"],
        bordercolor=COLORES["borde_campo"],
        lightcolor=COLORES["campo"],
        darkcolor=COLORES["campo"],
        arrowcolor=COLORES["texto"],
        arrowsize=18,
        padding=(6, 5),
    )
    estilo.map(
        "TCombobox",
        fieldbackground=[("readonly", COLORES["campo"]),
                         ("disabled", COLORES["gris_claro"])],
        bordercolor=[("focus", COLORES["turquesa"])],
        background=[("active", COLORES["gris_claro"])],
        selectbackground=[("readonly", COLORES["campo"])],
        selectforeground=[("readonly", COLORES["texto"])],
    )
    ventana.option_add("*TCombobox*Listbox.font", ("Arial", 10))
    ventana.option_add("*TCombobox*Listbox.selectBackground", COLORES["turquesa_claro"])
    ventana.option_add("*TCombobox*Listbox.selectForeground", COLORES["texto"])

    estilo.configure("Vertical.TScrollbar", background=COLORES["gris_claro"],
                     troughcolor=COLORES["blanco"], bordercolor=COLORES["borde"],
                     arrowcolor=COLORES["texto_secundario"])


def rayar_filas(tabla):
    """Pone un fondo alterno a las filas de una tabla (Treeview) para que
    se lean mejor. Respeta las etiquetas (tags) que la fila ya tenía."""
    tabla.tag_configure("fila_par", background=COLORES["fila_par"])
    for indice, fila in enumerate(tabla.get_children()):
        etiquetas = [t for t in tabla.item(fila, "tags") if t != "fila_par"]
        if indice % 2 == 1:
            etiquetas.append("fila_par")
        tabla.item(fila, tags=etiquetas)


def marcar_estado(tabla, fila, activo):
    """Muestra en gris las filas de registros dados de baja."""
    tabla.tag_configure("baja", foreground=COLORES["texto_secundario"])
    if not activo:
        etiquetas = list(tabla.item(fila, "tags")) + ["baja"]
        tabla.item(fila, tags=etiquetas)
