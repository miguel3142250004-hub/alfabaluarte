"""Diálogos modales con el estilo visual de Clínica Alfa Baluarte.

Se usan en lugar de los cuadros básicos de ``tkinter.messagebox`` para que
las confirmaciones y los avisos mantengan la misma tarjeta blanca, la
tipografía y los colores del resto del sistema, incluso cuando la ventana
principal está en modo ``-fullscreen`` en Windows.
"""

import tkinter as tk
from tkinter import filedialog

from src.views.theme import FUENTES

_BLANCO = "#FFFFFF"
_BORDE = "#E2E8F0"
_TITULO = "#0F172A"
_MENSAJE = "#1E293B"
_DETALLE = "#64748B"
_SECUNDARIO = "#F1F5F9"
_SECUNDARIO_HOVER = "#E2E8F0"
_TEXTO_SECUNDARIO = "#334155"
_VERDE = "#0F766E"
_ROJO = "#DC2626"
_AMBAR = "#D97706"

_ESTILOS = {
    "info": (_VERDE, "#E6F4F1", "i"),
    "warning": (_AMBAR, "#FEF3C7", "!"),
    "error": (_ROJO, "#FEE2E2", "✕"),
}


class _DialogoModal(tk.Toplevel):
    """Tarjeta modal reutilizable, centrada sobre la ventana principal."""

    def __init__(
        self,
        parent,
        titulo,
        mensaje,
        detalle="",
        color=_VERDE,
        fondo_insignia="#E6F4F1",
        simbolo="?",
        texto_confirmar="Aceptar",
        texto_cancelar=None,
    ):
        raiz = parent.winfo_toplevel()
        super().__init__(raiz)

        self.resultado = False
        self._cerrado = False

        self.withdraw()
        self.title(titulo)
        self.configure(bg=_BLANCO)
        self.resizable(False, False)
        self.transient(raiz)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

        self._construir(
            titulo,
            mensaje,
            detalle,
            color,
            fondo_insignia,
            simbolo,
            texto_confirmar,
            texto_cancelar,
        )

        self.bind("<Return>", self._al_confirmar)
        self.bind("<KP_Enter>", self._al_confirmar)
        self.bind("<Escape>", self._al_cancelar)

        self.update_idletasks()
        self._centrar_sobre(raiz)
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        try:
            self.wait_visibility()
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # construcción visual
    # ------------------------------------------------------------------

    def _construir(
        self,
        titulo,
        mensaje,
        detalle,
        color,
        fondo_insignia,
        simbolo,
        texto_confirmar,
        texto_cancelar,
    ):
        tarjeta = tk.Frame(
            self,
            bg=_BLANCO,
            highlightbackground=_BORDE,
            highlightthickness=1,
        )
        tarjeta.pack(fill="both", expand=True)

        cuerpo = tk.Frame(tarjeta, bg=_BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=26, pady=24)
        cuerpo.grid_columnconfigure(1, weight=1)

        insignia = tk.Canvas(
            cuerpo,
            width=46,
            height=46,
            bg=_BLANCO,
            highlightthickness=0,
            bd=0,
        )
        insignia.create_oval(2, 2, 44, 44, fill=fondo_insignia, outline="")
        insignia.create_text(
            23,
            23,
            text=simbolo,
            fill=color,
            font=("Arial", 18, "bold"),
        )
        insignia.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 14))

        tk.Label(
            cuerpo,
            text=titulo,
            bg=_BLANCO,
            fg=_TITULO,
            font=("Arial", 14, "bold"),
            anchor="w",
            justify="left",
        ).grid(row=0, column=1, sticky="w")

        tk.Label(
            cuerpo,
            text=mensaje,
            bg=_BLANCO,
            fg=_MENSAJE,
            font=FUENTES["texto"],
            anchor="w",
            justify="left",
            wraplength=420,
        ).grid(row=1, column=1, sticky="w", pady=(6, 0))

        if detalle:
            tk.Label(
                cuerpo,
                text=detalle,
                bg=_BLANCO,
                fg=_DETALLE,
                font=("Arial", 9),
                anchor="w",
                justify="left",
                wraplength=420,
            ).grid(row=2, column=1, sticky="w", pady=(10, 0))

        botones = tk.Frame(cuerpo, bg=_BLANCO)
        botones.grid(row=3, column=1, sticky="e", pady=(20, 0))

        self._boton_primario = self._crear_boton(
            botones, texto_confirmar, color, self._aceptar
        )
        self._boton_primario.pack(side="right")

        if texto_cancelar:
            self._crear_boton(
                botones,
                texto_cancelar,
                None,
                self._cancelar,
            ).pack(side="right", padx=(0, 10))

    def _crear_boton(self, padre, texto, color, comando):
        opciones = dict(
            text=texto,
            command=comando,
            font=FUENTES["boton"],
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=18,
            pady=9,
            highlightthickness=0,
        )
        if color is None:
            opciones.update(
                bg=_SECUNDARIO,
                fg=_TEXTO_SECUNDARIO,
                activebackground=_SECUNDARIO_HOVER,
                activeforeground=_TEXTO_SECUNDARIO,
            )
        else:
            opciones.update(
                bg=color,
                fg=_BLANCO,
                activebackground=color,
                activeforeground=_BLANCO,
            )
        return tk.Button(padre, **opciones)

    def _centrar_sobre(self, raiz):
        ancho = max(360, self.winfo_reqwidth())
        alto = self.winfo_reqheight()
        ancho_raiz = raiz.winfo_width()
        alto_raiz = raiz.winfo_height()
        if ancho_raiz <= 1:
            ancho_raiz = raiz.winfo_screenwidth()
        if alto_raiz <= 1:
            alto_raiz = raiz.winfo_screenheight()
        x = raiz.winfo_rootx() + max(0, (ancho_raiz - ancho) // 2)
        y = raiz.winfo_rooty() + max(0, (alto_raiz - alto) // 2)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")

    # ------------------------------------------------------------------
    # acciones
    # ------------------------------------------------------------------

    def _aceptar(self):
        if self._cerrado:
            return
        self._cerrado = True
        self.resultado = True
        self.destroy()

    def _cancelar(self):
        if self._cerrado:
            return
        self._cerrado = True
        self.resultado = False
        self.destroy()

    def _al_confirmar(self, _evento=None):
        self._aceptar()
        return "break"

    def _al_cancelar(self, _evento=None):
        self._cancelar()
        return "break"


def confirmar_accion(
    parent,
    titulo,
    mensaje,
    detalle="",
    texto_confirmar="Confirmar",
    texto_cancelar="Cancelar",
    peligroso=False,
):
    """Muestra una confirmación modal y devuelve True solo si se acepta."""

    if peligroso:
        color, fondo, simbolo = _ROJO, "#FEE2E2", "!"
    else:
        color, fondo, simbolo = _VERDE, "#E6F4F1", "?"

    dialogo = _DialogoModal(
        parent,
        titulo,
        mensaje,
        detalle=detalle,
        color=color,
        fondo_insignia=fondo,
        simbolo=simbolo,
        texto_confirmar=texto_confirmar,
        texto_cancelar=texto_cancelar,
    )
    dialogo.wait_window()
    return bool(dialogo.resultado)


def mostrar_mensaje(parent, titulo, mensaje, tipo="info"):
    """Muestra un aviso modal del tipo ``info``, ``warning`` o ``error``."""

    color, fondo, simbolo = _ESTILOS.get(tipo, _ESTILOS["info"])
    dialogo = _DialogoModal(
        parent,
        titulo,
        mensaje,
        color=color,
        fondo_insignia=fondo,
        simbolo=simbolo,
        texto_confirmar="Aceptar",
        texto_cancelar=None,
    )
    dialogo.wait_window()


# ----------------------------------------------------------------------
# Modal con entrada de texto y selector de formato de exportación
# ----------------------------------------------------------------------

_CAMPO = "#FFFFFF"
_ERROR = "#B42318"


def _centrar_ventana_modal(ventana, raiz, ancho_minimo=400):
    ancho = max(ancho_minimo, ventana.winfo_reqwidth())
    alto = ventana.winfo_reqheight()
    ancho_raiz = raiz.winfo_width()
    alto_raiz = raiz.winfo_height()
    if ancho_raiz <= 1:
        ancho_raiz = raiz.winfo_screenwidth()
    if alto_raiz <= 1:
        alto_raiz = raiz.winfo_screenheight()
    x = raiz.winfo_rootx() + max(0, (ancho_raiz - ancho) // 2)
    y = raiz.winfo_rooty() + max(0, (alto_raiz - alto) // 2)
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")


def _boton_modal(padre, texto, color, comando):
    opciones = dict(
        text=texto,
        command=comando,
        font=FUENTES["boton"],
        bd=0,
        relief="flat",
        cursor="hand2",
        padx=16,
        pady=8,
        highlightthickness=0,
    )
    if color is None:
        opciones.update(
            bg=_SECUNDARIO,
            fg=_TEXTO_SECUNDARIO,
            activebackground=_SECUNDARIO_HOVER,
            activeforeground=_TEXTO_SECUNDARIO,
        )
    else:
        opciones.update(
            bg=color,
            fg=_BLANCO,
            activebackground=color,
            activeforeground=_BLANCO,
        )
    return tk.Button(padre, **opciones)


class _DialogoTexto(tk.Toplevel):
    """Solicita un texto breve con la misma tarjeta visual del sistema."""

    def __init__(
        self,
        parent,
        titulo,
        mensaje,
        detalle="",
        placeholder="",
        obligatorio=True,
        texto_confirmar="Confirmar",
        peligroso=False,
    ):
        raiz = parent.winfo_toplevel()
        super().__init__(raiz)

        self.resultado = None
        self._cerrado = False
        self.placeholder = placeholder
        self.obligatorio = obligatorio
        self._placeholder_activo = False

        self.withdraw()
        self.title(titulo)
        self.configure(bg=_BLANCO)
        self.resizable(False, False)
        self.transient(raiz)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

        color = _ROJO if peligroso else _VERDE
        fondo = "#FEE2E2" if peligroso else "#E6F4F1"
        simbolo = "!" if peligroso else "?"

        self._construir(
            titulo,
            mensaje,
            detalle,
            placeholder,
            color,
            fondo,
            simbolo,
            texto_confirmar,
        )

        self.bind("<Return>", self._al_confirmar)
        self.bind("<KP_Enter>", self._al_confirmar)
        self.bind("<Escape>", self._al_cancelar)

        self.update_idletasks()
        _centrar_ventana_modal(self, raiz)
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        try:
            self.wait_visibility()
            self.grab_set()
            self.entrada.focus_set()
        except tk.TclError:
            pass

    def _construir(
        self,
        titulo,
        mensaje,
        detalle,
        placeholder,
        color,
        fondo,
        simbolo,
        texto_confirmar,
    ):
        tarjeta = tk.Frame(
            self,
            bg=_BLANCO,
            highlightbackground=_BORDE,
            highlightthickness=1,
        )
        tarjeta.pack(fill="both", expand=True)

        cuerpo = tk.Frame(tarjeta, bg=_BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=26, pady=24)
        cuerpo.grid_columnconfigure(1, weight=1)

        insignia = tk.Canvas(
            cuerpo,
            width=46,
            height=46,
            bg=_BLANCO,
            highlightthickness=0,
            bd=0,
        )
        insignia.create_oval(2, 2, 44, 44, fill=fondo, outline="")
        insignia.create_text(
            23,
            23,
            text=simbolo,
            fill=color,
            font=("Arial", 18, "bold"),
        )
        insignia.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 14))

        tk.Label(
            cuerpo,
            text=titulo,
            bg=_BLANCO,
            fg=_TITULO,
            font=("Arial", 14, "bold"),
            anchor="w",
            justify="left",
        ).grid(row=0, column=1, sticky="w")

        tk.Label(
            cuerpo,
            text=mensaje,
            bg=_BLANCO,
            fg=_MENSAJE,
            font=FUENTES["texto"],
            anchor="w",
            justify="left",
            wraplength=430,
        ).grid(row=1, column=1, sticky="w", pady=(6, 0))

        fila = 2
        if detalle:
            tk.Label(
                cuerpo,
                text=detalle,
                bg=_BLANCO,
                fg=_DETALLE,
                font=("Arial", 9),
                anchor="w",
                justify="left",
                wraplength=430,
            ).grid(row=fila, column=1, sticky="w", pady=(10, 0))
            fila += 1

        self.variable = tk.StringVar()
        self.entrada = tk.Entry(
            cuerpo,
            textvariable=self.variable,
            font=FUENTES["texto"],
            bg=_CAMPO,
            fg=_MENSAJE,
            relief="flat",
            highlightbackground=_BORDE,
            highlightcolor=color,
            highlightthickness=1,
        )
        self.entrada.grid(
            row=fila,
            column=1,
            sticky="ew",
            pady=(16, 0),
            ipady=6,
        )
        fila += 1

        self.etiqueta_error = tk.Label(
            cuerpo,
            text="",
            bg=_BLANCO,
            fg=_ERROR,
            font=("Arial", 9, "bold"),
            anchor="w",
            justify="left",
        )
        self.etiqueta_error.grid(row=fila, column=1, sticky="w", pady=(6, 0))
        fila += 1

        if placeholder:
            self._placeholder_activo = True
            self.variable.set(placeholder)
            self.entrada.configure(fg=_DETALLE)
            self.entrada.bind("<FocusIn>", self._al_entrar)
            self.entrada.bind("<FocusOut>", self._al_salir)

        botones = tk.Frame(cuerpo, bg=_BLANCO)
        botones.grid(row=fila, column=1, sticky="e", pady=(18, 0))

        _boton_modal(
            botones,
            texto_confirmar,
            color,
            self._aceptar,
        ).pack(side="right")
        _boton_modal(botones, "Cancelar", None, self._cancelar).pack(
            side="right", padx=(0, 10)
        )

    def _al_entrar(self, _evento=None):
        if self._placeholder_activo:
            self._placeholder_activo = False
            self.variable.set("")
            self.entrada.configure(fg=_MENSAJE)

    def _al_salir(self, _evento=None):
        if not self.variable.get().strip() and self.placeholder:
            self._placeholder_activo = True
            self.variable.set(self.placeholder)
            self.entrada.configure(fg=_DETALLE)

    def _valor(self):
        if self._placeholder_activo:
            return ""
        return self.variable.get()

    def _aceptar(self):
        if self._cerrado:
            return
        texto = self._valor()
        if self.obligatorio and not texto.strip():
            self.etiqueta_error.configure(text="Este campo es obligatorio.")
            self.entrada.focus_set()
            return
        self._cerrado = True
        self.resultado = texto
        self.destroy()

    def _cancelar(self):
        if self._cerrado:
            return
        self._cerrado = True
        self.resultado = None
        self.destroy()

    def _al_confirmar(self, _evento=None):
        self._aceptar()
        return "break"

    def _al_cancelar(self, _evento=None):
        self._cancelar()
        return "break"


class _DialogoFormato(tk.Toplevel):
    """Selector modal del formato de exportación."""

    def __init__(self, parent, titulo):
        raiz = parent.winfo_toplevel()
        super().__init__(raiz)

        self.resultado = None
        self._cerrado = False

        self.withdraw()
        self.title(titulo)
        self.configure(bg=_BLANCO)
        self.resizable(False, False)
        self.transient(raiz)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

        self._construir(titulo)
        self.bind("<Escape>", self._al_cancelar)

        self.update_idletasks()
        _centrar_ventana_modal(self, raiz, ancho_minimo=520)
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        try:
            self.wait_visibility()
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def _construir(self, titulo):
        tarjeta = tk.Frame(
            self,
            bg=_BLANCO,
            highlightbackground=_BORDE,
            highlightthickness=1,
        )
        tarjeta.pack(fill="both", expand=True)

        cuerpo = tk.Frame(tarjeta, bg=_BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=26, pady=24)

        insignia = tk.Canvas(
            cuerpo,
            width=46,
            height=46,
            bg=_BLANCO,
            highlightthickness=0,
            bd=0,
        )
        insignia.create_oval(2, 2, 44, 44, fill="#E6F4F1", outline="")
        insignia.create_text(
            23,
            23,
            text="↓",
            fill=_VERDE,
            font=("Arial", 17, "bold"),
        )
        insignia.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 14))

        tk.Label(
            cuerpo,
            text=titulo,
            bg=_BLANCO,
            fg=_TITULO,
            font=("Arial", 14, "bold"),
            anchor="w",
            justify="left",
        ).grid(row=0, column=1, sticky="w")

        tk.Label(
            cuerpo,
            text="Elige el formato del archivo que deseas generar.",
            bg=_BLANCO,
            fg=_MENSAJE,
            font=FUENTES["texto"],
            anchor="w",
            justify="left",
        ).grid(row=1, column=1, sticky="w", pady=(6, 0))

        formatos = tk.Frame(cuerpo, bg=_BLANCO)
        formatos.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(22, 0))
        for columna in range(3):
            formatos.grid_columnconfigure(columna, weight=1)

        opciones = (
            ("CSV (Excel)", "csv", _VERDE),
            ("PDF (Documento)", "pdf", _TITULO),
            ("TXT (Texto plano)", "txt", _DETALLE),
        )
        for columna, (texto, formato, color) in enumerate(opciones):
            _boton_modal(
                formatos,
                texto,
                color,
                lambda elegido=formato: self._elegir(elegido),
            ).grid(
                row=0,
                column=columna,
                sticky="ew",
                padx=(0 if columna == 0 else 6, 0),
            )

        botones = tk.Frame(cuerpo, bg=_BLANCO)
        botones.grid(row=3, column=0, columnspan=2, sticky="e", pady=(18, 0))
        _boton_modal(botones, "Cancelar", None, self._cancelar).pack(side="right")

    def _elegir(self, formato):
        if self._cerrado:
            return
        self._cerrado = True
        self.resultado = formato
        self.destroy()

    def _cancelar(self):
        if self._cerrado:
            return
        self._cerrado = True
        self.resultado = None
        self.destroy()

    def _al_cancelar(self, _evento=None):
        self._cancelar()
        return "break"


