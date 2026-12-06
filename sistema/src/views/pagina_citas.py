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
from datetime import date
from tkinter import ttk, messagebox, simpledialog

from src.views.pagina_base import PaginaBase
from src.views.theme import COLORES, FUENTES, rayar_filas
from src.views.components.encabezado_pagina import EncabezadoPagina
from src.views.components.aviso_campo import (
    crear_aviso,
    mostrar_aviso,
    ocultar_aviso,
    ocultar_aviso_si_caracter_valido,
)
from src.views.components.boton import Boton, BotonContorno
from src.views.components.combo_buscable import ComboBuscable
from src.views.components.selector_fecha_hora import (
    abrir_calendario,
    abrir_reloj,
    fecha_desde_texto,
)
from src.views.components.entrada_restringida import (
    DIGITOS,
    EntradaFecha,
    EntradaHora,
    es_consultorio_parcial,
)

from src.models.cita import MODALIDADES, ESTADOS
from src.controllers.controlador_citas import (
    ControladorCitas,
    CampoVacio,
    DatoInvalido,
)


# HERENCIA: PaginaCitas es hija de PaginaBase (ver pagina_base.py).
class PaginaCitas(PaginaBase):

    # POLIMORFISMO: sobrescribe el método abstracto PaginaBase.construir().
    def construir(self):
        self.controlador = ControladorCitas(
            self.app.repositorios.citas,
            self.app.repositorios.pacientes,
            self.app.repositorios.personal,
            self.app.repositorios.servicios,
        )
        self.id_seleccionado = None
        self.id_editando = None  # cita cargada en el formulario para editar
        self._opciones_pacientes()
        self._opciones_personal()

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2, minsize=305)

        EncabezadoPagina(
            self,
            "Agenda de citas",
            "Administra las citas y consulta qué paciente atenderá cada especialista.",
            "+ Nueva cita",
            self._nueva_cita,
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

        self._construir_filtros(contenedor)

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
        self.tabla.tag_configure("pendiente", foreground=COLORES["amarillo"])
        self.tabla.tag_configure("confirmada", foreground=COLORES["verde"])
        self.tabla.tag_configure("cancelada", foreground=COLORES["rojo"])
        self.tabla.tag_configure("no_asistio", foreground=COLORES["rojo"])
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
        return BotonContorno(padre, texto, comando, color, color_hover)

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

    def _construir_filtros(self, contenedor):
        """Filtrar por fecha, profesional y/o paciente (pedido de la clínica)."""
        barra = tk.Frame(contenedor, bg=COLORES["blanco"])
        barra.grid(row=0, column=0, sticky="ew", padx=16, pady=(10, 8))
        for columna, peso in ((0, 0), (1, 1), (2, 1), (3, 0)):
            barra.grid_columnconfigure(columna, weight=peso)

        for columna, texto in enumerate(
                ("Fecha (dd/mm/aaaa)", "Profesional", "Paciente")):
            tk.Label(barra, text=texto, bg=COLORES["blanco"],
                     fg=COLORES["texto_secundario"], font=("Arial", 8, "bold"),
                     anchor="w").grid(row=0, column=columna, sticky="w",
                                      padx=(0, 8))

        marco_fecha = tk.Frame(barra, bg=COLORES["blanco"])
        marco_fecha.grid(row=1, column=0, sticky="w", padx=(0, 8))
        self.entrada_fecha_filtro = EntradaFecha(marco_fecha, width=11)
        self.entrada_fecha_filtro.grid(row=0, column=0, ipady=4)
        self.entrada_fecha_filtro.bind("<KeyRelease>", lambda e: self._cargar_tabla(),
                                       add="+")
        self._boton_mini(marco_fecha, "Cal.", lambda: self._elegir_fecha(
            self.entrada_fecha_filtro, recargar=True)).grid(row=0, column=1,
                                                            padx=(4, 0))

        self.filtro_personal = ComboBuscable(barra, list(self._mapa_personal))
        self.filtro_personal.grid(row=1, column=1, sticky="ew", padx=(0, 8))
        self.filtro_paciente = ComboBuscable(barra, list(self._mapa_pacientes))
        self.filtro_paciente.grid(row=1, column=2, sticky="ew", padx=(0, 8))
        for combo in (self.filtro_personal, self.filtro_paciente):
            combo.bind("<<ComboboxSelected>>", lambda e: self._cargar_tabla(),
                       add="+")
            combo.bind("<KeyRelease>", self._filtro_borrado, add="+")

        self._boton_mini(barra, "Limpiar", self._limpiar_filtros).grid(
            row=1, column=3, sticky="e")

    def _boton_mini(self, padre, texto, comando):
        boton = BotonContorno(padre, texto, comando,
                              COLORES["texto_secundario"], COLORES["gris_claro"])
        boton.boton.configure(fg=COLORES["texto"], font=("Arial", 9), padx=6, pady=2)
        return boton

    def _filtro_borrado(self, evento):
        if not evento.widget.get().strip():
            self._cargar_tabla()

    def _limpiar_filtros(self):
        self.entrada_fecha_filtro.delete(0, tk.END)
        self.filtro_personal.limpiar()
        self.filtro_paciente.limpiar()
        self._cargar_tabla()

    def _cargar_tabla(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        id_personal = self._mapa_personal.get(self.filtro_personal.valor_seleccionado())
        id_paciente = self._mapa_pacientes.get(self.filtro_paciente.valor_seleccionado())
        try:
            citas = self.controlador.listar_citas(
                self.entrada_fecha_filtro.get(), id_personal, id_paciente)
        except DatoInvalido:
            # Mientras el usuario sigue escribiendo la fecha, simplemente
            # no filtramos por fecha todavía (no es un error que deba mostrarse).
            citas = self.controlador.listar_citas("", id_personal, id_paciente)
        pacientes, personal = self.controlador.nombres_para_tabla()
        servicios = {s.id_servicio: s for s in self.controlador.listar_servicios()}
        for cita in citas:
            paciente = pacientes.get(cita.id_paciente)
            profesional = personal.get(cita.id_personal)
            servicio = servicios.get(cita.id_servicio)
            self.tabla.insert(
                "", "end", iid=str(cita.id_cita), tags=(cita.estado,),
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
        rayar_filas(self.tabla)

    def _seleccionar_fila(self, _evento):
        seleccion = self.tabla.selection()
        self.id_seleccionado = int(seleccion[0]) if seleccion else None
        if self.id_seleccionado is None:
            return
        cita = self.controlador.obtener_cita(self.id_seleccionado)
        if cita is None:
            return
        self._cargar_en_formulario(cita)
        if self.controlador.se_puede_editar(cita):
            self.id_editando = cita.id_cita
            self.titulo_formulario.configure(text=f"Editar cita No. {cita.numero}")
            self.boton_guardar.configure(text="Guardar cambios")
            self._mostrar_mensaje("", "")
        else:
            self.id_editando = None
            self.titulo_formulario.configure(text=f"Cita No. {cita.numero} (solo consulta)")
            self.boton_guardar.configure(text="Agendar como nueva cita")
            self._mostrar_mensaje(
                f"Esta cita está \"{cita.estado}\" y ya no se puede modificar. "
                "Puedes usar sus datos para agendar una nueva.",
                COLORES["amarillo"])

    def _cargar_en_formulario(self, cita):
        """Pone los datos de la cita en el formulario de la derecha."""
        paciente = {v: k for k, v in self._mapa_pacientes.items()}.get(cita.id_paciente, "")
        personal = {v: k for k, v in self._mapa_personal.items()}.get(cita.id_personal, "")
        servicio = {s.id_servicio: s.nombre
                    for s in self.controlador.listar_servicios()}.get(cita.id_servicio, "")
        self.combo_paciente.set(paciente)
        self.combo_personal.set(personal)
        self.combo_servicio.set(servicio)
        for campo, valor in ((self.campo_fecha, cita.fecha_texto),
                             (self.campo_hora, cita.hora_inicio.strftime("%H:%M")),
                             (self.campo_consultorio, cita.consultorio or "")):
            campo.delete(0, tk.END)
            campo.insert(0, valor)
        self.variable_modalidad.set(cita.modalidad or MODALIDADES[0])

    def _nueva_cita(self):
        """Deja el formulario vacío para agendar una cita nueva."""
        self.id_editando = None
        self.id_seleccionado = None
        self.tabla.selection_remove(self.tabla.selection())
        for combo in (self.combo_paciente, self.combo_personal, self.combo_servicio):
            combo.limpiar()
        for campo in (self.campo_fecha, self.campo_hora, self.campo_consultorio):
            campo.delete(0, tk.END)
        self.variable_modalidad.set(MODALIDADES[0])
        self.titulo_formulario.configure(text="Agendar nueva cita")
        self.boton_guardar.configure(text="Agendar cita")
        self._mostrar_mensaje("", "")

    def _salir_de_edicion(self):
        """Después de cambiar el estado, el formulario vuelve a 'nueva cita'
        (sin borrar el mensaje que se esté mostrando)."""
        self.id_editando = None
        self.titulo_formulario.configure(text="Agendar nueva cita")
        self.boton_guardar.configure(text="Agendar cita")

    def _elegir_fecha(self, entrada, recargar=False):
        def poner(valor):
            entrada.delete(0, tk.END)
            entrada.insert(0, valor.strftime("%d/%m/%Y"))
            if recargar:
                self._cargar_tabla()
        abrir_calendario(self, entrada,
                         fecha_desde_texto(entrada.get(), date.today()), poner)

    def _elegir_hora(self):
        def poner(valor):
            self.campo_hora.delete(0, tk.END)
            self.campo_hora.insert(0, valor)
        abrir_reloj(self, self.campo_hora, self.campo_hora.get(), poner)

    # ---------------- formulario (derecha) ----------------

    def _construir_formulario(self):
        panel = tk.Frame(self, bg=COLORES["blanco"],
                          highlightbackground=COLORES["borde"], highlightthickness=1)
        panel.grid(row=1, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)

        interior = tk.Frame(panel, bg=COLORES["blanco"])
        interior.grid(row=0, column=0, sticky="new", padx=20, pady=14)
        interior.grid_columnconfigure(0, weight=1)

        self.titulo_formulario = tk.Label(
            interior, text="Agendar nueva cita",
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["tarjeta_titulo"], anchor="w",
        )
        self.titulo_formulario.grid(row=0, column=0, sticky="w", pady=(0, 4))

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
            list(self._mapa_pacientes))
        self.combo_personal = self._fila_combo_buscable(
            interior, 4, "Profesional * (escribe para buscar)",
            list(self._mapa_personal))
        self.combo_servicio = self._fila_combo_buscable(
            interior, 6, "Servicio (opcional; sin servicio dura 60 min)",
            [s.nombre for s in self.controlador.listar_servicios()])

        self.campo_fecha = self._fila_entrada(
            interior, 8, "Fecha * (dd/mm/aaaa)", EntradaFecha,
            DIGITOS + "/",
            boton=("Calendario", lambda: self._elegir_fecha(self.campo_fecha)))
        self.campo_hora = self._fila_entrada(
            interior, 10, "Hora de inicio * (HH:MM, 24h)", EntradaHora,
            DIGITOS + ":", boton=("Reloj", self._elegir_hora))
        self.campo_consultorio = self._fila_combo_buscable(
            interior, 12, "Consultorio (opcional, ej. Psicoterapia A)",
            self.controlador.listar_consultorios())
        self.campo_consultorio.configure(
            validate="key",
            validatecommand=(
                self.campo_consultorio.register(es_consultorio_parcial), "%P"),
        )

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
                      caracteres_validos, boton=None):
        self._etiqueta(padre, fila, etiqueta)
        contenedor = tk.Frame(padre, bg=COLORES["blanco"])
        contenedor.grid(row=fila + 1, column=0, sticky="ew")
        contenedor.grid_columnconfigure(0, weight=1)
        if boton is not None:
            texto, comando = boton
            boton_extra = BotonContorno(
                contenedor, texto, comando,
                COLORES["turquesa_oscuro"], COLORES["turquesa_claro"])
            boton_extra.grid(row=0, column=1, sticky="nse", padx=(6, 0))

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
            if self.id_editando is not None:
                cita = self.controlador.editar_cita(
                    self.id_editando, id_paciente, id_personal, servicio,
                    fecha_texto, hora_texto, consultorio, modalidad,
                )
                mensaje = f"Cita No. {cita.numero} actualizada correctamente."
            else:
                cita = self.controlador.agendar_cita(
                    id_paciente, id_personal, servicio, fecha_texto, hora_texto,
                    consultorio, modalidad,
                )
                mensaje = "Cita agendada correctamente."
            self._nueva_cita()
            for campo in (self.campo_fecha, self.campo_hora, self.campo_consultorio):
                aviso = getattr(campo, "_aviso", None)
                if aviso is not None:
                    ocultar_aviso(aviso)
            self.campo_consultorio.establecer_opciones(
                self.controlador.listar_consultorios())
            self._cargar_tabla()
            self._mostrar_mensaje(mensaje, COLORES["verde"])
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _cambiar_estado(self, nuevo_estado):
        if self.id_seleccionado is None:
            self._mostrar_mensaje("Selecciona una cita de la tabla primero.", COLORES["rojo"])
            return
        self.controlador.marcar_estado(self.id_seleccionado, nuevo_estado)
        self._salir_de_edicion()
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
            self._salir_de_edicion()
            self._mostrar_mensaje("Cita cancelada.", COLORES["verde"])
            self._cargar_tabla()
        except (CampoVacio, DatoInvalido) as error:
            self._mostrar_mensaje(str(error), COLORES["rojo"])

    def _mostrar_mensaje(self, texto, color):
        self.etiqueta_mensaje.configure(text=texto, fg=color or COLORES["texto"])
