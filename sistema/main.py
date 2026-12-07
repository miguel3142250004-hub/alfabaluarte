"""Punto de entrada del sistema Alfa Baluarte."""

import tkinter as tk
from tkinter import messagebox

from src.config.base_datos import (
    ErrorConexionBaseDatos,
    ErrorConfiguracionBaseDatos,
    FabricaConexiones,
)
from src.config.repositorios import crear_repositorios
from src.controllers.controlador_acceso import ControladorAcceso
from src.views.main_window import VentanaPrincipal
from src.views.pagina_login import VentanaLogin


def _mostrar_error_inicio(mensaje):
    raiz = tk.Tk()
    raiz.withdraw()
    messagebox.showerror(
        "No se pudo iniciar Alfa Baluarte", mensaje, parent=raiz)
    raiz.destroy()


def _configurar_pantalla_completa(ventana):
    ventana.attributes("-fullscreen", True)
    ventana.bind(
        "<F11>",
        lambda e: ventana.attributes(
            "-fullscreen", not ventana.attributes("-fullscreen")
        ),
    )
    ventana.bind("<Escape>", lambda e: ventana.attributes("-fullscreen", False))


def main():
    try:
        fabrica_conexiones = FabricaConexiones()
        fabrica_conexiones.verificar_esquema()
        repositorios = crear_repositorios(fabrica_conexiones)
    except (ErrorConfiguracionBaseDatos, ErrorConexionBaseDatos) as error:
        _mostrar_error_inicio(str(error))
        return

    controlador = ControladorAcceso(repositorios.usuarios)
    while True:
        ventana_login = VentanaLogin(controlador)
        ventana_login.mainloop()

        usuario = ventana_login.usuario_autenticado
        if usuario is None:
            break

        ventana = VentanaPrincipal(usuario, repositorios)
        _configurar_pantalla_completa(ventana)
        ventana.mainloop()

        if not ventana.cerro_sesion:
            break


if __name__ == "__main__":
    main()