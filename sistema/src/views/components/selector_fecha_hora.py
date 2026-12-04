"""
Ventanitas para elegir fecha (calendario) y hora (reloj) con el ratón.

Pedido de la clínica (3/12/2026): al agendar citas, que no haya que
escribir la fecha ni la hora a mano. Los campos siguen aceptando teclado;
estos selectores son una ayuda extra.

Solo dibujan y devuelven lo que el usuario eligió mediante `al_elegir`.
Las reglas (fecha válida, horario libre) siguen en el controlador.
"""

import calendar
import tkinter as tk
from datetime import date, datetime

from src.views.theme import COLORES, FUENTES

MESES = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
    "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)
DIAS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")

# Horario de la clínica para el reloj (de 07:00 a 21:45, cada 15 min).
HORAS = [f"{h:02d}" for h in range(7, 22)]
MINUTOS = ("00", "15", "30", "45")


def fecha_desde_texto(texto, por_defecto):
    """'21/11/2026' -> date; si no se puede leer, regresa `por_defecto`."""
    try:
        return datetime.strptime((texto or "").strip(), "%d/%m/%Y").date()
    except ValueError:
        return por_defecto


def _ventana(padre, titulo, ancla):
    ventana = tk.Toplevel(padre)
    ventana.title(titulo)
    ventana.configure(bg=COLORES["blanco"])
    ventana.transient(padre.winfo_toplevel())
    ventana.resizable(False, False)
    ventana.withdraw()  # se muestra ya colocada, ver _colocar()
    ventana.bind("<Escape>", lambda _e: ventana.destroy())
    return ventana


def _colocar(ventana, ancla):
    """Debajo del campo que la abrió, sin salirse de la pantalla."""
    ventana.update_idletasks()
    ancho, alto = ventana.winfo_reqwidth(), ventana.winfo_reqheight()
    pantalla_x, pantalla_y = ventana.winfo_screenwidth(), ventana.winfo_screenheight()
    x = ancla.winfo_rootx()
    y = ancla.winfo_rooty() + ancla.winfo_height() + 4
    x = max(0, min(x, pantalla_x - ancho - 8))
    if y + alto > pantalla_y - 40:  # no cabe abajo: se abre arriba del campo
        y = max(0, ancla.winfo_rooty() - alto - 4)
    ventana.geometry(f"+{x}+{y}")
    ventana.deiconify()
    ventana.grab_set()


def abrir_calendario(padre, ancla, fecha_inicial, al_elegir):
    """Calendario mensual. `al_elegir(date)` se llama con el día elegido."""
    hoy = date.today()
    ventana = _ventana(padre, "Elegir fecha", ancla)
    estado = {"anio": fecha_inicial.year, "mes": fecha_inicial.month}

    encabezado = tk.Frame(ventana, bg=COLORES["blanco"])
    encabezado.pack(fill="x", padx=10, pady=(10, 4))
    titulo = tk.Label(encabezado, bg=COLORES["blanco"], fg=COLORES["texto"],
                      font=FUENTES["subtitulo"], width=16)
    dias = tk.Frame(ventana, bg=COLORES["blanco"])
    dias.pack(padx=10, pady=(0, 10))

    def boton_nav(texto, paso):
        return tk.Button(encabezado, text=texto, width=3, relief="flat",
                         cursor="hand2", bg=COLORES["campo"],
                         command=lambda: mover(paso))

    def mover(paso):
        mes = estado["mes"] + paso
        estado["anio"] += (mes - 1) // 12
        estado["mes"] = (mes - 1) % 12 + 1
        dibujar()

    def elegir(dia):
        ventana.destroy()
        al_elegir(dia)

    def dibujar():
        for hijo in dias.winfo_children():
            hijo.destroy()
        anio, mes = estado["anio"], estado["mes"]
        titulo.configure(text=f"{MESES[mes - 1]} {anio}")
        for col, nombre in enumerate(DIAS):
            tk.Label(dias, text=nombre, width=4, bg=COLORES["blanco"],
                     fg=COLORES["texto_secundario"],
                     font=("Arial", 9, "bold")).grid(row=0, column=col)
        semanas = calendar.Calendar(firstweekday=0).monthdayscalendar(anio, mes)
        for fila, semana in enumerate(semanas, start=1):
            for col, dia in enumerate(semana):
                if dia == 0:
                    continue
                valor = date(anio, mes, dia)
                elegido = valor == fecha_inicial
                es_hoy = valor == hoy
                tk.Button(
                    dias, text=str(dia), width=4, relief="flat", cursor="hand2",
                    bg=COLORES["turquesa"] if elegido else (
                        COLORES["campo"] if es_hoy else COLORES["blanco"]),
                    fg=COLORES["blanco"] if elegido else COLORES["texto"],
                    font=("Arial", 9, "bold" if es_hoy else "normal"),
                    command=lambda v=valor: elegir(v),
                ).grid(row=fila, column=col, padx=1, pady=1)

    boton_nav("<", -1).grid(row=0, column=0)
    titulo.grid(row=0, column=1, padx=6)
    boton_nav(">", 1).grid(row=0, column=2)
    tk.Button(encabezado, text="Hoy", relief="flat", cursor="hand2",
              bg=COLORES["campo"], command=lambda: elegir(hoy)
              ).grid(row=0, column=3, padx=(8, 0))
    dibujar()
    _colocar(ventana, ancla)
    return ventana


