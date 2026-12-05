"""
Vista de Agenda de citas.

Mismo patrón visual que Pacientes y Personal (A10): tabla a la izquierda
con las citas, formulario de alta a la derecha. Abajo de la tabla hay
acciones rápidas para cambiar el estado de la cita seleccionada
(confirmar, marcar completada/no asistió, o cancelar con motivo).

Esta vista NO valida nada por su cuenta — incluso el aviso de traslape de
horario lo calcula ControladorCitas, no esta clase.

Para que sea rápido con muchos registros, Paciente, Profesional y
Servicio usan ComboBuscable (se puede escribir para buscar), y Fecha,
Hora y Consultorio usan entradas que solo aceptan números (no dejan
escribir letras ni símbolos).
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES
from src.views.components.encabezado_pagina import EncabezadoPagina
from src.views.components.aviso_campo import (
    crear_aviso,
    mostrar_aviso,
    ocultar_aviso,
    ocultar_aviso_si_caracter_valido,
)
from src.views.components.boton import Boton, configurar_boton_secundario
from src.views.components.combo_buscable import ComboBuscable
from src.views.components.entrada_restringida import (
    CARACTERES_CONSULTORIO,
    DIGITOS,
    EntradaConsultorio,
    EntradaFecha,
    EntradaHora,
)
from src.models.cita import MODALIDADES, ESTADOS
from src.controllers.controlador_citas import (
    ControladorCitas,
    CampoVacio,
    DatoInvalido,
)


class PaginaCitas(PaginaBase):

    def construir(self):
        self.controlador = ControladorCitas(
            self.app.repositorios.citas,
            self.app.repositorios.pacientes,
            self.app.repositorios.personal,
            self.app.repositorios.servicios,
        )
        self.id_seleccionado = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2, minsize=305)

        EncabezadoPagina(
            self,
            "Agenda de citas",
            "Administra las citas y consulta qué paciente atenderá cada especialista.",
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

        barra_filtro = tk.Frame(contenedor, bg=COLORES["blanco"])
        barra_filtro.grid(row=0, column=0, sticky="ew", padx=16, pady=12)
        barra_filtro.grid_columnconfigure(0, weight=1)

        self.entrada_fecha_filtro = EntradaFecha(barra_filtro)
        self.entrada_fecha_filtro.grid(row=0, column=0, sticky="ew", ipady=5, padx=(0, 10))
        self.entrada_fecha_filtro.bind("<KeyRelease>", lambda e: self._cargar_tabla())

        tk.Label(
            barra_filtro, text="⌕  Filtrar por fecha (dd/mm/aaaa, vacío = todas)",
            bg=COLORES["blanco"], fg=COLORES["texto_secundario"],
            font=FUENTES["subtitulo"],
        ).grid(row=0, column=1, sticky="e")

        columnas = ("folio", "paciente", "profesional", "servicio",
                    "consultorio", "fecha", "horario", "estado")
        self.tabla = ttk.Treeview(
            contenedor, columns=columnas, show="headings", selectmode="browse",
        )
        encabezados = {
            "folio": "No.", "paciente": "Paciente", "profesional": "Profesional",
            "servicio": "Servicio", "consultorio": "Consultorio",
            "fecha": "Fecha", "horario": "Horario", "estado": "Estado",
        }
        anchos = {"folio": 45, "paciente": 125, "profesional": 115,
                  "servicio": 105, "consultorio": 90, "fecha": 75,
                  "horario": 90, "estado": 80}
        for clave in columnas:
            self.tabla.heading(clave, text=encabezados[clave], anchor="w")
            self.tabla.column(clave, width=anchos[clave], minwidth=55, anchor="w")
        self.tabla.bind("<Configure>", self._ajustar_columnas)

        self.tabla.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 8))
        self.tabla.bind("<<TreeviewSelect>>", self._seleccionar_fila)

        acciones = tk.Frame(contenedor, bg=COLORES["blanco"])
        acciones.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))

        self._acciones_en_una_fila = None
        self.botones_accion = [
            self._boton_accion(
                acciones, "Confirmar", COLORES["azul"], COLORES["azul_claro"],
                lambda: self._cambiar_estado("confirmada"),
            ),
            self._boton_accion(
                acciones, "Marcar completada", COLORES["verde"],
                COLORES["verde_claro"],
                lambda: self._cambiar_estado("completada"),
            ),
            self._boton_accion(
                acciones, "No asistió", COLORES["amarillo"],
                COLORES["amarillo_claro"],
                lambda: self._cambiar_estado("no_asistio"),
            ),
            self._boton_accion(
                acciones, "Cancelar cita", COLORES["rojo"], COLORES["rojo_claro"],
                self._cancelar_cita_seleccionada,
            ),
        ]
        acciones.bind(
            "<Configure>",
            lambda evento: self._acomodar_acciones(evento.width, acciones),
        )
        self._acomodar_acciones(acciones.winfo_width(), acciones)

    def _boton_accion(self, padre, texto, color, color_hover, comando):
        boton = tk.Button(padre, text=texto, command=comando)
        configurar_boton_secundario(boton, color, color_hover)
        return boton

    def _acomodar_acciones(self, ancho, marco):
        try:
            if not marco.winfo_exists():
                return
            necesario = sum(b.winfo_reqwidth() + 6 for b in self.botones_accion)
            una_fila = ancho >= necesario
            if una_fila == self._acciones_en_una_fila:
                return

            self._acciones_en_una_fila = una_fila
            for columna in (0, 1):
                marco.grid_columnconfigure(columna, weight=0 if una_fila else 1)

            for indice, boton in enumerate(self.botones_accion):
                boton.grid_forget()
                if una_fila:
                    boton.grid(row=0, column=indice, sticky="w", padx=(0, 6))
                else:
                    boton.grid(
                        row=indice // 2,
                        column=indice % 2,
                        sticky="ew",
                        padx=(0, 6),
                        pady=(0, 6),
                    )
        except tk.TclError:
            return

    def _ajustar_columnas(self, evento):
        disponible = max(420, evento.width - 2)
        proporciones = (
            ("folio", 0.05), ("paciente", 0.18), ("profesional", 0.16),
            ("servicio", 0.15), ("consultorio", 0.11), ("fecha", 0.10),
            ("horario", 0.13), ("estado", 0.12),
        )
        for clave, proporcion in proporciones:
            self.tabla.column(
                clave, width=max(55, int(disponible * proporcion))
            )

    def _cargar_tabla(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        try:
            citas = self.controlador.listar_citas(self.entrada_fecha_filtro.get())
        except DatoInvalido:
            # Mientras el usuario sigue escribiendo la fecha, simplemente
            # no filtramos todavía (no es un error que deba mostrarse).
            citas = self.controlador.listar_citas("")
        pacientes, personal = self.controlador.nombres_para_tabla()
        servicios = {s.id_servicio: s for s in self.controlador.listar_servicios()}
        for cita in citas:
            paciente = pacientes.get(cita.id_paciente)
            profesional = personal.get(cita.id_personal)
            servicio = servicios.get(cita.id_servicio)
            self.tabla.insert(
                "", "end", iid=str(cita.id_cita),
                values=(
                    cita.numero,
                    paciente.nombre_completo if paciente else "—",
                    profesional.nombre_completo if profesional else "—",
                    servicio.nombre if servicio else "—",
                    cita.consultorio or "—",
                    cita.fecha_texto,
                    cita.horario_texto,
                    cita.estado,
                ),
            )

    def _seleccionar_fila(self, _evento):
        seleccion = self.tabla.selection()
        self.id_seleccionado = int(seleccion[0]) if seleccion else None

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
            interior, text="Agendar nueva cita",
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["tarjeta_titulo"], anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        self.etiqueta_aviso = tk.Label(
            interior, text="* Si el profesional ya tiene otra cita en ese\n"
                             "horario, se mostrará un aviso y no se guardará.",
            bg=COLORES["blanco"], fg=COLORES["amarillo"],
            font=("Arial", 8), anchor="w", justify="left", wraplength=265,
        )
        self.etiqueta_aviso.grid(row=1, column=0, sticky="w", pady=(0, 8))
        interior.bind("<Configure>", self._ajustar_ancho_aviso, add="+")

        self.combo_paciente = self._fila_combo_buscable(
            interior, 2, "Paciente * (escribe nombre o expediente)",
            self._opciones_pacientes())
        self.combo_personal = self._fila_combo_buscable(
            interior, 4, "Profesional * (escribe para buscar)",
            self._opciones_personal())
        self.combo_servicio = self._fila_combo_buscable(
            interior, 6, "Servicio (opcional; sin servicio dura 60 min)",
            [s.nombre for s in self.controlador.listar_servicios()])

        self.campo_fecha = self._fila_entrada(
            interior, 8, "Fecha * (dd/mm/aaaa)", EntradaFecha,
            DIGITOS + "/")
        self.campo_hora = self._fila_entrada(
            interior, 10, "Hora de inicio * (HH:MM, 24h)", EntradaHora,
            DIGITOS + ":")
        self.campo_consultorio = self._fila_entrada(
            interior, 12, "Consultorio (opcional, ej. Psicoterapia A)",
            EntradaConsultorio, CARACTERES_CONSULTORIO)

        self.variable_modalidad = tk.StringVar(value=MODALIDADES[0])
        self._fila_combo(interior, 14, "Modalidad", self.variable_modalidad,
                          list(MODALIDADES))

        self.etiqueta_mensaje = tk.Label(
            interior, text="", bg=COLORES["blanco"],
            font=("Arial", 9, "bold"), anchor="w", justify="left", wraplength=280,
        )
        self.etiqueta_mensaje.grid(row=16, column=0, sticky="w", pady=(8, 8))

        self.boton_guardar = Boton(interior, "Agendar cita", self._agendar)
        self.boton_guardar.grid(row=17, column=0, sticky="ew", pady=(2, 0))

    def _ajustar_ancho_aviso(self, evento):
        self.etiqueta_aviso.configure(wraplength=max(200, evento.width - 8))

    def _etiqueta(self, padre, fila, texto):
        tk.Label(
            padre, text=texto, bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["etiqueta"], anchor="w",
        ).grid(row=fila, column=0, sticky="w", pady=(4, 2))

    def _fila_entrada(self, padre, fila, etiqueta, crear_entrada,
                      caracteres_validos):
        self._etiqueta(padre, fila, etiqueta)
        contenedor = tk.Frame(padre, bg=COLORES["blanco"])
        contenedor.grid(row=fila + 1, column=0, sticky="ew")
        contenedor.grid_columnconfigure(0, weight=1)

        entrada = crear_entrada(contenedor)
        entrada.grid(row=0, column=0, sticky="ew", ipady=5)
        aviso = crear_aviso(contenedor, wraplength=260)
        entrada.al_rechazar = lambda mensaje: mostrar_aviso(aviso, mensaje)
        entrada._aviso = aviso
        entrada.bind(
            "<KeyRelease>",
            lambda evento: ocultar_aviso_si_caracter_valido(
                evento, aviso, caracteres_validos
            ),
            add="+",
        )
        return entrada

    def _fila_combo_buscable(self, padre, fila, etiqueta, opciones):
        self._etiqueta(padre, fila, etiqueta)
        combo = ComboBuscable(padre, opciones)
        combo.grid(row=fila + 1, column=0, sticky="ew", pady=(0, 4))
        return combo

    def _fila_combo(self, padre, fila, etiqueta, variable, valores):
        self._etiqueta(padre, fila, etiqueta)
        combo = ttk.Combobox(
            padre, textvariable=variable, values=valores, state="readonly",
        )
        combo.grid(row=fila + 1, column=0, sticky="ew", pady=(0, 4))
        return combo

    def _opciones_pacientes(self):
        self._mapa_pacientes = {
            f"{p.folio} · {p.nombre_completo}": p.id_paciente
            for p in self.controlador.listar_pacientes()
        }
        return list(self._mapa_pacientes.keys())

    def _opciones_personal(self):
        self._mapa_personal = {
            f"{p.nombre_completo} ({p.puesto}"
            f"{' · ' + p.especialidad if p.especialidad else ''})": p.id_personal
            for p in self.controlador.listar_personal()
        }
        return list(self._mapa_personal.keys())

    # ---------------- acciones ----------------

    def _agendar(self):
        # Si escribió algo que no está en la lista, se avisa claro en vez
        # del genérico "campo obligatorio".
        for combo, nombre in ((self.combo_paciente, "paciente"),
                              (self.combo_personal, "profesional"),
                              (self.combo_servicio, "servicio")):
            if combo.get().strip() and combo.valor_seleccionado() is None:
                self._mostrar_mensaje(
                    f"No encontré ese {nombre}. Escribe parte del nombre y "
                    "elígelo de la lista.", COLORES["rojo"])
                combo.focus_set()
                return

        id_paciente = self._mapa_pacientes.get(self.combo_paciente.valor_seleccionado())
        id_personal = self._mapa_personal.get(self.combo_personal.valor_seleccionado())
        servicio = self.combo_servicio.valor_seleccionado() or ""
        fecha_texto = self.campo_fecha.get()
        hora_texto = self.campo_hora.get()
        consultorio = self.campo_consultorio.get()
        modalidad = self.variable_modalidad.get()

        try:
            self.controlador.agendar_cita(
                id_paciente, id_personal, servicio, fecha_texto, hora_texto,
                consultorio, modalidad,
            )
            self._mostrar_mensaje("Cita agendada correctamente.", COLORES["verde"])
            self.campo_fecha.delete(0, tk.END)
            self.campo_hora.delete(0, tk.END)
            self.campo_consultorio.delete(0, tk.END)
            for campo in (self.campo_fecha, self.campo_hora, self.campo_consultorio):
                aviso = getattr(campo, "_aviso", None)
                if aviso is not None:
                    ocultar_aviso(aviso)
            self._cargar_tabla()
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _cambiar_estado(self, nuevo_estado):
        if self.id_seleccionado is None:
            self._mostrar_mensaje("Selecciona una cita de la tabla primero.", COLORES["rojo"])
            return
        self.controlador.marcar_estado(self.id_seleccionado, nuevo_estado)
        self._mostrar_mensaje(f"Cita marcada como \"{nuevo_estado}\".", COLORES["verde"])
        self._cargar_tabla()

    def _cancelar_cita_seleccionada(self):
        if self.id_seleccionado is None:
            self._mostrar_mensaje("Selecciona una cita de la tabla primero.", COLORES["rojo"])
            return
        motivo = simpledialog.askstring(
            "Cancelar cita", "¿Cuál es el motivo de la cancelación?", parent=self,
        )
        if motivo is None:
            return
        try:
            self.controlador.cancelar_cita(self.id_seleccionado, motivo)
            self._mostrar_mensaje("Cita cancelada.", COLORES["verde"])
            self._cargar_tabla()
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _mostrar_mensaje(self, texto, color):
        self.etiqueta_mensaje.configure(text=texto, fg=color or COLORES["texto"])
