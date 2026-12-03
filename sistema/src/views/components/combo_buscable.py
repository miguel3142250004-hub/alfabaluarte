"""
Combo con búsqueda (ComboBuscable).

Problema que resuelve: con 100 pacientes o 50 profesionales, abrir un
combo de solo lectura y bajar con la rueda del ratón es muy lento. Este
combo deja ESCRIBIR: mientras el usuario teclea, aparece debajo una lista
con las opciones que coinciden (por folio, nombre o apellido, sin
importar mayúsculas ni acentos). Se elige con el ratón, o con las flechas
y Enter.

Hereda de ttk.Combobox, así que sigue teniendo la flecha para ver la
lista completa. Solo se SOBRESCRIBEN/agregan los comportamientos de
búsqueda; el resto lo hace el Combobox original.

Importante (MVC): este componente NO decide si el dato es válido. Solo
dice qué opción eligió el usuario (o None). Las reglas siguen en los
controladores.
"""

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from src.utils.texto import normalizar
from src.views.theme import COLORES, FUENTES


def filtrar_opciones(opciones, texto):
    """Devuelve las opciones que contienen TODAS las palabras escritas.

    Así "jes ram" encuentra "PAC-0001 · Jessica Cisley Ramírez", y
    "0001" encuentra al mismo paciente por su folio.
    """
    palabras = normalizar(texto).split()
    if not palabras:
        return list(opciones)
    return [
        opcion for opcion in opciones
        if all(palabra in normalizar(opcion) for palabra in palabras)
    ]


