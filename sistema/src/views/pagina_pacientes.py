"""
Vista de Pacientes.

Tabla a la izquierda y formulario de alta/edición a la derecha (así se
eligió en A10: "se ve la lista y se edita sin cambiar de pantalla").

Esta vista NO valida nada por su cuenta: todo pasa por ControladorPacientes.
Solo dibuja y reacciona a lo que el controlador le devuelve o le avisa
mediante una excepción (CampoVacio / DatoInvalido).
"""

import tkinter as tk
from tkinter import ttk, messagebox

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES
from src.views.components.encabezado_pagina import EncabezadoPagina
from src.views.components.boton import Boton
from src.controllers.controlador_pacientes import ControladorPacientes
from src.exceptions.errores import CampoVacio, DatoInvalido


class PaginaPacientes(PaginaBase):

    def construir(self):
        self.controlador = ControladorPacientes()
        self.id_seleccionado = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)

        EncabezadoPagina(
            self,
            "Pacientes",
            "Consulta los registros existentes y agrega nuevos pacientes.",
            "+ Nuevo paciente",
            self._nuevo_paciente,
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 18))

        self._construir_tabla()
        self._construir_formulario()
        self._cargar_tabla()

    # ---------------- tabla (izquierda) ----------------

    def _construir_tabla(self):
        contenedor = tk.Frame(
            self,
            bg=COLORES["blanco"],
            highlightbackground=COLORES["borde"],
            highlightthickness=1,
        )
        contenedor.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        contenedor.grid_rowconfigure(1, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)

        barra_busqueda = tk.Frame(contenedor, bg=COLORES["blanco"])
        barra_busqueda.grid(row=0, column=0, sticky="ew", padx=16, pady=14)
        barra_busqueda.grid_columnconfigure(0, weight=1)

        self.entrada_busqueda = tk.Entry(
            barra_busqueda,
            font=FUENTES["texto"],
            bg=COLORES["campo"],
            relief="flat",
            highlightbackground=COLORES["borde"],
            highlightthickness=1,
        )
        self.entrada_busqueda.grid(row=0, column=0, sticky="ew", ipady=6, padx=(0, 10))
        self.entrada_busqueda.insert(0, "")
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self._cargar_tabla())

        tk.Label(
            barra_busqueda,
            text="⌕  Buscar por nombre o folio",
            bg=COLORES["blanco"],
            fg=COLORES["texto_secundario"],
            font=FUENTES["subtitulo"],
        ).grid(row=0, column=1, sticky="e")

        columnas = ("folio", "nombre", "nacimiento", "telefono", "estatus")
        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            selectmode="browse",
        )
        encabezados = {
            "folio": "Folio",
            "nombre": "Nombre completo",
            "nacimiento": "Nacimiento",
            "telefono": "Teléfono",
            "estatus": "Estado",
        }
        anchos = {
            "folio": 90,
            "nombre": 220,
            "nacimiento": 100,
            "telefono": 110,
            "estatus": 90,
        }
        for clave in columnas:
            self.tabla.heading(clave, text=encabezados[clave])
            self.tabla.column(clave, width=anchos[clave], anchor="w")

        self.tabla.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        self.tabla.bind("<<TreeviewSelect>>", self._seleccionar_fila)

    def _cargar_tabla(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        filtro = self.entrada_busqueda.get()
        for paciente in self.controlador.listar_pacientes(filtro):
            etiqueta_estado = "Activo" if paciente.esta_activo else "Baja"
            self.tabla.insert(
                "",
                "end",
                iid=str(paciente.id_paciente),
                values=(
                    paciente.folio,
                    paciente.nombre_completo,
                    paciente.fecha_nacimiento_texto,
                    paciente.telefono,
                    etiqueta_estado,
                ),
            )

    def _seleccionar_fila(self, _evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        id_paciente = int(seleccion[0])
        paciente = self.controlador.obtener_paciente(id_paciente)
        if paciente is None:
            return
        self.id_seleccionado = id_paciente
        self.campo_nombre.delete(0, tk.END)
        self.campo_nombre.insert(0, paciente.nombre)
        self.campo_apellidos.delete(0, tk.END)
        self.campo_apellidos.insert(0, paciente.apellidos)
        # En "readonly" un Entry ignora delete/insert, así que primero
        # se vuelve a "normal" para poder cambiar la fecha al pasar de
        # un paciente a otro.
        self.campo_fecha.configure(state="normal")
        self.campo_fecha.delete(0, tk.END)
        self.campo_fecha.insert(0, paciente.fecha_nacimiento_texto)
        self.campo_fecha.configure(
            state="readonly"
        )  # la fecha no se edita después de creado
        self.variable_sexo.set(paciente.sexo)
        self.campo_telefono.delete(0, tk.END)
        self.campo_telefono.insert(0, paciente.telefono)
        self.campo_correo.delete(0, tk.END)
        self.campo_correo.insert(0, paciente.correo)
        self.boton_guardar.configure(text="Guardar cambios")
        self._mostrar_mensaje("", "")

    # ---------------- formulario (derecha) ----------------

    def _construir_formulario(self):
        panel = tk.Frame(
            self,
            bg=COLORES["blanco"],
            highlightbackground=COLORES["borde"],
            highlightthickness=1,
        )
        panel.grid(row=1, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)

        interior = tk.Frame(panel, bg=COLORES["blanco"])
        interior.grid(row=0, column=0, sticky="new", padx=20, pady=20)
        interior.grid_columnconfigure(0, weight=1)

        tk.Label(
            interior,
            text="Datos del paciente",
            bg=COLORES["blanco"],
            fg=COLORES["texto"],
            font=FUENTES["tarjeta_titulo"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        tk.Label(
            interior,
            text="* Campo obligatorio",
            bg=COLORES["blanco"],
            fg=COLORES["rojo"],
            font=("Arial", 8),
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(0, 12))

        self.campo_nombre = self._fila_texto(interior, 2, "Nombre(s) *")
        self.campo_apellidos = self._fila_texto(interior, 4, "Apellidos *")
        self.campo_fecha = self._fila_texto(
            interior, 6, "Fecha de nacimiento * (dd/mm/aaaa)"
        )

        tk.Label(
            interior,
            text="Sexo *",
            bg=COLORES["blanco"],
            fg=COLORES["texto"],
            font=FUENTES["etiqueta"],
            anchor="w",
        ).grid(row=8, column=0, sticky="w", pady=(6, 4))
        self.variable_sexo = tk.StringVar(value="F")
        combo_sexo = ttk.Combobox(
            interior,
            textvariable=self.variable_sexo,
            values=["F", "M"],
            state="readonly",
        )
        combo_sexo.grid(row=9, column=0, sticky="ew", pady=(0, 6))

        self.campo_telefono = self._fila_texto(interior, 10, "Teléfono * (10 dígitos)")
        self.campo_correo = self._fila_texto(interior, 12, "Correo (opcional)")

        self.etiqueta_mensaje = tk.Label(
            interior,
            text="",
            bg=COLORES["blanco"],
            font=("Arial", 9, "bold"),
            anchor="w",
            justify="left",
            wraplength=280,
        )
        self.etiqueta_mensaje.grid(row=14, column=0, sticky="w", pady=(10, 10))

        botones = tk.Frame(interior, bg=COLORES["blanco"])
        botones.grid(row=15, column=0, sticky="ew")
        botones.grid_columnconfigure(0, weight=1)
        botones.grid_columnconfigure(1, weight=1)

        self.boton_guardar = Boton(botones, "Guardar paciente", self._guardar)
        self.boton_guardar.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        boton_eliminar = tk.Button(
            botones,
            text="Eliminar",
            command=self._confirmar_eliminar,
            bg=COLORES["blanco"],
            fg=COLORES["rojo"],
            activebackground="#FDF6F6",
            activeforeground=COLORES["rojo"],
            highlightbackground=COLORES["rojo"],
            highlightthickness=1,
            relief="flat",
            cursor="hand2",
            font=FUENTES["boton"],
            bd=0,
            padx=16,
            pady=10,
        )
        boton_eliminar.grid(row=0, column=1, sticky="ew")

    def _fila_texto(self, padre, fila, etiqueta):
        tk.Label(
            padre,
            text=etiqueta,
            bg=COLORES["blanco"],
            fg=COLORES["texto"],
            font=FUENTES["etiqueta"],
            anchor="w",
        ).grid(row=fila, column=0, sticky="w", pady=(6, 4))
        entrada = tk.Entry(
            padre,
            font=FUENTES["texto"],
            bg=COLORES["campo"],
            relief="flat",
            highlightbackground=COLORES["borde"],
            highlightthickness=1,
        )
        entrada.grid(row=fila + 1, column=0, sticky="ew", ipady=6)
        return entrada

    # ---------------- acciones ----------------

    def _nuevo_paciente(self):
        self.id_seleccionado = None
        for campo in (
            self.campo_nombre,
            self.campo_apellidos,
            self.campo_telefono,
            self.campo_correo,
        ):
            campo.delete(0, tk.END)
        self.campo_fecha.configure(state="normal")
        self.campo_fecha.delete(0, tk.END)
        self.variable_sexo.set("F")
        self.boton_guardar.configure(text="Guardar paciente")
        self.tabla.selection_remove(self.tabla.selection())
        self._mostrar_mensaje("", "")
        self.campo_nombre.focus_set()

    def _guardar(self):
        nombre = self.campo_nombre.get()
        apellidos = self.campo_apellidos.get()
        fecha_texto = self.campo_fecha.get()
        telefono = self.campo_telefono.get()
        correo = self.campo_correo.get()

        try:
            if self.id_seleccionado is None:
                self.controlador.registrar_paciente(
                    nombre,
                    apellidos,
                    fecha_texto,
                    self.variable_sexo.get(),
                    telefono,
                    correo,
                )
                # Primero se limpia el formulario y DESPUÉS se muestra el
                # mensaje; al revés, _nuevo_paciente() lo borraría.
                self._nuevo_paciente()
                self._mostrar_mensaje(
                    "Paciente registrado correctamente.", COLORES["verde"]
                )
            else:
                self.controlador.actualizar_paciente(
                    self.id_seleccionado,
                    nombre,
                    apellidos,
                    telefono,
                    correo,
                )
                self._mostrar_mensaje(
                    "Paciente actualizado. Los cambios se guardaron correctamente.",
                    COLORES["verde"],
                )
            self._cargar_tabla()
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _confirmar_eliminar(self):
        if self.id_seleccionado is None:
            self._mostrar_mensaje(
                "Selecciona un paciente de la tabla primero.", COLORES["rojo"]
            )
            return
        paciente = self.controlador.obtener_paciente(self.id_seleccionado)
        if paciente is None:
            return
        confirmar = messagebox.askyesno(
            "Confirmar baja",
            f"¿Seguro que deseas eliminar a {paciente.nombre_completo}?\n"
            "El registro no se borra, solo se marca como 'Baja'.",
        )
        if confirmar:
            self.controlador.dar_de_baja_paciente(self.id_seleccionado)
            self._cargar_tabla()
            self._nuevo_paciente()
            self._mostrar_mensaje("Paciente dado de baja.", COLORES["verde"])

    def _mostrar_mensaje(self, texto, color):
        self.etiqueta_mensaje.configure(text=texto, fg=color or COLORES["texto"])
