"""
Vista de Pacientes.

Tabla a la izquierda y formulario de alta/edición a la derecha (así se
eligió en A10: "se ve la lista y se edita sin cambiar de pantalla").

Esta vista NO valida nada por su cuenta: todo pasa por ControladorPacientes.
Solo dibuja y reacciona a lo que el controlador le devuelve o le avisa
mediante una excepción (CampoVacio / DatoInvalido).
"""

import tkinter as tk
from tkinter import ttk, filedialog
import calendar
from datetime import datetime

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES, rayar_filas, marcar_estado
from src.views.dialogos import (
    confirmar_accion,
    mostrar_mensaje,
    pedir_formato_exportacion,
    pedir_texto,
)
from src.utils.exportador import (
    exportar_csv,
    exportar_expediente_paciente_pdf,
    exportar_pdf,
    exportar_txt,
)
from src.utils.expediente import (
    construir_expediente,
    nombre_archivo_expediente,
)
from src.views.components.encabezado_pagina import EncabezadoPagina
from src.views.components.aviso_campo import (
    crear_aviso,
    mostrar_aviso,
    ocultar_aviso,
    ocultar_aviso_si_caracter_valido,
)
from src.views.components.boton import Boton, BotonContorno
from src.views.components.entrada_restringida import DIGITOS, EntradaNumerica
from src.views.components.entrada_texto import habilitar_borrar_por_palabra
from src.controllers.controlador_pacientes import ControladorPacientes
from src.models.paciente import ETIQUETAS_SEXO, codigo_sexo, etiqueta_sexo
from src.exceptions.errores import CampoVacio, DatoInvalido