class ComboBuscable(ttk.Combobox):

    MAX_SUGERENCIAS = 8
    ANCHO_MAXIMO = 520  # píxeles

    # Teclas que no cambian el texto: no deben volver a filtrar.
    _TECLAS_IGNORADAS = {
        "Up", "Down", "Return", "KP_Enter", "Escape", "Tab", "Left", "Right",
        "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
        "Home", "End", "Caps_Lock",
    }

    def __init__(self, padre, opciones=(), textvariable=None, **kwargs):
        # Siempre "normal": el chiste es que se pueda escribir.
        kwargs.pop("state", None)
        kwargs.pop("values", None)
        super().__init__(
            padre, textvariable=textvariable, state="normal",
            values=list(opciones), **kwargs,
        )
        self._todas = list(opciones)
        self._ventana = None
        self._lista = None
        self._coincidencias = []

        # La flecha del combo siempre muestra la lista completa.
        self.configure(postcommand=self._restaurar_lista_completa)

        self.bind("<KeyRelease>", self._al_escribir, add="+")
        self.bind("<Down>", self._mover_abajo)
        self.bind("<Up>", self._mover_arriba)
        self.bind("<Return>", self._aceptar)
        self.bind("<KP_Enter>", self._aceptar)
        self.bind("<Escape>", lambda _e: self._cerrar_sugerencias())
        self.bind("<FocusOut>", self._al_perder_foco, add="+")
        cerrar = lambda _e: self._cerrar_sugerencias()  # noqa: E731
        self.bind("<<ComboboxSelected>>", cerrar, add="+")
        self.bind("<Destroy>", cerrar, add="+")

    # ---------------- API para las vistas ----------------

    def establecer_opciones(self, opciones):
        self._todas = list(opciones)
        self.configure(values=self._todas)

    def valor_seleccionado(self):
        """El texto elegido si es EXACTAMENTE una de las opciones; si no, None."""
        texto = self.get()
        return texto if texto in self._todas else None

    def limpiar(self):
        self.set("")
        self._cerrar_sugerencias()

    # ---------------- búsqueda mientras se escribe ----------------

    def _restaurar_lista_completa(self):
        self._cerrar_sugerencias()
        self.configure(values=self._todas)

    def _al_escribir(self, evento):
        if evento.keysym in self._TECLAS_IGNORADAS:
            return
        texto = self.get()
        if not texto.strip():
            self._cerrar_sugerencias()
            return
        self._coincidencias = filtrar_opciones(self._todas, texto)
        self._mostrar_sugerencias()

    def _mostrar_sugerencias(self):
        if self._ventana is None:
            self._ventana = tk.Toplevel(self)
            self._ventana.wm_overrideredirect(True)
            try:
                self._ventana.attributes("-topmost", True)
            except tk.TclError:
                pass
            self._lista = tk.Listbox(
                self._ventana, font=FUENTES["texto"], activestyle="none",
                bg=COLORES["blanco"], fg=COLORES["texto"],
                selectbackground=COLORES["turquesa_claro"],
                selectforeground=COLORES["texto"],
                highlightthickness=1, highlightbackground=COLORES["borde"],
                relief="flat", takefocus=0, exportselection=False,
            )
            self._lista.pack(fill="both", expand=True)
            self._lista.bind("<ButtonRelease-1>", self._clic_en_lista)

        self._lista.delete(0, tk.END)
        if self._coincidencias:
            for opcion in self._coincidencias:
                self._lista.insert(tk.END, opcion)
            self._lista.configure(fg=COLORES["texto"])
        else:
            self._lista.insert(tk.END, "Sin coincidencias")
            self._lista.configure(fg=COLORES["texto_secundario"])

        filas = max(1, min(len(self._coincidencias), self.MAX_SUGERENCIAS))
        self._lista.configure(height=filas)

        self.update_idletasks()
        # Si las opciones son más largas que el campo, la lista se ensancha
        # hacia la izquierda (para no salirse de la ventana por la derecha).
        fuente = tkfont.Font(font=self._lista.cget("font"))
        mas_larga = max((fuente.measure(o) for o in self._coincidencias), default=0)
        ancho = max(self.winfo_width(), min(mas_larga + 16, self.ANCHO_MAXIMO))
        x = self.winfo_rootx() + self.winfo_width() - ancho
        y = self.winfo_rooty() + self.winfo_height()
        alto = self._lista.winfo_reqheight()
        self._ventana.geometry(f"{ancho}x{alto}+{x}+{y}")
        self._ventana.deiconify()
        self._ventana.lift()

    def _cerrar_sugerencias(self):
        if self._ventana is not None:
            try:
                self._ventana.destroy()
            except tk.TclError:
                pass
        self._ventana = None
        self._lista = None

    def _sugerencias_visibles(self):
        return self._ventana is not None and bool(self._coincidencias)

    # ---------------- teclado y ratón ----------------

    def _mover_abajo(self, _evento):
        if not self._sugerencias_visibles():
            return None  # deja que el Combobox abra su lista normal
        self._mover_seleccion(+1)
        return "break"

    def _mover_arriba(self, _evento):
        if not self._sugerencias_visibles():
            return None
        self._mover_seleccion(-1)
        return "break"

    def _mover_seleccion(self, paso):
        actual = self._lista.curselection()
        ultimo = len(self._coincidencias) - 1
        if actual:
            indice = actual[0] + paso
        else:
            indice = 0 if paso > 0 else ultimo
        indice = max(0, min(indice, ultimo))
        self._lista.selection_clear(0, tk.END)
        self._lista.selection_set(indice)
        self._lista.see(indice)

    def _aceptar(self, _evento=None):
        if self._sugerencias_visibles():
            actual = self._lista.curselection()
            if actual:
                self._elegir(self._coincidencias[actual[0]])
                return "break"
        self._autocompletar_si_es_unica()
        self._cerrar_sugerencias()
        return "break"

    def _clic_en_lista(self, _evento):
        actual = self._lista.curselection()
        if actual and self._coincidencias:
            self._elegir(self._coincidencias[actual[0]])

    def _elegir(self, opcion):
        self.set(opcion)
        self.icursor(tk.END)
        self._cerrar_sugerencias()
        self.focus_set()
        self.event_generate("<<ComboboxSelected>>")

    def _autocompletar_si_es_unica(self):
        """Si lo escrito solo coincide con UNA opción, se completa sola."""
        if self.valor_seleccionado() is not None or not self.get().strip():
            return
        coincidencias = filtrar_opciones(self._todas, self.get())
        if len(coincidencias) == 1:
            self.set(coincidencias[0])

    def _al_perder_foco(self, _evento):
        # Se espera un instante: si el usuario dio clic en la lista,
        # primero se procesa ese clic y luego se cierra.
        self.after(150, self._cerrar_si_foco_fuera)

    def _cerrar_si_foco_fuera(self):
        try:
            enfocado = self.focus_get()
        except (KeyError, tk.TclError):
            enfocado = None
        if enfocado is self or (self._lista is not None and enfocado is self._lista):
            return
        self._autocompletar_si_es_unica()
        self._cerrar_sugerencias()
