import tkinter as tk
from pathlib import Path

from src.exceptions.errores import CampoVacio, ErorDeAplicacion
from src.config.base_datos import ErrorConexionBaseDatos
from src.views.theme import COLORES, FUENTES, configurar_estilos
from src.views.components.boton import Boton
from src.views.components.entrada_texto import habilitar_borrar_por_palabra

class VentanaLogin(tk.Tk):

    ANCHO = 960
    ALTO = 580

    def __init__(self, controlador_acceso):
        super().__init__()

        self.controlador = controlador_acceso

        self.usuario_autenticado = None

        self.title("Clínica Alfa Baluarte | Iniciar Sesión")

        self.resizable(False, False)
        self.configure ( bg=COLORES["blanco"])
        configurar_estilos(self)
        self._centrar_ventana()


        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._construir_panel_izquierdo()
        self._construir_formulario()

        self.entrada_usuario.focus_set()

    def _centrar_ventana(self):
            x = (self.winfo_screenwidth() - self.ANCHO) // 2
            y = (self.winfo_screenheight() - self.ALTO) // 2

            self.geometry(f"{self.ANCHO}x{self.ALTO}+{x}+{max(y, 0)}")

    def _construir_panel_izquierdo(self):
            panel = tk.Frame(self, bg=COLORES["navy"], width=370)
            panel.grid(row = 0, column=0, sticky="nsw")

            panel.pack_propagate(False)

            ruta_logo = Path(__file__).resolve().parents[1] / "assets" / "logo.png"
            try:

                self.logo_imagen = tk.PhotoImage(file=str(ruta_logo))
                factor = max(1, (self.logo_imagen.width() + 109) // 110)
                if factor > 1:
                    self.logo_imagen = self.logo_imagen.subsample(factor, factor)
                tk.Label(panel, image=self.logo_imagen, bg=COLORES["navy"], bd= 0).pack(
                    anchor="w", padx=44, pady=(52, 22)
                )
            except (FileNotFoundError, tk.TclError):
                tk.Frame(panel, bg=COLORES["navy"], height=60).pack()


            tk.Label(
                 panel, text="ALFA BALUARTE",
                 bg = COLORES["navy"], fg="white",
                 font=("Arial", 20, "bold"), anchor="w",

            ).pack(fill="x", padx=44)

            tk.Label(
            panel,
            text="Administra pacientes, personal y citas de la clínica Alfa Baluarte :D.",
            bg=COLORES["navy"], fg="#C0CCDA",
            font=("Arial", 11), anchor="w", justify="left", wraplength=280,
            ).pack(fill="x", padx=44)

            tk.Label(
            panel, text="Prototipo académico  ·  PostgreSQL",
            bg=COLORES["navy"], fg="#8497AE",
            font=("Arial", 9), anchor="w",
            ).pack(side="bottom", fill="x", padx=44, pady=30)

    def _construir_formulario(self):
        lado = tk.Frame(self, bg=COLORES["blanco"])
        lado.grid(row = 0, column = 1, sticky="nsew")
        lado.grid_columnconfigure(0, weight=1)
        lado.grid_rowconfigure(0, weight=1)

        self.formulario = tk.Frame(lado, bg=COLORES["blanco"])
        self.formulario.grid(row = 0, column=0, sticky="ew", padx=60)
        self.formulario.grid_columnconfigure(0, weight=1)

        tk.Label(
            self.formulario, text="Iniciar sesión",
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["titulo"], anchor="w",
            ).grid(row=0, column=0, sticky="w")

        tk.Label(
            self.formulario,
            text="Ingresa con el usuario y la contraseña que te asignó administración.",
            bg=COLORES["blanco"], fg=COLORES["texto_secundario"],
            font=FUENTES["subtitulo"], anchor="w",
            ).grid(row=1, column=0, sticky="w", pady=(6, 18))

        self._construir_aviso_error()

        self.marco_usuario, self.entrada_usuario = self._crear_campo("Usuario *", 3, False)
        self.marco_clave, self.entrada_clave = self._crear_campo("Contraseña *", 5, True)

        self.boton_mostrar = tk.Button(
             self.marco_clave, text="Mostrar", command=self._alternar_clave,
             bg=COLORES["campo"], fg=COLORES["texto_secundario"],
             activebackground=COLORES["campo"], activeforeground=COLORES["texto"],
             font=("Arial", 9, "bold"), bd = 0, relief="flat",
             cursor = "hand2", highlightthickness=0, padx=12,
        )

        self.boton_mostrar.pack(side="right")

        Boton(self.formulario, "Iniciar sesión", self._intentar_login).grid(
             row = 7, column = 0, sticky="ew", pady=(22, 0)

        )

        tk.Label(
            self.formulario,
            text="¿Olvidaste tu contraseña? Solicita a administración que la restablezca.",
            bg=COLORES["blanco"], fg=COLORES["texto_secundario"],
            font=("Arial", 9), anchor="w",
        ).grid(row=8, column=0, sticky="w", pady=(16, 0))

        self.bind("<Return>", lambda evento: self._intentar_login())
        self.entrada_usuario.bind("<Key>", self._al_escribir)
        self.entrada_clave.bind("<Key>", self._al_escribir)


    def _construir_aviso_error(self):
         self.aviso = tk.Frame(self.formulario, bg="#FDF0F0")
         self.aviso.grid(row=2, column=0, sticky="ew", pady=(0, 6))

         tk.Frame(self.aviso, bg=COLORES["rojo"], width=4).pack(side="left", fill="y")

         textos = tk.Frame(self.aviso, bg="#FDF0F0")
         textos.pack(side="left", fill="x", expand=True, padx=14, pady=10)

         self.aviso_titulo = tk.Label(
              textos, bg="#FDF0F0", fg="#8E2B2B",
              font=("Arial", 10, "bold"), anchor="w",
         )
         self.aviso_titulo.pack(fill="x")

         self.aviso_mensaje = tk.Label(
            textos, bg="#FDF0F0", fg="#8E2B2B",
            font=("Arial", 10), anchor="w", justify="left", wraplength=400,
        )
         self.aviso_mensaje.pack(fill="x")

         self.aviso.grid_remove()

    def _crear_campo(self, etiqueta, fila_etiqueta, es_clave):
        tk.Label(
            self.formulario, text=etiqueta,
            bg=COLORES["blanco"], fg=COLORES["texto"],
            font=FUENTES["etiqueta"], anchor="w",
        ).grid(row=fila_etiqueta, column=0, sticky="w", pady=(12, 5))


        marco = tk.Frame(
             self.formulario, bg=COLORES["campo"],
             highlightthickness=1, highlightbackground=COLORES["borde_campo"],
        )
        marco.grid(row=fila_etiqueta + 1, column=0, sticky="ew")

        entrada = tk.Entry(
            marco, font=("Arial", 11), bd=0, relief="flat",
            bg=COLORES["campo"], fg=COLORES["texto"],
            insertbackground=COLORES["texto"],
            show="•" if es_clave else "",
        )
        entrada.pack(side="left", fill="x", expand=True, ipady=9, padx=(12, 0))
        habilitar_borrar_por_palabra(entrada)


        entrada.bind("<FocusIn>", lambda evento: marco.configure(highlightbackground=COLORES["turquesa"]))
        entrada.bind("<FocusOut>", lambda evento: marco.configure(highlightbackground=COLORES["borde_campo"]))
        return marco, entrada


    def _alternar_clave(self):
         if self.entrada_clave.cget("show") == "":
              self.entrada_clave.configure(show="•")
              self.boton_mostrar.configure(text="Mostrar")
         else:
              self.entrada_clave.configure(show="")
              self.boton_mostrar.configure(text="Ocultar")

    def _al_escribir(self, evento):
         if evento.keysym not in ("Return", "KP_Enter"):
              self._limpiar_error()


    def _mostrar_error(self, titulo, mensaje, marco_con_error):
         self.aviso_titulo.configure(text = titulo)
         self.aviso_mensaje.configure(text = mensaje)
         self.aviso.grid()
         self._limpiar_bordes()

         marco_con_error.configure(highlightbackground=COLORES["rojo"], bg="#FBF3F3")


    def _limpiar_error(self):
         self.aviso.grid_remove()
         self._limpiar_bordes()

    def _limpiar_bordes(self):
         for marco in (self.marco_usuario, self.marco_clave):
              marco.configure(highlightbackground=COLORES["borde_campo"], bg=COLORES["campo"])


    def _intentar_login(self):

         try:

            usuario = self.controlador.iniciar_sesion(
                 self.entrada_usuario.get(), self.entrada_clave.get()
            )

         except CampoVacio as error:
              marco = self.marco_usuario if error.campo == "Usuario" else self.marco_clave
              self._mostrar_error("Falta información en los campos.", str(error), marco)
              return
         except ErrorConexionBaseDatos as error:
              self._mostrar_error("No hay conexión con la base de datos.", str(error), self.marco_clave)
              return
         except ErorDeAplicacion as error:
              self._mostrar_error("No se pudo iniciar sesión.", str(error), self.marco_clave)
              return
         except Exception:
              self._mostrar_error(
                   "Ocurrió un problema.", "No se pudo validar tu acceso. Inténtalo de nuevo.", self.marco_clave
              )
              return

         self.usuario_autenticado = usuario
         self.destroy()