"""
Vista de Personal.

Mismo patrón visual que Pacientes (A10): tabla a la izquierda, formulario
de alta/edición a la derecha. Esta vista NO valida nada por su cuenta:
todo pasa por ControladorPersonal. Solo dibuja y reacciona a lo que el
controlador le devuelve o le avisa mediante una excepción
(CampoVacio / DatoInvalido).

Este módulo solo debería estar disponible para el perfil Administración
(ver BarraLateral / OPCIONES_MENU en main_window.py).
"""

import tkinter as tk
from tkinter import ttk, simpledialog

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES, rayar_filas, marcar_estado
from src.views.dialogos import confirmar_accion
from src.views.components.encabezado_pagina import EncabezadoPagina
from src.views.components.boton import Boton, BotonContorno
from src.models.personal import PUESTOS, TIPOS_VINCULACION
from src.controllers.controlador_personal import (
    ControladorPersonal,
    CampoVacio,
    DatoInvalido,
)


# HERENCIA: PaginaPersonal es hija de PaginaBase (ver pagina_base.py).
class PaginaPersonal(PaginaBase):

    # POLIMORFISMO: sobrescribe el método abstracto PaginaBase.construir().
    def construir(self):
        self.controlador = ControladorPersonal(
            self.app.repositorios.personal,
            self.app.repositorios.movimientos,
        )
        self.id_seleccionado = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)

        EncabezadoPagina(
            self,
            "Personal",
            "Consulta al personal registrado y da de alta nuevos empleados.",
            "+ Nuevo empleado",
            self._nuevo_personal,
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        self._construir_tabla()
        self._construir_formulario()
        self._cargar_tabla()

    # ---------------- tabla (izquierda) ----------------

    def _construir_tabla(self):
        contenedor = tk.Frame(self, bg=COLORES["blanco"],
                               highlightbackground=COLORES["borde"],
                               highlightthickness=1)
        contenedor.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        contenedor.grid_rowconfigure(1, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)

        barra_busqueda = tk.Frame(contenedor, bg=COLORES["blanco"])
        barra_busqueda.grid(row=0, column=0, sticky="ew", padx=16, pady=12)
        barra_busqueda.grid_columnconfigure(0, weight=1)

        self.entrada_busqueda = tk.Entry(
            barra_busqueda, font=FUENTES["texto"],
            bg=COLORES["campo"], relief="flat",
            highlightbackground=COLORES["borde_campo"],
            highlightcolor=COLORES["turquesa"], highlightthickness=1,
        )
        self.entrada_busqueda.grid(row=0, column=0, sticky="ew", ipady=5, padx=(0, 10))
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self._cargar_tabla())

        tk.Label(
            barra_busqueda, text="⌕  Buscar por número, nombre o puesto",
            bg=COLORES["blanco"], fg=COLORES["texto_secundario"],
            font=FUENTES["subtitulo"],
        ).grid(row=0, column=1, sticky="e")

        columnas = ("num_empleado", "nombre", "puesto", "especialidad", "estatus")
        self.tabla = ttk.Treeview(
            contenedor, columns=columnas, show="headings", selectmode="browse",
        )
        encabezados = {
            "num_empleado": "No. empleado", "nombre": "Nombre completo",
            "puesto": "Puesto", "especialidad": "Especialidad", "estatus": "Estado",
        }
        anchos = {"num_empleado": 100, "nombre": 200, "puesto": 110,
                  "especialidad": 160, "estatus": 80}
        for clave in columnas:
            self.tabla.heading(clave, text=encabezados[clave], anchor="w")
            self.tabla.column(clave, width=anchos[clave], anchor="w")

        self.tabla.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        self.tabla.bind("<<TreeviewSelect>>", self._seleccionar_fila)

    def _cargar_tabla(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        filtro = self.entrada_busqueda.get()
        for empleado in self.controlador.listar_personal(filtro):
            etiqueta_estado = "●  Activo" if empleado.esta_activo else "○  Baja"
            self.tabla.insert(
                "", "end", iid=str(empleado.id_personal),
                values=(empleado.num_empleado, empleado.nombre_completo,
                        empleado.puesto, empleado.especialidad or "—",
                        etiqueta_estado),
            )
            marcar_estado(self.tabla, str(empleado.id_personal),
                          empleado.esta_activo)
        rayar_filas(self.tabla)

    def _seleccionar_fila(self, _evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        id_personal = int(seleccion[0])
        empleado = self.controlador.obtener_personal(id_personal)
        if empleado is None:
            return
        self.id_seleccionado = id_personal
        self.campo_nombre.delete(0, tk.END)
        self.campo_nombre.insert(0, empleado.nombre)
        self.campo_apellidos.delete(0, tk.END)
        self.campo_apellidos.insert(0, empleado.apellidos)
        self.variable_puesto.set(empleado.puesto)
        self.variable_vinculacion.set(empleado.tipo_vinculacion)
        self.campo_cedula.delete(0, tk.END)
        self.campo_cedula.insert(0, empleado.cedula_profesional)
        self.campo_especialidad.delete(0, tk.END)
        self.campo_especialidad.insert(0, empleado.especialidad)
        self.boton_guardar.configure(text="Guardar cambios")
        self._mostrar_mensaje("", "")

    # ---------------- formulario (derecha) ----------------

    def _construir_formulario(self):
        panel = tk.Frame(self, bg=COLORES["blanco"],
                          highlightbackground=COLORES["borde"], highlightthickness=1)
        panel.grid(row=1, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)

        interior = tk.Frame(panel, bg=COLORES["blanco"])
        interior.grid(row=0, column=0, sticky="new", padx=20, pady=14)
        interior.grid_columnconfigure(0, weight=1)

        tk.Label(
            interior, text="Datos del empleado",
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["tarjeta_titulo"], anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        tk.Label(
            interior, text="* Campo obligatorio (la cédula solo aplica a\n"
                             "Médico, Psicoterapeuta, Nutriólogo y Fisioterapeuta)",
            bg=COLORES["blanco"], fg=COLORES["rojo"],
            font=("Arial", 8), anchor="w", justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(0, 12))

        self.campo_nombre = self._fila_texto(interior, 2, "Nombre(s) *")
        self.campo_apellidos = self._fila_texto(interior, 4, "Apellidos *")

        tk.Label(
            interior, text="Puesto *",
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["etiqueta"], anchor="w",
        ).grid(row=6, column=0, sticky="w", pady=(4, 2))
        self.variable_puesto = tk.StringVar(value="")
        ttk.Combobox(
            interior, textvariable=self.variable_puesto,
            values=PUESTOS, state="readonly",
        ).grid(row=7, column=0, sticky="ew", pady=(0, 4))

        tk.Label(
            interior, text="Tipo de vinculación *",
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["etiqueta"], anchor="w",
        ).grid(row=8, column=0, sticky="w", pady=(4, 2))
        self.variable_vinculacion = tk.StringVar(value=TIPOS_VINCULACION[0])
        ttk.Combobox(
            interior, textvariable=self.variable_vinculacion,
            values=TIPOS_VINCULACION, state="readonly",
        ).grid(row=9, column=0, sticky="ew", pady=(0, 4))

        self.campo_cedula = self._fila_texto(interior, 10, "Cédula profesional")
        self.campo_especialidad = self._fila_texto(interior, 12, "Especialidad")

        self.etiqueta_mensaje = tk.Label(
            interior, text="", bg=COLORES["blanco"],
            font=("Arial", 9, "bold"), anchor="w", justify="left", wraplength=280,
        )
        self.etiqueta_mensaje.grid(row=14, column=0, sticky="w", pady=(8, 8))

        botones = tk.Frame(interior, bg=COLORES["blanco"])
        botones.grid(row=15, column=0, sticky="ew")
        botones.grid_columnconfigure(0, weight=1)
        botones.grid_columnconfigure(1, weight=1)

        self.boton_guardar = Boton(botones, "Guardar empleado", self._guardar)
        self.boton_guardar.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        boton_baja = BotonContorno(
            botones, "Dar de baja", self._confirmar_baja,
            COLORES["rojo"], COLORES["rojo_claro"],
        )
        boton_baja.grid(row=0, column=1, sticky="ew")

    def _fila_texto(self, padre, fila, etiqueta):
        tk.Label(
            padre, text=etiqueta, bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["etiqueta"], anchor="w",
        ).grid(row=fila, column=0, sticky="w", pady=(4, 2))
        entrada = tk.Entry(
            padre, font=FUENTES["texto"], bg=COLORES["campo"], relief="flat",
            highlightbackground=COLORES["borde_campo"],
            highlightcolor=COLORES["turquesa"], highlightthickness=1,
        )
        entrada.grid(row=fila + 1, column=0, sticky="ew", ipady=5)
        return entrada

    # ---------------- acciones ----------------

    def _nuevo_personal(self):
        self.id_seleccionado = None
        for campo in (self.campo_nombre, self.campo_apellidos,
                      self.campo_cedula, self.campo_especialidad):
            campo.delete(0, tk.END)
        self.variable_puesto.set("")
        self.variable_vinculacion.set(TIPOS_VINCULACION[0])
        self.boton_guardar.configure(text="Guardar empleado")
        self.tabla.selection_remove(self.tabla.selection())
        self._mostrar_mensaje("", "")
        self.campo_nombre.focus_set()

    def _guardar(self):
        nombre = self.campo_nombre.get()
        apellidos = self.campo_apellidos.get()
        puesto = self.variable_puesto.get()
        tipo_vinculacion = self.variable_vinculacion.get()
        cedula_profesional = self.campo_cedula.get()
        especialidad = self.campo_especialidad.get()

        try:
            if self.id_seleccionado is None:
                self.controlador.registrar_personal(
                    nombre, apellidos, puesto, tipo_vinculacion,
                    cedula_profesional, especialidad,
                    usuario=self._usuario_actual(),
                )
                self._mostrar_mensaje("Empleado registrado correctamente.", COLORES["verde"])
                self._nuevo_personal()
            else:
                self.controlador.actualizar_personal(
                    self.id_seleccionado, nombre, apellidos, puesto,
                    tipo_vinculacion, cedula_profesional, especialidad,
                    usuario=self._usuario_actual(),
                )
                self._mostrar_mensaje(
                    "Empleado actualizado. Los cambios se guardaron correctamente.",
                    COLORES["verde"],
                )
            self._cargar_tabla()
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _confirmar_baja(self):
        if self.id_seleccionado is None:
            self._mostrar_mensaje("Selecciona un empleado de la tabla primero.", COLORES["rojo"])
            return
        empleado = self.controlador.obtener_personal(self.id_seleccionado)
        if empleado is None:
            return
        confirmar = confirmar_accion(
            self,
            "Dar de baja",
            f"¿Seguro que deseas dar de baja a {empleado.nombre_completo}?",
            detalle=(
                "El registro no se borra: se marca como 'Baja' y queda en el "
                "Historial de movimientos."
            ),
            texto_confirmar="Dar de baja",
            peligroso=True,
        )
        if not confirmar:
            return
        motivo = simpledialog.askstring(
            "Motivo de la baja",
            f"¿Por qué se da de baja a {empleado.nombre_completo}?\n"
            "(ej. renuncia, fin de contrato, cambio de clínica)",
            parent=self,
        )
        if motivo is None:  # canceló el cuadro
            return
        try:
            self.controlador.dar_de_baja_personal(
                self.id_seleccionado, motivo, usuario=self._usuario_actual(),
            )
            self._cargar_tabla()
            self._nuevo_personal()
            self._mostrar_mensaje(
                "Empleado dado de baja. Puedes consultarlo en Historial.",
                COLORES["verde"],
            )
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _usuario_actual(self):
        """Quién tiene la sesión abierta (queda registrado en el historial)."""
        return getattr(self.app, "usuario", None)

    def _mostrar_mensaje(self, texto, color):
        self.etiqueta_mensaje.configure(text=texto, fg=color or COLORES["texto"])
