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
from tkinter import ttk, filedialog

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES, rayar_filas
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

        self.etiqueta_sin_resultados = tk.Label(
            padre,
            text="No se encontraron registros con los filtros aplicados.",
            bg=COLORES["blanco"],
            fg="#64748B",
            font=("Arial", 10),
            anchor="w",
        )
        self.etiqueta_sin_resultados.grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.etiqueta_sin_resultados.grid_remove()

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
            self.etiqueta_sin_resultados.grid_remove()
        else:
            self.etiqueta_total.configure(
                text="", fg=COLORES["texto_secundario"])
            self.etiqueta_sin_resultados.grid()
        self.id_seleccionado = None
        self.etiqueta_detalle.configure(text="")
        habilitar_boton_secundario(self.boton_reactivar, False)

    # ---------------- detalle y acciones ----------------

    def _construir_detalle(self, padre):
        abajo = tk.Frame(padre, bg=COLORES["blanco"])
        abajo.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 16))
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

        BotonContorno(
            abajo,
            "Exportar",
            self._exportar,
            COLORES["turquesa"],
            COLORES["turquesa_claro"],
        ).grid(row=0, column=2, rowspan=2, sticky="e", padx=(8, 0))

        self.boton_expediente = BotonContorno(
            abajo,
            "Expediente PDF",
            self._exportar_expediente,
            COLORES["turquesa_oscuro"],
            COLORES["turquesa_claro"],
        )
        self.boton_expediente.grid(
            row=2, column=0, columnspan=3, sticky="e", pady=(8, 0)
        )

    def _descripcion_filtros(self):
        partes = []
        modulo = self.variable_modulo.get()
        accion = self.variable_accion.get()
        busqueda = self.entrada_busqueda.get().strip()
        if modulo != TODOS:
            partes.append(f"Módulo: {modulo}")
        if accion != TODOS:
            partes.append(f"Acción: {accion}")
        if busqueda:
            partes.append(f"Búsqueda: {busqueda}")
        return " · ".join(partes) if partes else "Sin filtros"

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

        ruta = pedir_formato_exportacion(self, "Exportar historial")
        if not ruta:
            return

        columnas = self.tabla["columns"]
        encabezados = [self.tabla.heading(columna, "text") for columna in columnas]
        subtitulo = self._descripcion_filtros()
        try:
            if ruta.lower().endswith(".csv"):
                exportar_csv(
                    "Historial de movimientos", subtitulo,
                    encabezados, filas, ruta,
                )
            elif ruta.lower().endswith(".pdf"):
                exportar_pdf(
                    "Historial de movimientos", subtitulo,
                    encabezados, filas, ruta,
                )
            else:
                exportar_txt(
                    "Historial de movimientos", subtitulo,
                    encabezados, filas, ruta,
                )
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

    def _resolver_paciente_expediente(self):
        """Paciente seleccionado o identificado por el filtro de búsqueda."""

        if self.id_seleccionado is not None:
            movimiento = self.controlador.obtener(self.id_seleccionado)
            if movimiento is not None and movimiento.tabla == "pacientes":
                paciente = self.app.repositorios.pacientes.buscar_por_id(
                    movimiento.id_registro
                )
                if paciente is not None:
                    return paciente

        texto = self.entrada_busqueda.get().strip()
        if texto:
            encontrados = self.app.repositorios.pacientes.buscar(
                texto, incluir_bajas=True
            )
            if len(encontrados) == 1:
                return encontrados[0]
        return None

    def _exportar_expediente(self):
        paciente = self._resolver_paciente_expediente()
        if paciente is None:
            mostrar_mensaje(
                self,
                "Sin paciente seleccionado",
                "Selecciona un movimiento de un paciente o escribe su "
                "expediente o nombre en el buscador para identificar a un "
                "único paciente.",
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
        if not confirmar_accion(
            self,
            "Reactivar registro",
            f"¿Reactivar a {movimiento.nombre_registro} "
            f"({movimiento.referencia})?",
            detalle=(
                "Volverá a aparecer en la lista de "
                f"{movimiento.modulo.lower()} como activo."
            ),
            texto_confirmar="Reactivar",
            peligroso=False,
        ):
            return
        motivo = pedir_texto(
            self,
            "Reactivar registro",
            "Motivo de la reactivación (opcional):",
            detalle="Puedes dejarlo vacío si no necesitas registrar un motivo.",
            placeholder="Motivo (opcional)",
            obligatorio=False,
            texto_confirmar="Reactivar",
            peligroso=False,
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
            mostrar_mensaje(self, "No se pudo reactivar", str(error), tipo="error")