# HERENCIA: PaginaPacientes es hija de PaginaBase (ver pagina_base.py).
class PaginaPacientes(PaginaBase):

    # POLIMORFISMO: sobrescribe el método abstracto PaginaBase.construir().
    def construir(self):
        self.controlador = ControladorPacientes(
            self.app.repositorios.pacientes,
            self.app.repositorios.movimientos,
        )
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
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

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
        barra_busqueda.grid(row=0, column=0, sticky="ew", padx=16, pady=12)
        barra_busqueda.grid_columnconfigure(0, weight=1)

        self.entrada_busqueda = tk.Entry(
            barra_busqueda,
            font=FUENTES["texto"],
            bg=COLORES["campo"],
            relief="flat",
            highlightbackground=COLORES["borde_campo"],
            highlightcolor=COLORES["turquesa"],
            highlightthickness=1,
        )
        self.entrada_busqueda.grid(row=0, column=0, sticky="ew", ipady=5, padx=(0, 10))
        self.entrada_busqueda.insert(0, "")
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self._cargar_tabla())
        habilitar_borrar_por_palabra(self.entrada_busqueda)

        tk.Label(
            barra_busqueda,
            text="⌕  Buscar por nombre o expediente",
            bg=COLORES["blanco"],
            fg=COLORES["texto_secundario"],
            font=FUENTES["subtitulo"],
        ).grid(row=0, column=1, sticky="e")

        BotonContorno(
            barra_busqueda,
            "Exportar",
            self._exportar,
            COLORES["turquesa"],
            COLORES["turquesa_claro"],
        ).grid(row=0, column=2, padx=(12, 0))

        columnas = ("folio", "nombre", "nacimiento", "telefono", "estatus")
        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            selectmode="browse",
        )
        encabezados = {
            "folio": "Expediente",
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
            self.tabla.heading(clave, text=encabezados[clave], anchor="w")
            self.tabla.column(clave, width=anchos[clave], anchor="w")

        self.tabla.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        self.tabla.bind("<<TreeviewSelect>>", self._seleccionar_fila)

        self.etiqueta_sin_resultados = tk.Label(
            contenedor,
            text="No se encontraron registros con los filtros aplicados.",
            bg=COLORES["blanco"],
            fg="#64748B",
            font=("Arial", 10),
            anchor="w",
        )
        self.etiqueta_sin_resultados.grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 14)
        )
        self.etiqueta_sin_resultados.grid_remove()

    def _cargar_tabla(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        filtro = self.entrada_busqueda.get()
        for paciente in self.controlador.listar_pacientes(filtro):
            etiqueta_estado = "●  Activo" if paciente.esta_activo else "○  Baja"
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
            marcar_estado(self.tabla, str(paciente.id_paciente),
                          paciente.esta_activo)
        rayar_filas(self.tabla)

        if self.tabla.get_children():
            self.etiqueta_sin_resultados.grid_remove()
        else:
            self.etiqueta_sin_resultados.grid()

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
        self.campo_fecha.configure(state="normal")
        self.campo_fecha.delete(0, tk.END)
        self.campo_fecha.insert(0, paciente.fecha_nacimiento_texto)
        self.variable_sexo.set(etiqueta_sexo(paciente.sexo))
        self.campo_telefono.delete(0, tk.END)
        self.campo_telefono.insert(0, paciente.telefono)
        self.campo_correo.delete(0, tk.END)
        self.campo_correo.insert(0, paciente.correo)
        self.boton_guardar.configure(text="Guardar cambios")
        self._mostrar_mensaje("", "")
        self._ocultar_aviso_telefono()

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
        interior.grid(row=0, column=0, sticky="new", padx=20, pady=14)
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
        self.campo_fecha = self._fila_fecha(interior, 6)

        tk.Label(
            interior,
            text="Sexo *",
            bg=COLORES["blanco"],
            fg=COLORES["texto"],
            font=FUENTES["etiqueta"],
            anchor="w",
        ).grid(row=8, column=0, sticky="w", pady=(6, 4))
        self.variable_sexo = tk.StringVar(value=ETIQUETAS_SEXO[0])
        combo_sexo = ttk.Combobox(
            interior,
            textvariable=self.variable_sexo,
            values=ETIQUETAS_SEXO,
            state="readonly",
        )
        combo_sexo.grid(row=9, column=0, sticky="ew", pady=(0, 6))

        self.campo_telefono = self._fila_telefono(interior, 10)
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
        self.etiqueta_mensaje.grid(row=14, column=0, sticky="w", pady=(8, 8))

        botones = tk.Frame(interior, bg=COLORES["blanco"])
        botones.grid(row=15, column=0, sticky="ew")
        botones.grid_columnconfigure(0, weight=1)
        botones.grid_columnconfigure(1, weight=1)

        self.boton_guardar = Boton(botones, "Guardar paciente", self._guardar)
        self.boton_guardar.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        boton_baja = BotonContorno(
            botones, "Dar de baja", self._confirmar_eliminar,
            COLORES["rojo"], COLORES["rojo_claro"],
        )
        boton_baja.grid(row=0, column=1, sticky="ew")

        self.boton_expediente = BotonContorno(
            botones, "Expediente PDF", self._exportar_expediente,
            COLORES["turquesa_oscuro"], COLORES["turquesa_claro"],
        )
        self.boton_expediente.grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0)
        )

    def _fila_texto(self, padre, fila, etiqueta):
        self._etiqueta_campo(padre, fila, etiqueta)
        entrada = tk.Entry(
            padre,
            font=FUENTES["texto"],
            bg=COLORES["campo"],
            relief="flat",
            highlightbackground=COLORES["borde_campo"],
            highlightcolor=COLORES["turquesa"],
            highlightthickness=1,
        )
        entrada.grid(row=fila + 1, column=0, sticky="ew", ipady=5)
        habilitar_borrar_por_palabra(entrada)
        return entrada

    def _fila_telefono(self, padre, fila):
        self._etiqueta_campo(padre, fila, "Teléfono * (10 dígitos)")
        contenedor = tk.Frame(padre, bg=COLORES["blanco"])
        contenedor.grid(row=fila + 1, column=0, sticky="ew")
        contenedor.grid_columnconfigure(0, weight=1)

        entrada = EntradaNumerica(contenedor, max_digitos=10)
        entrada.grid(row=0, column=0, sticky="ew", ipady=5)
        habilitar_borrar_por_palabra(entrada)

        aviso = crear_aviso(contenedor, wraplength=260)
        entrada.al_rechazar = lambda mensaje: mostrar_aviso(aviso, mensaje)
        entrada.bind(
            "<KeyRelease>",
            lambda evento: ocultar_aviso_si_caracter_valido(
                evento, aviso, DIGITOS
            ),
            add="+",
        )
        self.aviso_telefono = aviso
        return entrada

    def _etiqueta_campo(self, padre, fila, etiqueta):
        tk.Label(
            padre,
            text=etiqueta,
            bg=COLORES["blanco"],
            fg=COLORES["texto"],
            font=FUENTES["etiqueta"],
            anchor="w",
        ).grid(row=fila, column=0, sticky="w", pady=(4, 2))

    def _fila_fecha(self, padre, fila):
        self._etiqueta_campo(
            padre, fila, "Fecha de nacimiento * (dd/mm/aaaa)"
        )

        contenedor = tk.Frame(padre, bg=COLORES["blanco"])
        contenedor.grid(row=fila + 1, column=0, sticky="ew")
        contenedor.grid_columnconfigure(0, weight=1)

        entrada = tk.Entry(
            contenedor,
            font=FUENTES["texto"],
            bg=COLORES["campo"],
            relief="flat",
            highlightbackground=COLORES["borde_campo"],
            highlightcolor=COLORES["turquesa"],
            highlightthickness=1,
        )
        entrada.grid(row=0, column=0, sticky="ew", ipady=5, padx=(0, 8))
        habilitar_borrar_por_palabra(entrada)

        boton_calendario = BotonContorno(
            contenedor, "Calendario", self._abrir_calendario,
            COLORES["turquesa_oscuro"], COLORES["turquesa_claro"])
        boton_calendario.grid(row=0, column=1, sticky="nse")
        return entrada

    def _seleccionar_fecha_calendario(self, fecha, ventana):
        self.campo_fecha.configure(state="normal")
        self.campo_fecha.delete(0, tk.END)
        self.campo_fecha.insert(0, fecha.strftime("%d/%m/%Y"))
        ventana.destroy()

    @staticmethod
    def _resolver_fecha_inicial_calendario(texto, hoy):
        try:
            return datetime.strptime(texto.strip(), "%d/%m/%Y").date()
        except ValueError:
            return hoy

    def _abrir_calendario(self):
        hoy = datetime.now().date()
        texto_actual = self.campo_fecha.get().strip()
        fecha_inicial = self._resolver_fecha_inicial_calendario(texto_actual, hoy)

        ventana = tk.Toplevel(self)
        ventana.title("Seleccionar fecha")
        ventana.transient(self.winfo_toplevel())
        ventana.grab_set()
        ventana.resizable(False, False)

        anio_actual = tk.IntVar(value=fecha_inicial.year)
        mes_actual = tk.IntVar(value=fecha_inicial.month)
        anio_seleccionado = tk.StringVar(value=str(fecha_inicial.year))

        encabezado = tk.Frame(ventana, bg=COLORES["blanco"])
        encabezado.pack(fill="x", padx=12, pady=(12, 6))

        etiqueta_mes = tk.Label(
            encabezado,
            bg=COLORES["blanco"],
            fg=COLORES["texto"],
            font=FUENTES["subtitulo"],
        )
        etiqueta_mes.grid(row=0, column=1)

        anios = [str(anio) for anio in range(hoy.year, 1899, -1)]
        combo_anio = ttk.Combobox(
            encabezado,
            textvariable=anio_seleccionado,
            values=anios,
            state="readonly",
            width=6,
        )
        combo_anio.grid(row=0, column=2, padx=(6, 0))

        dias = tk.Frame(ventana, bg=COLORES["blanco"])
        dias.pack(padx=12, pady=(0, 12))

        def dibujar_mes():
            for widget in dias.winfo_children():
                widget.destroy()

            anio = anio_actual.get()
            mes = mes_actual.get()
            etiqueta_mes.configure(
                text=f"{calendar.month_name[mes]} {anio}"
            )

            nombres = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")
            for indice, nombre in enumerate(nombres):
                tk.Label(
                    dias,
                    text=nombre,
                    width=5,
                    bg=COLORES["blanco"],
                    fg=COLORES["texto_secundario"],
                    font=("Arial", 9, "bold"),
                ).grid(row=0, column=indice, padx=2, pady=2)

            for semana, dias_semana in enumerate(
                calendar.Calendar(firstweekday=0).monthdayscalendar(anio, mes),
                start=1,
            ):
                for columna, dia in enumerate(dias_semana):
                    if dia == 0:
                        continue
                    fecha = datetime(anio, mes, dia).date()
                    boton = tk.Button(
                        dias,
                        text=str(dia),
                        width=5,
                        relief="flat",
                        cursor="hand2",
                        bg=(
                            COLORES["azul"]
                            if fecha == fecha_inicial
                            else COLORES["blanco"]
                        ),
                        fg=(
                            COLORES["blanco"]
                            if fecha == fecha_inicial
                            else COLORES["texto"]
                        ),
                        command=lambda valor=fecha: seleccionar(valor),
                    )
                    boton.grid(row=semana, column=columna, padx=2, pady=2)

        def cambiar_mes(cantidad):
            mes = mes_actual.get() + cantidad
            anio = anio_actual.get()
            if mes < 1:
                mes = 12
                anio -= 1
            elif mes > 12:
                mes = 1
                anio += 1
            mes_actual.set(mes)
            anio_actual.set(anio)
            anio_seleccionado.set(str(anio))
            dibujar_mes()

        def cambiar_anio(_evento):
            try:
                anio = int(anio_seleccionado.get())
            except ValueError:
                return
            anio_actual.set(anio)
            dibujar_mes()

        def seleccionar(fecha):
            self._seleccionar_fecha_calendario(fecha, ventana)

        tk.Button(
            encabezado,
            text="<",
            command=lambda: cambiar_mes(-1),
            width=3,
            relief="flat",
        ).grid(row=0, column=0)
        tk.Button(
            encabezado,
            text=">",
            command=lambda: cambiar_mes(1),
            width=3,
            relief="flat",
        ).grid(row=0, column=3)
        combo_anio.bind("<<ComboboxSelected>>", cambiar_anio)
        encabezado.grid_columnconfigure(0, weight=1)
        encabezado.grid_columnconfigure(1, weight=2)
        encabezado.grid_columnconfigure(2, weight=1)
        encabezado.grid_columnconfigure(3, weight=1)

        dibujar_mes()

    # ---------------- acciones ----------------

    def _descripcion_filtros(self):
        filtro = self.entrada_busqueda.get().strip()
        return f"Búsqueda: {filtro}" if filtro else "Sin filtros"

    def _exportar(self):
        filas = [
            self.tabla.item(iid, "values")
            for iid in self.tabla.get_children()
        ]
        if not filas:
            mostrar_mensaje(
                self,
                "Sin registros para exportar",
                "La tabla no tiene filas visibles con los filtros actuales.",
                tipo="warning",
            )
            return

        ruta = pedir_formato_exportacion(self, "Exportar pacientes")
        if not ruta:
            return

        columnas = self.tabla["columns"]
        encabezados = [self.tabla.heading(columna, "text") for columna in columnas]
        subtitulo = self._descripcion_filtros()
        try:
            if ruta.lower().endswith(".csv"):
                exportar_csv("Pacientes", subtitulo, encabezados, filas, ruta)
            elif ruta.lower().endswith(".pdf"):
                exportar_pdf("Pacientes", subtitulo, encabezados, filas, ruta)
            else:
                exportar_txt("Pacientes", subtitulo, encabezados, filas, ruta)
        except OSError as error:
            mostrar_mensaje(
                self,
                "No se pudo exportar",
                str(error),
                tipo="error",
            )
            return

        mostrar_mensaje(
            self,
            "Exportación completada",
            f"Archivo guardado en:\n{ruta}",
            tipo="info",
        )

    def _exportar_expediente(self):
        if self.id_seleccionado is None:
            mostrar_mensaje(
                self,
                "Sin paciente seleccionado",
                "Selecciona un paciente de la tabla para generar su "
                "expediente clínico.",
                tipo="warning",
            )
            return

        paciente = self.controlador.obtener_paciente(self.id_seleccionado)
        if paciente is None:
            mostrar_mensaje(
                self,
                "Paciente no encontrado",
                "Vuelve a seleccionar el paciente e inténtalo de nuevo.",
                tipo="warning",
            )
            return

        try:
            datos, registros = construir_expediente(
                self.app.repositorios, paciente
            )
        except Exception as error:
            mostrar_mensaje(
                self,
                "No se pudo consultar el expediente",
                str(error),
                tipo="error",
            )
            return

        ruta = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            title="Guardar expediente en PDF",
            defaultextension=".pdf",
            filetypes=[("Documento PDF", "*.pdf")],
            initialfile=nombre_archivo_expediente(paciente),
        )
        if not ruta:
            return

        try:
            exportar_expediente_paciente_pdf(datos, registros, ruta)
        except OSError as error:
            mostrar_mensaje(
                self,
                "No se pudo generar el PDF",
                str(error),
                tipo="error",
            )
            return

        mostrar_mensaje(
            self,
            "Expediente generado",
            f"Se guardó el expediente de {paciente.nombre_completo} en:\n"
            f"{ruta}",
            tipo="info",
        )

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
        self.variable_sexo.set(ETIQUETAS_SEXO[0])
        self.boton_guardar.configure(text="Guardar paciente")
        self.tabla.selection_remove(self.tabla.selection())
        self._mostrar_mensaje("", "")
        self._ocultar_aviso_telefono()
        self.campo_nombre.focus_set()

    def _guardar(self):
        nombre = self.campo_nombre.get()
        apellidos = self.campo_apellidos.get()
        fecha_texto = self.campo_fecha.get()
        telefono = self.campo_telefono.get()
        correo = self.campo_correo.get()

        try:
            if self.id_seleccionado is None:
                self.controlador.validar_registro(
                    nombre,
                    apellidos,
                    fecha_texto,
                    telefono,
                )
                confirmar = confirmar_accion(
                    self,
                    "Confirmar registro",
                    "¿Estás seguro de que quieres agregar al paciente?",
                    texto_confirmar="Registrar",
                    peligroso=False,
                )
                if not confirmar:
                    return
                self.controlador.registrar_paciente(
                    nombre,
                    apellidos,
                    fecha_texto,
                    codigo_sexo(self.variable_sexo.get()),
                    telefono,
                    correo,
                    usuario=_usuario_de(self),
                )
                # Primero se limpia el formulario y DESPUÉS se muestra el
                # mensaje; al revés, _nuevo_paciente() lo borraría.
                self._nuevo_paciente()
                self._mostrar_mensaje(
                    "Paciente registrado correctamente.", COLORES["verde"]
                )
            else:
                self.controlador.validar_actualizacion(
                    nombre,
                    apellidos,
                    telefono,
                    fecha_texto,
                )
                confirmar = confirmar_accion(
                    self,
                    "Confirmar actualización",
                    "¿Estás seguro de que quieres actualizar al paciente?",
                    texto_confirmar="Actualizar",
                    peligroso=False,
                )
                if not confirmar:
                    return
                self.controlador.actualizar_paciente(
                    self.id_seleccionado,
                    nombre,
                    apellidos,
                    telefono,
                    correo,
                    fecha_texto,
                    usuario=_usuario_de(self),
                    sexo=codigo_sexo(self.variable_sexo.get()),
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
        confirmar = confirmar_accion(
            self,
            "Dar de baja",
            f"¿Seguro que deseas dar de baja a {paciente.nombre_completo}?",
            detalle=(
                "El registro no se borra: se marca como 'Baja' y queda en el "
                "Historial de movimientos."
            ),
            texto_confirmar="Dar de baja",
            peligroso=True,
        )
        if not confirmar:
            return
        motivo = pedir_texto(
            self,
            "Motivo de la baja",
            f"¿Por qué se da de baja a {paciente.nombre_completo}?",
            detalle="El motivo quedará registrado en el Historial de movimientos.",
            placeholder="Escribe el motivo...",
            obligatorio=True,
            texto_confirmar="Dar de baja",
            peligroso=True,
        )
        if motivo is None:  # canceló el cuadro
            return
        try:
            self.controlador.dar_de_baja_paciente(
                self.id_seleccionado, motivo, usuario=_usuario_de(self)
            )
            self._cargar_tabla()
            self._nuevo_paciente()
            self._mostrar_mensaje(
                "Paciente dado de baja. Puedes consultarlo en Historial.",
                COLORES["verde"],
            )
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _mostrar_mensaje(self, texto, color):
        self.etiqueta_mensaje.configure(text=texto, fg=color or COLORES["texto"])

    def _ocultar_aviso_telefono(self):
        aviso = getattr(self, "aviso_telefono", None)
        if aviso is not None:
            ocultar_aviso(aviso)


def _usuario_de(vista):
    """Usuario con sesión iniciada (para el historial). None en pruebas."""
    return getattr(getattr(vista, "app", None), "usuario", None)
