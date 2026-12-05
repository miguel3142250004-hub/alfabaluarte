"""
este va ser como el header de todo el proyecto es un"
"componente por lo mismo del  de barra lateral chicles uwu

"""

import tkinter as tk
from pathlib import Path

from src.views.theme import COLORES
from src.views.components.boton import BotonContorno


def iniciales(nombre_completo):
    """'Marcela Ibarra Soto' -> 'MI' (primeras letras de las dos primeras palabras)."""
    partes = [p for p in nombre_completo.split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


class Cabecera(tk.Frame):

#Siempre qeu pongamos padre en un parametro, se refiere a que 
#va ser como ese contenedor principal, de la ventana donde va salir esto
#tipo es la caja principal de la cabecera y en la barra lateral
#era la caja principal donde se guarda todo lo de la barra lateral
#esto para que ps chat, todo este guardado es como si fueran objetos justamebnte XDXDXdDxdX
    def __init__(self, padre, usuario, al_cerrar_sesion):
        super().__init__(
            padre, bg=COLORES["blanco"], height=76,
            highlightbackground=COLORES["borde"], highlightthickness=1,
        )

        self.grid_propagate(False) #Esto siempre es qeu no se encoja sin importat su cntenido dentro de la caja de "padre" padresintos
        
        self.grid_columnconfigure(0, weight=1) #Esto basicamente es para que en la izquieda se adapte el contenido a la caja y n oal reves OnO


        #vamos a agrupar los testos aki
        izquierda = tk.Frame(self, bg=COLORES["blanco"])
        izquierda.grid(row = 0, column = 0, sticky="w", padx=30, pady=14)
        #la "w" siempre va significar que se aline a la izquierda por que significa ueste owo

        tk.Label(
            izquierda, text = "Sistema de gestión clínica",
            bg = COLORES["blanco"], fg=COLORES["texto"],
            font=("Arial", 14, "bold"),
        ).pack(anchor="w")


        tk.Label(
            izquierda, text = "Organización de pacientes, especialistas y citas",
            bg = COLORES["blanco"], fg = COLORES["texto_secundario"],
            font = ("Arial", 9)

        ).pack(anchor="w", pady=(3, 0))

        #ahora haremos lo mismo pero en la parte de los bloques derechos chicos

        derecha = tk.Frame(self, bg=COLORES["blanco"])
        derecha.grid(row=0, column=1, sticky="e", padx=28) #"e" es de este agora osea deresha

        tk.Label(
            derecha, text=usuario.etiqueta_rol,
            bg=COLORES["turquesa_claro"], fg="#137D72",
            font=("Arial", 8, "bold"), padx=12, pady=7,
        ).pack(side="left", padx=(0, 12))
        
        # circulito con las iniciales del usuario
        avatar = tk.Canvas(derecha, width=34, height=34, bg=COLORES["blanco"],
                           highlightthickness=0)
        avatar.create_oval(1, 1, 33, 33, fill=COLORES["turquesa_claro"],
                           outline=COLORES["turquesa_claro"])
        avatar.create_text(17, 17, text=iniciales(usuario.nombre_completo),
                           fill="#137D72", font=("Arial", 9, "bold"))
        avatar.pack(side="left", padx=(0, 8))

        tk.Label(
            derecha, text=usuario.nombre_completo,
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=("Arial", 9, "bold"),
        ).pack(side="left")

        boton_salir = BotonContorno(derecha, "Cerrar sesión  ", al_cerrar_sesion,
                                    COLORES["rojo"], COLORES["rojo_claro"],
                                    compound="right")
        ruta_icono = Path(__file__).resolve().parents[2] / "assets" / "iconos" / "salir.png"
        try:
            self.icono_salir = tk.PhotoImage(file=str(ruta_icono))
            boton_salir.boton.configure(image=self.icono_salir)
        except tk.TclError:
            pass
        boton_salir.pack(side="left", padx=(18, 0))