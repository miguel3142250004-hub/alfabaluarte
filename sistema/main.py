"""
AQUI SE VA EJECUtar todo del sistema shat,
siempre se ejecuta desde aqui para entrar al system 
"""

from src.views.main_window import VentanaPrincipal
from src.controllers.controlador_acceso import ControladorAcceso
from src.repositories.repositorio_usuarios import RepositorioUsuarios
from src.views.pagina_login import VentanaLogin

def main():

    controlador = ControladorAcceso(RepositorioUsuarios())

    while True:
        ventana_login = VentanaLogin(controlador)
        ventana_login.mainloop()

        usuario = ventana_login.usuario_autenticado
        if usuario is None:
            break

        ventana = VentanaPrincipal(usuario)
        ventana.mainloop()

        if not ventana.cerro_sesion:
            break
    #app = VentanaPrincipal()
    #app.mainloop()


if __name__ == "__main__":
    main()


    #TAREA LAB 7 analizar los errores y ejecutar el archivo main hasta que fonceone :D
    