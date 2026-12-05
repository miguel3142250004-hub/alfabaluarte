"""
Vista de Historial de movimientos.

Muestra quién dio de alta, editó, dio de baja o reactivó a un empleado o
paciente, cuándo y por qué. Recomendación del profesor: que las bajas no
"desaparezcan" sin dejar rastro.

Mismo patrón visual que las demás pantallas: filtros arriba, tabla en
medio, detalle y acciones abajo. Solo disponible para Administración.
La vista no decide nada: todo pasa por ControladorMovimientos.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES, rayar_filas
from src.views.components.encabezado_pagina import EncabezadoPagina
from src.views.components.boton import (
    BotonContorno,
    habilitar_boton_secundario,
)
from src.controllers.controlador_movimientos import ControladorMovimientos, TODOS
from src.exceptions.errores import CampoVacio, DatoInvalido


# HERENCIA: PaginaMovimientos es hija de PaginaBase (ver pagina_base.py).
class PaginaMovimientos(PaginaBase):

    # POLIMORFISMO: sobrescribe el método abstracto PaginaBase.construir().
    def construir(self):
        self.controlador = ControladorMovimientos(self.app.repositorios)
        self.id_seleccionado = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        EncabezadoPagina(
            self,
            "Historial de movimientos",
            "Altas, cambios, bajas y reactivaciones de personal y pacientes.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 18))

        contenedor = tk.Frame(self, bg=COLORES["blanco"],
                              highlightbackground=COLORES["borde"],
                              highlightthickness=1)
        contenedor.grid(row=1, column=0, sticky="nsew")
        contenedor.grid_rowconfigure(1, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)

        self._construir_filtros(contenedor)
        self._construir_tabla(contenedor)
        self._construir_detalle(contenedor)
        self._cargar_tabla()

    # ---------------- filtros ----------------

    def _construir_filtros(self, padre):
        barra = tk.Frame(padre, bg=COLORES["blanco"])
        barra.grid(row=0, column=0, sticky="ew", padx=16, pady=14)
        barra.grid_columnconfigure(0, weight=1)

        self.entrada_busqueda = tk.Entry(
            barra, font=FUENTES["texto"], bg=COLORES["campo"], relief="flat",
            highlightbackground=COLORES["borde_campo"],
            highlightcolor=COLORES["turquesa"], highlightthickness=1,
        )
        self.entrada_busqueda.grid(row=0, column=0, sticky="ew", ipady=5, padx=(0, 10))
        self.entrada_busqueda.bind("<KeyRelease>", lambda _e: self._cargar_tabla())

        tk.Label(
            barra, text="⌕  Buscar por expediente, nombre, motivo o usuario",
            bg=COLORES["blanco"], fg=COLORES["texto_secundario"],
            font=FUENTES["subtitulo"],
        ).grid(row=0, column=1, sticky="e", padx=(0, 16))

        self.variable_modulo = tk.StringVar(value=TODOS)
        self.variable_accion = tk.StringVar(value=TODOS)
        for columna, (etiqueta, variable, valores) in enumerate((
            ("Módulo", self.variable_modulo, self.controlador.opciones_modulo()),
            ("Acción", self.variable_accion, self.controlador.opciones_accion()),
        )):
            tk.Label(
                barra, text=etiqueta, bg=COLORES["blanco"], fg=COLORES["texto"],
                font=FUENTES["etiqueta"],
            ).grid(row=0, column=2 + columna * 2, sticky="e", padx=(0, 6))
            combo = ttk.Combobox(barra, textvariable=variable, values=valores,
                                 state="readonly", width=14)
            combo.grid(row=0, column=3 + columna * 2, sticky="w", padx=(0, 12))
            combo.bind("<<ComboboxSelected>>", lambda _e: self._cargar_tabla())

    # ---------------- tabla ----------------

    def _construir_tabla(self, padre):
        columnas = ("fecha", "modulo", "accion", "referencia", "nombre",
                    "detalle", "usuario")
        self.tabla = ttk.Treeview(padre, columns=columnas, show="headings",
                                  selectmode="browse")
        encabezados = {
            "fecha": "Fecha y hora", "modulo": "Módulo", "accion": "Acción",
            "referencia": "Expediente / No.", "nombre": "Nombre",
            "detalle": "Motivo / detalle", "usuario": "Realizado por",
        }
        anchos = {"fecha": 120, "modulo": 85, "accion": 105, "referencia": 90,
                  "nombre": 170, "detalle": 260, "usuario": 140}
        for clave in columnas:
            self.tabla.heading(clave, text=encabezados[clave], anchor="w")
            self.tabla.column(clave, width=anchos[clave], anchor="w",
                              stretch=(clave == "detalle"))

        self.tabla.tag_configure("BAJA", foreground=COLORES["rojo"])
        self.tabla.tag_configure("REACTIVACIÓN", foreground=COLORES["verde"])

        self.tabla.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 10))
        self.tabla.bind("<<TreeviewSelect>>", self._seleccionar_fila)

    def _cargar_tabla(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        movimientos = self.controlador.listar(
            self.variable_modulo.get(), self.variable_accion.get(),
            self.entrada_busqueda.get(),
        )
        for m in movimientos:
            self.tabla.insert(
                "", "end", iid=str(m.id_movimiento), tags=(m.accion,),
                values=(m.fecha_hora_texto, m.modulo, m.accion, m.referencia,
                        m.nombre_registro, m.descripcion or "—", m.nombre_usuario),
            )
        rayar_filas(self.tabla)
        if movimientos:
            self.etiqueta_total.configure(
                text=f"{len(movimientos)} movimiento(s)",
                fg=COLORES["texto_secundario"])
        else:
            self.etiqueta_total.configure(
                text="Todavía no hay movimientos con estos filtros. Aparecerán aquí "
                     "cuando se dé de alta, se edite o se dé de baja a alguien.",
                fg=COLORES["texto_secundario"])
        self.id_seleccionado = None
        self.etiqueta_detalle.configure(text="")
        habilitar_boton_secundario(self.boton_reactivar, False)

    # ---------------- detalle y acciones ----------------

    def _construir_detalle(self, padre):
        abajo = tk.Frame(padre, bg=COLORES["blanco"])
        abajo.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 16))
        abajo.grid_columnconfigure(0, weight=1)

        self.etiqueta_total = tk.Label(
            abajo, text="", bg=COLORES["blanco"], font=("Arial", 9),
            anchor="w", justify="left",
        )
        self.etiqueta_total.grid(row=0, column=0, sticky="w")

        self.etiqueta_detalle = tk.Label(
            abajo, text="", bg=COLORES["blanco"], fg=COLORES["texto"],
            font=("Arial", 9), anchor="w", justify="left", wraplength=780,
        )
        self.etiqueta_detalle.grid(row=1, column=0, sticky="w", pady=(6, 0))

        self.boton_reactivar = BotonContorno(
            abajo, "Reactivar registro", self._reactivar,
            COLORES["verde"], COLORES["verde_claro"],
        )
        habilitar_boton_secundario(self.boton_reactivar, False)
        self.boton_reactivar.grid(row=0, column=1, rowspan=2, sticky="e")

    def _seleccionar_fila(self, _evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        movimiento = self.controlador.obtener(int(seleccion[0]))
        if movimiento is None:
            return
        self.id_seleccionado = movimiento.id_movimiento
        self.etiqueta_detalle.configure(
            text=f"{movimiento.accion} · {movimiento.referencia} "
                 f"{movimiento.nombre_registro} · {movimiento.fecha_hora_texto} · "
                 f"por {movimiento.nombre_usuario}\n{movimiento.descripcion or '—'}",
            fg=COLORES["texto"],
        )
        puede = movimiento.es_baja and self.controlador.esta_dado_de_baja(movimiento)
        habilitar_boton_secundario(self.boton_reactivar, puede)

    def _reactivar(self):
        movimiento = self.controlador.obtener(self.id_seleccionado) \
            if self.id_seleccionado is not None else None
        if movimiento is None:
            return
        if not messagebox.askyesno(
            "Reactivar registro",
            f"¿Reactivar a {movimiento.nombre_registro} ({movimiento.referencia})?\n"
            "Volverá a aparecer en la lista de "
            f"{movimiento.modulo.lower()} como activo.",
            parent=self,
        ):
            return
        motivo = simpledialog.askstring(
            "Reactivar registro", "Motivo de la reactivación (opcional):", parent=self,
        )
        if motivo is None:
            return
        try:
            self.controlador.reactivar(
                movimiento.id_movimiento, motivo, getattr(self.app, "usuario", None))
            self._cargar_tabla()
            self.etiqueta_total.configure(
                text=f"{movimiento.nombre_registro} se reactivó correctamente.",
                fg=COLORES["verde"])
        except (CampoVacio, DatoInvalido) as error:
            messagebox.showerror("No se pudo reactivar", str(error), parent=self)
