"""
Entradas que solo aceptan ciertos caracteres.

Evitan que alguien escriba letras o símbolos donde solo van números
(fecha, hora, consultorio). Si se teclea o se pega algo no permitido,
simplemente no entra y suena un aviso.

Herencia y polimorfismo:
    EntradaRestringida (base, hereda de tk.Entry)
      ├── EntradaFecha     -> solo dígitos y "/" (dd/mm/aaaa)
      ├── EntradaHora      -> solo dígitos y ":" (HH:MM)
      └── EntradaNumerica  -> solo dígitos, con un máximo de cifras

Cada hija SOBRESCRIBE `permite(texto)` (qué se deja escribir) y, si
aplica, `separador` / `posiciones_separador` (para poner la "/" o los ":"
automáticamente). La base usa esos métodos sin saber qué hija es.

Ojo (MVC): esto solo filtra el TECLADO. Que la fecha exista de verdad
(ej. 31/02) o que la hora sea válida lo sigue revisando el controlador.
"""

import tkinter as tk

from src.views.theme import COLORES, FUENTES

DIGITOS = "0123456789"


class EntradaRestringida(tk.Entry):

    separador = None              # carácter que se inserta solo ("/" o ":")
    posiciones_separador = ()     # longitudes del texto donde se inserta
    mensaje_rechazo = "Solo se permiten números en este campo."

    def __init__(self, padre, al_rechazar=None, **kwargs):
        self.al_rechazar = al_rechazar
        opciones = dict(
            font=FUENTES["texto"], bg=COLORES["campo"], relief="flat",
            highlightbackground=COLORES["borde_campo"],
            highlightcolor=COLORES["turquesa"], highlightthickness=1,
        )
        opciones.update(kwargs)
        super().__init__(padre, **opciones)
        # %P = cómo quedaría el texto si se acepta la tecla (o lo pegado).
        comando = (self.register(self._validar_tecla), "%P")
        self.configure(validate="key", validatecommand=comando)
        self.bind("<KeyRelease>", self._autoformato, add="+")

    def permite(self, texto):
        """Las hijas lo sobrescriben. La base acepta todo."""
        return True

    def reformatear(self, texto):
        """Las hijas lo sobrescriben: intenta acomodar el texto al formato
        (ej. '21112026' -> '21/11/2026'). None = no se puede."""
        return None

    def _validar_tecla(self, texto_propuesto):
        if self.permite(texto_propuesto):
            return True
        # Tecleo rápido o texto pegado sin separadores: se acomoda solo.
        corregido = self.reformatear(texto_propuesto)
        if corregido is not None and self.permite(corregido):
            self.after_idle(self._reemplazar_texto, corregido)
            return False
        # Si el separador ya se puso solo y el usuario lo teclea por
        # costumbre ("21/" + "/"), se ignora sin sonar.
        if not (self.separador and texto_propuesto.endswith(self.separador * 2)):
            self.bell()
            if self.al_rechazar is not None:
                self.al_rechazar(self.mensaje_rechazo)
        return False

    def _reemplazar_texto(self, texto):
        self.delete(0, tk.END)
        self.insert(0, texto)
        self.icursor(tk.END)

    def _autoformato(self, evento):
        """Al escribir '21' en una fecha se agrega la '/' sola: '21/'."""
        if self.separador is None or evento.char not in DIGITOS or not evento.char:
            return
        texto = self.get()
        if int(self.index(tk.INSERT)) != len(texto):
            return  # el usuario está editando en medio; no estorbar
        if len(texto) in self.posiciones_separador:
            self.insert(tk.END, self.separador)


class EntradaFecha(EntradaRestringida):
    """dd/mm/aaaa: máximo 10 caracteres, solo dígitos y dos '/'."""

    separador = "/"
    posiciones_separador = (2, 5)
    mensaje_rechazo = "Solo se permiten números en formato dd/mm/aaaa."

    def permite(self, texto):
        return es_fecha_parcial(texto)

    def reformatear(self, texto):
        return acomodar_por_partes(texto, "/", (2, 2, 4))


class EntradaHora(EntradaRestringida):
    """HH:MM (24 h): máximo 5 caracteres, solo dígitos y un ':'."""

    separador = ":"
    posiciones_separador = (2,)
    mensaje_rechazo = "Solo se permiten números en formato HH:MM."

    def permite(self, texto):
        return es_hora_parcial(texto)

    def reformatear(self, texto):
        return acomodar_por_partes(texto, ":", (2, 2))


class EntradaNumerica(EntradaRestringida):
    """Solo dígitos, hasta `max_digitos` cifras (ej. número de consultorio)."""

    mensaje_rechazo = "Solo se permiten números en este campo."

    def __init__(self, padre, max_digitos=2, **kwargs):
        self.max_digitos = max_digitos
        super().__init__(padre, **kwargs)

    def permite(self, texto):
        return es_numero_parcial(texto, self.max_digitos)


class EntradaConsultorio(EntradaRestringida):
    """Nombre de consultorio: letras, números, espacios y . - # / (máx. 40).

    Ej. 'Psicoterapia A', 'Cubículo 3' o solo '2'.
    """

    mensaje_rechazo = "Solo letras, números, espacios y . - # / (máx. 40)."

    def permite(self, texto):
        return es_consultorio_parcial(texto)


# ------- reglas de teclado (funciones sueltas para poder probarlas) -------

LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÁÉÍÓÚÜÑáéíóúüñ"
CARACTERES_CONSULTORIO = LETRAS + DIGITOS + " .#/-"


def es_consultorio_parcial(texto):
    return len(texto) <= 40 and all(c in CARACTERES_CONSULTORIO for c in texto)


def es_fecha_parcial(texto):
    if len(texto) > 10 or texto.count("/") > 2 or "//" in texto \
            or texto.startswith("/"):
        return False
    if any(c not in DIGITOS + "/" for c in texto):
        return False
    # Cada parte no puede pasarse de largo: dd / mm / aaaa
    partes = texto.split("/")
    limites = (2, 2, 4)
    return all(len(parte) <= limite for parte, limite in zip(partes, limites))


def es_hora_parcial(texto):
    if len(texto) > 5 or texto.count(":") > 1 or texto.startswith(":"):
        return False
    if any(c not in DIGITOS + ":" for c in texto):
        return False
    return all(len(parte) <= 2 for parte in texto.split(":"))


def acomodar_por_partes(texto, separador, limites):
    """'21112026' -> '21/11/2026'; '0930' -> '09:30'.

    Solo funciona si lo escrito son puros dígitos (con o sin separadores).
    Si hay letras, símbolos o demasiados dígitos devuelve None.
    """
    digitos = texto.replace(separador, "")
    if not digitos or len(digitos) > sum(limites):
        return None
    if any(c not in DIGITOS for c in digitos):
        return None
    partes, inicio = [], 0
    for limite in limites:
        if inicio >= len(digitos):
            break
        partes.append(digitos[inicio:inicio + limite])
        inicio += limite
    return separador.join(partes)


def es_numero_parcial(texto, max_digitos):
    return len(texto) <= max_digitos and all(c in DIGITOS for c in texto)