def pedir_texto(
    parent,
    titulo,
    mensaje,
    detalle="",
    placeholder="",
    obligatorio=True,
    texto_confirmar="Confirmar",
    peligroso=False,
):
    """Solicita un texto y devuelve ``None`` si se cancela."""

    dialogo = _DialogoTexto(
        parent,
        titulo,
        mensaje,
        detalle=detalle,
        placeholder=placeholder,
        obligatorio=obligatorio,
        texto_confirmar=texto_confirmar,
        peligroso=peligroso,
    )
    dialogo.wait_window()
    return dialogo.resultado


def _nombre_exportacion(titulo, extension):
    base = str(titulo or "").strip().lower()
    if base.startswith("exportar "):
        base = base[len("exportar "):]
    base = "".join(
        caracter for caracter in base if caracter.isalnum() or caracter in " _-"
    )
    base = "_".join(base.split()) or "registros"
    return f"{base}_alfa_baluarte.{extension}"


def pedir_formato_exportacion(parent, titulo="Exportar registros"):
    """Pide formato y ruta de guardado; devuelve la ruta elegida o ``None``."""

    dialogo = _DialogoFormato(parent, titulo)
    dialogo.wait_window()
    formato = dialogo.resultado
    if formato is None:
        return None

    extensiones = {"csv": "csv", "pdf": "pdf", "txt": "txt"}
    etiquetas = {
        "csv": "CSV (Excel)",
        "pdf": "PDF (Documento)",
        "txt": "TXT (Texto plano)",
    }
    extension = extensiones[formato]
    filetypes = [
        (etiquetas[formato], f"*.{extension}"),
        ("Todos los archivos", "*.*"),
    ]
    ruta = filedialog.asksaveasfilename(
        parent=parent.winfo_toplevel(),
        title="Guardar exportación",
        defaultextension=f".{extension}",
        initialfile=_nombre_exportacion(titulo, extension),
        filetypes=filetypes,
    )
    return ruta or None
