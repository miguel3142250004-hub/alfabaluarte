import tkinter as tk


def calcular_inicio_palabra_anterior(texto, posicion):
    posicion = max(0, min(posicion, len(texto)))
    if posicion == 0:
        return 0

    indice = posicion
    while indice > 0 and texto[indice - 1].isspace():
        indice -= 1
    while indice > 0 and not texto[indice - 1].isspace():
        indice -= 1
    return indice


def borrar_palabra_anterior(evento):
    entrada = evento.widget

    if entrada.selection_present():
        entrada.delete(tk.SEL_FIRST, tk.SEL_LAST)
        return "break"

    texto = entrada.get()
    posicion = int(entrada.index(tk.INSERT))
    inicio = calcular_inicio_palabra_anterior(texto, posicion)
    if inicio == posicion:
        return "break"

    entrada.delete(inicio, posicion)
    return "break"


def habilitar_borrar_por_palabra(entrada):
    entrada.bind("<Control-BackSpace>", borrar_palabra_anterior)
    entrada.bind("<Control-Key-BackSpace>", borrar_palabra_anterior)
