"""Ventana principal del sistema.

Arma la estructura fija (menú lateral, cabecera y pie) y decide qué
pantalla se muestra en el centro según la opción elegida y el rol del
usuario.
"""

import tkinter as tk

from src.views.theme import COLORES, configurar_estilos
from src.views.components.barra_lateral import BarraLateral
from src.views.components.cabecera import Cabecera
from src.views.dialogos import confirmar_accion

# Importamos las CLASES de cada pantalla (todavía no se crea ningún objeto).
from src.views.pagina_inicio import PaginaInicio
from src.views.pagina_pacientes import PaginaPacientes
from src.views.pagina_citas import PaginaCitas
from src.views.pagina_personal import PaginaPersonal
from src.views.pagina_movimientos import PaginaMovimientos

class VentanaPrincipal(tk.Tk):

   
    OPCIONES_MENU = [
        # el ícono de cada opción está en src/assets/iconos/<clave>.png
        ("inicio", "Inicio", False),
        ("pacientes", "Pacientes", False),
        ("citas", "Agenda de citas", False),
        ("personal", "Personal", True),
        ("historial", "Historial", True),   # solo Administración
    ]
   
    PAGINAS = {
        "inicio": PaginaInicio,
        "pacientes": PaginaPacientes,
        "citas": PaginaCitas,
        "personal": PaginaPersonal,
        "historial": PaginaMovimientos,
    }

    def __init__(self, usuario, repositorios):
        super().__init__()

        self.usuario = usuario
        self.repositorios = repositorios
        self.cerro_sesion = False
        self.opciones_permitidas = self._opciones_del_rol()



        self.title("Clínica Alfa Baluarte | Sistema de gestión")
        self.minsize(1100, 680)
        self._establecer_geometria_inicial()
        self.configure(bg=COLORES["fondo"])
        configurar_estilos(self)

      
        self.pagina_actual = None

        self._construir_estructura()
        self.mostrar_pagina("inicio")
        self.after(0, self._maximizar_ventana)


    def _establecer_geometria_inicial(self):
        ancho = min(1360, max(1100, self.winfo_screenwidth() - 40))
        alto = min(830, max(680, self.winfo_screenheight() - 80))
        self.geometry(f"{ancho}x{alto}")

    def _maximizar_ventana(self):
        try:
            if self.tk.call("tk", "windowingsystem") == "win32":
                self.state("zoomed")
            else:
                self.attributes("-zoomed", True)
        except tk.TclError:
            self._establecer_geometria_inicial()


    def _opciones_del_rol(self):

        return [
            (clave, texto)
            for clave, texto, solo_administrador in self.OPCIONES_MENU
            if self.usuario.es_administrador or not solo_administrador
        ]

    def _construir_estructura(self):
        """Arma las partes FIJAS de la ventana (las que no cambian al navegar)."""

        
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

       
        self.barra_lateral = BarraLateral(self, self.opciones_permitidas, self.mostrar_pagina)
        self.barra_lateral.grid(row=0, column=0, sticky="nsw")

       
        panel = tk.Frame(self, bg=COLORES["fondo"])
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)        
        panel.grid_columnconfigure(0, weight=1)


        Cabecera(panel, self.usuario, self.cerrar_sesion).grid(row=0, column=0, sticky="ew")

      
        self.contenedor = tk.Frame(panel, bg=COLORES["fondo"])
        self.contenedor.grid(row=1, column=0, sticky="nsew", padx=28, pady=(16, 10))
        self.contenedor.grid_columnconfigure(0, weight=1)
        self.contenedor.grid_rowconfigure(0, weight=1)

        
        tk.Label(
            panel,
            text="Clínica Alfa Baluarte  ·  Sistema conectado a PostgreSQL",
            bg=COLORES["fondo"], fg=COLORES["texto_secundario"],
            font=("Arial", 9), anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=30, pady=(0, 10))

    def mostrar_pagina(self, clave):

        claves_permitidas = [clave_menu for clave_menu, _ in self.opciones_permitidas]
        if clave not in claves_permitidas:
            return
     
        if self.pagina_actual is not None:
            self.pagina_actual.destroy()

  
        clase_pagina = self.PAGINAS[clave]
        self.pagina_actual = clase_pagina(self.contenedor, self)
        self.pagina_actual.grid(row=0, column=0, sticky="nsew")

       
        self.barra_lateral.marcar_activo(clave)


    def cerrar_sesion(self):
        confirmado = confirmar_accion(
            self,
            "Cerrar sesión",
            "¿Estás seguro de que deseas cerrar sesión?",
            texto_confirmar="Cerrar sesión",
            peligroso=False,
        )
        if not confirmado:
            return
        self.cerro_sesion = True
        self.destroy()
