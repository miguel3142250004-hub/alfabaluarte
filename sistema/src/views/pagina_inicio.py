"""
es como la pagina especifica en la que estamos,
pagina_base es como el molde, de todas las paginas,
pero esta es la pagina de inicio en la que vamos a estar primero
"""



import tkinter as tk

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES
from src.views.components.encabezado_pagina import EncabezadoPagina
from src.views.components.boton import Boton
from src.controllers.controlador_inicio import ControladorInicio

ICONOS_TARJETAS = {
    "Citas de hoy": ("▦", "azul", "#E4EEFA"),
    "Mis citas de hoy": ("▦", "azul", "#E4EEFA"),
    "Pacientes activos": ("◉", "turquesa", "turquesa_claro"),
    "Pendientes de confirmar": ("◉", "amarillo", "#FBF0D9"),
    "Personal activo": ("☰", "verde", "#E1F3EA"),
    "Horarios libres hoy": ("◷", "amarillo", "#FBF0D9"),
    "Siguiente cita": ("◷", "amarillo", "#FBF0D9"),
}

ICONOS_ACCESOS = {"pacientes": "◉", "citas": "▦", "personal": "☰"}

ESTILO_ESTADO = {
    "Confirmada": ("#115F3A", "#DCF3E6"),
    "Pendiente": ("#7A4F08", "#FDF0D0"),
    "Completada": ("#1F4E79", "#DCE9F7"),
    "Reprogramada": ("#5B6B82", "#E4E7EB"),
}


# HERENCIA: PaginaInicio es hija de PaginaBase (ver pagina_base.py).
class PaginaInicio(PaginaBase):

    # POLIMORFISMO: sobrescribe el método abstracto PaginaBase.construir().
    def construir(self):
        self.controlador = ControladorInicio(
            self.app.repositorios.citas,
            self.app.repositorios.pacientes,
            self.app.repositorios.personal,
        )
        resumen = self.controlador.resumen(self.app.usuario)

        self.grid_rowconfigure(2, weight=1)

        if resumen.puede_crear_cita:
            encabezado = EncabezadoPagina(
                self, "Inicio", resumen.descripcion, "+ Nueva cita",
                lambda: self.app.mostrar_pagina("citas"),
            )
        else:
            encabezado = EncabezadoPagina(self, "Inicio", resumen.descripcion)
        encabezado.grid(row=0, column=0, sticky="ew", pady=(0, 18))

        self._construir_tarjetas(resumen.tarjetas)

        zona = tk.Frame(self, bg=COLORES["fondo"])
        zona.grid(row=2, column=0, sticky="nsew")
        zona.grid_columnconfigure(0, weight=3)      
        zona.grid_columnconfigure(1, weight=1)      
        zona.grid_rowconfigure(0, weight=1)

        self._construir_tabla(zona, resumen)
        self._construir_accesos(zona, resumen.accesos)

    def _crear_tarjeta(self, padre):
        return tk.Frame(padre, bg=COLORES["blanco"],
                        highlightbackground=COLORES["borde"], highlightthickness=1)

    def _construir_tarjetas(self, tarjetas):
        fila = tk.Frame(self, bg=COLORES["fondo"])
        fila.grid(row=1, column=0, sticky="ew", pady=(0, 18))

        for i, dato in enumerate(tarjetas):
            fila.grid_columnconfigure(i, weight=1, uniform="tarjetas")
            caja = self._crear_tarjeta(fila)
            caja.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 16, 0))
            caja.grid_columnconfigure(0, weight=1)

            tk.Label(caja, text=dato.titulo, bg=COLORES["blanco"],
                     fg=COLORES["texto_secundario"], font=FUENTES["texto"],
                     anchor="w").grid(row=0, column=0, sticky="w", padx=18, pady=(16, 0))
            tk.Label(caja, text=dato.valor, bg=COLORES["blanco"],
                     fg=COLORES["texto"], font=FUENTES["numero"],
                     anchor="w").grid(row=1, column=0, sticky="w", padx=18, pady=(0, 16))

            simbolo, color, fondo = ICONOS_TARJETAS.get(
                dato.titulo, ("▦", "turquesa", "turquesa_claro"))
            tk.Label(caja, text=simbolo, bg=COLORES.get(fondo, fondo),
                     fg=COLORES[color], font=("Arial", 16), width=3, height=1
                     ).grid(row=0, column=1, rowspan=2, padx=18)

    def _construir_tabla(self, padre, resumen):
        caja = self._crear_tarjeta(padre)
        caja.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        caja.grid_columnconfigure(0, weight=1)

        tk.Label(caja, text=resumen.titulo_tabla, bg=COLORES["blanco"],
                 fg=COLORES["texto"], font=FUENTES["tarjeta_titulo"],
                 anchor="w").grid(row=0, column=0, sticky="w", padx=18, pady=(16, 10))

        tabla = tk.Frame(caja, bg=COLORES["blanco"])
        tabla.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 16))
        for columna, peso in enumerate((1, 4, 4, 2)):
            tabla.grid_columnconfigure(columna, weight=peso)

        for columna, titulo in enumerate(("HORA", "PACIENTE", "ESPECIALISTA", "ESTADO")):
            tk.Label(tabla, text=titulo, bg="#EDF2F7", fg="#43536B",
                     font=FUENTES["etiqueta"], anchor="w", padx=10, pady=8
                     ).grid(row=0, column=columna, sticky="ew")

        for numero, fila in enumerate(resumen.citas, start=1):
            tk.Frame(tabla, bg=COLORES["borde"], height=1).grid(
                row=2 * numero - 1, column=0, columnspan=4, sticky="ew")
            valores = (fila.hora, fila.paciente, fila.especialista)
            for columna, valor in enumerate(valores):
                fuente = FUENTES["boton"] if columna == 0 else FUENTES["texto"]
                tk.Label(tabla, text=valor, bg=COLORES["blanco"], fg=COLORES["texto"],
                         font=fuente, anchor="w", padx=10, pady=10
                         ).grid(row=2 * numero, column=columna, sticky="ew")

            texto, fondo = ESTILO_ESTADO.get(fila.estado, ("#5B6B82", "#E4E7EB"))
            tk.Label(tabla, text=fila.estado, bg=fondo, fg=texto,
                     font=FUENTES["etiqueta"], padx=10, pady=2
                     ).grid(row=2 * numero, column=3, sticky="w", padx=10)

        if not resumen.citas:
            tk.Label(caja, text="No hay citas registradas para hoy.",
                     bg=COLORES["blanco"], fg=COLORES["texto_secundario"],
                     font=FUENTES["texto"]).grid(row=2, column=0, pady=(0, 16))

    def _construir_accesos(self, padre, accesos):
        caja = self._crear_tarjeta(padre)
        caja.grid(row=0, column=1, sticky="nsew")

        tk.Label(caja, text="Accesos rápidos", bg=COLORES["blanco"],
                 fg=COLORES["texto"], font=FUENTES["tarjeta_titulo"],
                 anchor="w").pack(fill="x", padx=18, pady=(16, 10))

        for acceso in accesos:
            icono = ICONOS_ACCESOS.get(acceso.clave, "▦")
            boton = Boton(caja, f"{icono}   {acceso.texto}",
                          lambda c=acceso.clave: self.app.mostrar_pagina(c),
                          tipo="secundario")
            boton.configure(highlightbackground=COLORES["borde"], highlightthickness=1,
                            anchor="w")
            boton.pack(fill="x", padx=18, pady=(0, 8))