def abrir_reloj(padre, ancla, hora_inicial, al_elegir):
    """Reloj de horas y minutos (cada 15 min). `al_elegir('09:30')`."""
    ventana = _ventana(padre, "Elegir hora", ancla)
    partes = (hora_inicial or "").split(":")
    hora = partes[0].zfill(2) if partes[0] else "09"
    minuto = partes[1] if len(partes) > 1 else "00"
    elegido = {"hora": hora if hora in HORAS else "09",
               "minuto": minuto if minuto in MINUTOS else "00"}

    tk.Label(ventana, text="Hora", bg=COLORES["blanco"], fg=COLORES["texto"],
             font=FUENTES["etiqueta"]
             ).grid(row=0, column=0, padx=10, pady=(10, 4), sticky="w")
    tk.Label(ventana, text="Minutos", bg=COLORES["blanco"],
             fg=COLORES["texto"], font=FUENTES["etiqueta"]
             ).grid(row=0, column=1, padx=10, pady=(10, 4), sticky="w")

    marco_horas = tk.Frame(ventana, bg=COLORES["blanco"])
    marco_horas.grid(row=1, column=0, padx=10, sticky="n")
    marco_min = tk.Frame(ventana, bg=COLORES["blanco"])
    marco_min.grid(row=1, column=1, padx=10, sticky="n")
    vista = tk.Label(ventana, bg=COLORES["blanco"], fg=COLORES["texto"],
                     font=FUENTES["tarjeta_titulo"])
    vista.grid(row=2, column=0, columnspan=2, pady=(8, 4))

    botones = {}

    def pintar():
        for (tipo, valor), boton in botones.items():
            activo = elegido[tipo] == valor
            boton.configure(
                bg=COLORES["turquesa"] if activo else COLORES["blanco"],
                fg=COLORES["blanco"] if activo else COLORES["texto"])
        vista.configure(text=f"{elegido['hora']}:{elegido['minuto']}")

    def marcar(tipo, valor):
        elegido[tipo] = valor
        pintar()

    for i, h in enumerate(HORAS):
        b = tk.Button(marco_horas, text=h, width=4, relief="flat",
                      cursor="hand2", command=lambda v=h: marcar("hora", v))
        b.grid(row=i // 3, column=i % 3, padx=1, pady=1)
        botones[("hora", h)] = b
    for i, m in enumerate(MINUTOS):
        b = tk.Button(marco_min, text=m, width=4, relief="flat",
                      cursor="hand2", command=lambda v=m: marcar("minuto", v))
        b.grid(row=i, column=0, padx=1, pady=1)
        botones[("minuto", m)] = b

    def aceptar():
        ventana.destroy()
        al_elegir(f"{elegido['hora']}:{elegido['minuto']}")

    tk.Button(ventana, text="Aceptar", command=aceptar, relief="flat",
              cursor="hand2", bg=COLORES["turquesa"], fg=COLORES["blanco"],
              font=FUENTES["boton"], padx=14, pady=4
              ).grid(row=3, column=0, columnspan=2, pady=(0, 10))
    pintar()
    _colocar(ventana, ancla)
    return ventana
