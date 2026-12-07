"""Exportación de tablas a CSV, TXT y PDF sin dependencias externas.

Todas las funciones reciben la misma información para que las vistas puedan
exportar exactamente lo que muestran en pantalla:

- ``titulo``: nombre del módulo o reporte.
- ``subtitulo_filtros``: descripción de los filtros activos.
- ``encabezados``: lista con los títulos de las columnas.
- ``filas``: secuencia de filas; cada fila es una secuencia de valores.
- ``ruta_destino``: archivo que se va a generar.

El PDF se construye a mano con la estructura PDF 1.4 y las fuentes estándar
``Helvetica``, ``Helvetica-Bold`` y ``Courier``. No se usa ninguna librería
externa para que el sistema funcione igual en Windows y Fedora.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
import textwrap


ENCABEZADO_CLINICA = "CLÍNICA ALFA BALUARTE"

_PDF_ANCHO = 842.0
_PDF_ALTO = 595.0
_PDF_MARGEN = 40.0
_PDF_COLOR_TEXTO = (0.09, 0.16, 0.29)
_PDF_COLOR_GRIS = (0.39, 0.50, 0.58)
_PDF_COLOR_LINEA = (0.75, 0.79, 0.84)
_PDF_COLOR_FILA = (0.965, 0.976, 0.986)
_PDF_COLOR_ENCABEZADO = (0.93, 0.95, 0.97)


def _texto(valor):
    if valor is None:
        return ""
    return str(valor)


def _normalizar_filas(filas, total_columnas):
    normalizadas = []
    for fila in filas:
        valores = [_texto(valor) for valor in fila]
        if len(valores) < total_columnas:
            valores.extend([""] * (total_columnas - len(valores)))
        normalizadas.append(valores[:total_columnas])
    return normalizadas


def _preparar_destino(ruta_destino):
    destino = Path(ruta_destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    return destino


def exportar_csv(titulo, subtitulo_filtros, encabezados, filas, ruta_destino):
    """Genera un CSV compatible con Excel (UTF-8 con BOM)."""

    destino = _preparar_destino(ruta_destino)
    encabezados = [_texto(encabezado) for encabezado in encabezados]
    filas = _normalizar_filas(filas, len(encabezados))

    with destino.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow([_texto(titulo)])
        if subtitulo_filtros:
            escritor.writerow([_texto(subtitulo_filtros)])
        escritor.writerow([])
        escritor.writerow(encabezados)
        escritor.writerows(filas)

    return str(destino)


def exportar_txt(titulo, subtitulo_filtros, encabezados, filas, ruta_destino):
    """Genera un reporte de texto alineado y legible."""

    destino = _preparar_destino(ruta_destino)
    encabezados = [_texto(encabezado) for encabezado in encabezados]
    filas = _normalizar_filas(filas, len(encabezados))
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")

    anchos = [len(encabezado) for encabezado in encabezados]
    for fila in filas:
        for indice, valor in enumerate(fila):
            anchos[indice] = max(anchos[indice], len(valor))

    linea_encabezados = " | ".join(
        encabezado.ljust(anchos[indice])
        for indice, encabezado in enumerate(encabezados)
    )
    separador = "-+-".join("-" * ancho for ancho in anchos)

    lineas = [
        ENCABEZADO_CLINICA,
        "=" * max(len(ENCABEZADO_CLINICA), len(linea_encabezados)),
        _texto(titulo),
        f"Generado: {generado}",
        f"Filtros: {_texto(subtitulo_filtros) or 'Sin filtros'}",
        "",
        linea_encabezados,
        separador,
    ]
    for fila in filas:
        lineas.append(
            " | ".join(
                valor.ljust(anchos[indice])
                for indice, valor in enumerate(fila)
            )
        )
    lineas.extend(["", f"Total de registros: {len(filas)}"])

    with destino.open("w", encoding="utf-8", newline="\n") as archivo:
        archivo.write("\n".join(lineas) + "\n")

    return str(destino)


def _pdf_escapar(texto):
    texto = _texto(texto).replace("\r", " ").replace("\n", " ")
    texto = texto.encode("latin-1", errors="replace").decode("latin-1")
    return (
        texto.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def _pdf_texto(x, y, texto, fuente="F1", tam=10, color=_PDF_COLOR_TEXTO):
    rojo, verde, azul = color
    return (
        f"BT /{fuente} {tam} Tf "
        f"{rojo:.3f} {verde:.3f} {azul:.3f} rg "
        f"1 0 0 1 {x:.2f} {y:.2f} Tm "
        f"({_pdf_escapar(texto)}) Tj ET\n"
    )


def _pdf_linea(x1, y1, x2, y2, grosor=0.5, color=_PDF_COLOR_LINEA):
    rojo, verde, azul = color
    return (
        f"{grosor:.2f} w {rojo:.3f} {verde:.3f} {azul:.3f} RG "
        f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S\n"
    )


def _pdf_rectangulo(x, y, ancho, alto, color):
    rojo, verde, azul = color
    return f"{rojo:.3f} {verde:.3f} {azul:.3f} rg {x:.2f} {y:.2f} {ancho:.2f} {alto:.2f} re f\n"


def _envolver(texto, ancho, tam=8.0, factor=0.6, max_lineas=16):
    caracteres = max(1, int((ancho - 7) / (tam * factor)))
    lineas = textwrap.wrap(
        _texto(texto),
        width=caracteres,
        break_long_words=True,
        break_on_hyphens=False,
    ) or [""]
    if len(lineas) > max_lineas:
        lineas = lineas[:max_lineas]
        recorte = max(1, caracteres - 3)
        lineas[-1] = lineas[-1][:recorte] + "..."
    return lineas


def _calcular_anchos(encabezados, filas, disponible):
    if not encabezados:
        return []

    pesos = []
    for indice, encabezado in enumerate(encabezados):
        largo = len(_texto(encabezado))
        for fila in filas:
            largo = max(largo, len(fila[indice]))
        pesos.append(max(4, min(48, largo)))

    total = float(sum(pesos)) or 1.0
    anchos = [disponible * peso / total for peso in pesos]

    # Evitar columnas demasiado estrechas y repartir el espacio restante.
    minimo = 27.0
    if sum(anchos) < disponible:
        sobrante = disponible - sum(anchos)
        for indice in range(len(anchos)):
            anchos[indice] += sobrante / len(anchos)
    while sum(anchos) > disponible:
        exceso = sum(anchos) - disponible
        ajustables = [
            indice for indice, ancho in enumerate(anchos) if ancho > minimo
        ]
        reducible = sum(anchos[indice] - minimo for indice in ajustables)
        if not ajustables or reducible <= 0:
            break
        for indice in ajustables:
            anchos[indice] -= exceso * (anchos[indice] - minimo) / reducible

    return anchos


class _PaginaPDF:
    def __init__(self):
        self.operaciones = []
        self.y = _PDF_ALTO - _PDF_MARGEN

    def texto(self, x, y, texto, fuente="F1", tam=10, color=_PDF_COLOR_TEXTO):
        self.operaciones.append(_pdf_texto(x, y, texto, fuente, tam, color))

    def linea(self, x1, y1, x2, y2, grosor=0.5, color=_PDF_COLOR_LINEA):
        self.operaciones.append(_pdf_linea(x1, y1, x2, y2, grosor, color))

    def rectangulo(self, x, y, ancho, alto, color):
        self.operaciones.append(_pdf_rectangulo(x, y, ancho, alto, color))

    def contenido(self):
        return "".join(self.operaciones).encode("latin-1", errors="replace")


def _dibujar_cabecera(pagina, titulo, subtitulo_filtros, generado):
    pagina.texto(
        _PDF_MARGEN,
        _PDF_ALTO - 42,
        "Clínica Alfa Baluarte",
        "F2",
        17,
        _PDF_COLOR_TEXTO,
    )
    pagina.texto(
        _PDF_MARGEN,
        _PDF_ALTO - 62,
        _texto(titulo),
        "F2",
        11,
        _PDF_COLOR_TEXTO,
    )
    pagina.texto(
        _PDF_MARGEN,
        _PDF_ALTO - 77,
        f"Generado: {generado}",
        "F1",
        8.5,
        _PDF_COLOR_GRIS,
    )
    pagina.texto(
        _PDF_MARGEN,
        _PDF_ALTO - 90,
        f"Filtros: {_texto(subtitulo_filtros) or 'Sin filtros'}",
        "F1",
        8.5,
        _PDF_COLOR_GRIS,
    )
    pagina.linea(
        _PDF_MARGEN,
        _PDF_ALTO - 99,
        _PDF_ANCHO - _PDF_MARGEN,
        _PDF_ALTO - 99,
        0.8,
        _PDF_COLOR_GRIS,
    )
    pagina.y = _PDF_ALTO - 113


def _dibujar_encabezado_tabla(pagina, encabezados, anchos):
    if not encabezados:
        return

    envueltos = [
        _envolver(encabezado, ancho, 7.5, 0.55, max_lineas=2)
        for encabezado, ancho in zip(encabezados, anchos)
    ]
    lineas = max(len(celdas) for celdas in envueltos)
    alto = lineas * 9.5 + 6
    ancho_total = sum(anchos)

    pagina.rectangulo(
        _PDF_MARGEN,
        pagina.y - alto,
        ancho_total,
        alto,
        _PDF_COLOR_ENCABEZADO,
    )
    x = _PDF_MARGEN
    for celdas, ancho in zip(envueltos, anchos):
        for indice, linea in enumerate(celdas):
            pagina.texto(
                x + 3,
                pagina.y - 10 - indice * 9.5,
                linea,
                "F2",
                7.5,
                _PDF_COLOR_TEXTO,
            )
        x += ancho
    pagina.y -= alto
    pagina.linea(
        _PDF_MARGEN,
        pagina.y,
        _PDF_MARGEN + ancho_total,
        pagina.y,
        0.5,
        _PDF_COLOR_LINEA,
    )


def _dibujar_pie(pagina, numero, total):
    pagina.linea(
        _PDF_MARGEN,
        31,
        _PDF_ANCHO - _PDF_MARGEN,
        31,
        0.4,
        _PDF_COLOR_LINEA,
    )
    pagina.texto(
        _PDF_MARGEN,
        19,
        "Clínica Alfa Baluarte",
        "F1",
        7,
        _PDF_COLOR_GRIS,
    )
    pagina.texto(
        _PDF_ANCHO - _PDF_MARGEN - 64,
        19,
        f"Página {numero} de {total}",
        "F1",
        7,
        _PDF_COLOR_GRIS,
    )


def _construir_pdf(contenidos):
    cantidad = len(contenidos)
    ids_paginas = [6 + 2 * indice for indice in range(cantidad)]
    ids_contenidos = [7 + 2 * indice for indice in range(cantidad)]

    objetos = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: (
            f"<< /Type /Pages /Kids ["
            f"{' '.join(f'{identificador} 0 R' for identificador in ids_paginas)}"
            f"] /Count {cantidad} >>"
        ).encode("latin-1"),
        3: (
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
            b"/Encoding /WinAnsiEncoding >>"
        ),
        4: (
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
            b"/Encoding /WinAnsiEncoding >>"
        ),
        5: (
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier "
            b"/Encoding /WinAnsiEncoding >>"
        ),
    }

    for indice, contenido in enumerate(contenidos):
        id_pagina = ids_paginas[indice]
        id_contenido = ids_contenidos[indice]
        objetos[id_pagina] = (
            f"<< /Type /Page /Parent 2 0 R "
            f"/MediaBox [0 0 {_PDF_ANCHO:.0f} {_PDF_ALTO:.0f}] "
            f"/Resources << /ProcSet [/PDF /Text] "
            f"/Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
            f"/Contents {id_contenido} 0 R >>"
        ).encode("latin-1")
        objetos[id_contenido] = (
            f"<< /Length {len(contenido)} >>\nstream\n".encode("latin-1")
            + contenido
            + b"\nendstream"
        )

    maximo = max(objetos)
    salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posiciones = {}
    for numero in range(1, maximo + 1):
        posiciones[numero] = len(salida)
        salida.extend(f"{numero} 0 obj\n".encode("latin-1"))
        salida.extend(objetos[numero])
        salida.extend(b"\nendobj\n")

    inicio_xref = len(salida)
    salida.extend(f"xref\n0 {maximo + 1}\n".encode("latin-1"))
    salida.extend(b"0000000000 65535 f \n")
    for numero in range(1, maximo + 1):
        salida.extend(f"{posiciones[numero]:010d} 00000 n \n".encode("latin-1"))
    salida.extend(
        (
            f"trailer\n<< /Size {maximo + 1} /Root 1 0 R >>\n"
            f"startxref\n{inicio_xref}\n%%EOF\n"
        ).encode("latin-1")
    )
    return bytes(salida)


def _envolver_completo(texto, ancho, tam=8.5, factor=0.55):
    """Ajusta un texto a varias líneas sin recortarlo nunca.

    Cada párrafo se envuelve por separado con ``textwrap`` y las líneas en
    blanco se conservan, así una nota larga se reparte en el PDF sin perder
    ni una palabra.
    """

    caracteres = max(1, int((ancho - 7) / (tam * factor)))
    lineas = []
    for parrafo in _texto(texto).splitlines() or [""]:
        if not parrafo.strip():
            lineas.append("")
            continue
        lineas.extend(
            textwrap.wrap(
                parrafo,
                width=caracteres,
                break_long_words=True,
                break_on_hyphens=False,
            )
        )
    return lineas or [""]


def _campo(datos, claves, predeterminado=""):
    for clave in claves:
        if clave in datos:
            valor = _texto(datos[clave]).strip()
            if valor:
                return valor
    return predeterminado


_CAMPOS_PACIENTE = (
    ("Folio", ("Folio", "folio")),
    ("Nombre completo", ("Nombre completo", "nombre_completo", "nombre")),
    ("Sexo", ("Sexo", "sexo_texto", "sexo")),
    (
        "Fecha de nacimiento",
        ("Fecha de nacimiento", "fecha_nacimiento_texto", "fecha_nacimiento"),
    ),
    ("Edad", ("Edad", "edad")),
    ("Teléfono", ("Teléfono", "telefono")),
    ("Correo", ("Correo", "correo")),
    ("Estatus", ("Estatus", "estatus")),
)


def _datos_paciente_ordenados(datos):
    """Pares etiqueta/valor, incluyendo datos adicionales del diccionario."""

    usadas = set()
    pares = []
    for etiqueta, claves in _CAMPOS_PACIENTE:
        valor = _campo(datos, claves)
        usadas.update(claves)
        if valor:
            pares.append((etiqueta, valor))

    for clave, valor in datos.items():
        if clave in usadas or str(clave).startswith("_"):
            continue
        texto = _texto(valor).strip()
        if texto:
            pares.append((str(clave).replace("_", " ").capitalize(), texto))
    return pares


def _resumen_por_estado(registros):
    resumen = {}
    for registro in registros:
        estado = _campo(registro, ("estado", "Estado"), "Sin estado")
        clave = estado.casefold()
        if clave not in resumen:
            resumen[clave] = [estado, 0]
        resumen[clave][1] += 1
    return resumen


def _dibujar_cabecera_expediente(pagina, datos, generado):
    nombre = _campo(
        datos,
        ("Nombre completo", "nombre_completo", "nombre"),
        "Paciente",
    )
    folio = _campo(datos, ("Folio", "folio"))

    pagina.texto(
        _PDF_MARGEN,
        _PDF_ALTO - 38,
        ENCABEZADO_CLINICA,
        "F2",
        15,
        _PDF_COLOR_TEXTO,
    )
    pagina.texto(
        _PDF_MARGEN,
        _PDF_ALTO - 55,
        "Expediente Clínico Individual",
        "F2",
        10.5,
        _PDF_COLOR_TEXTO,
    )
    linea_paciente = nombre
    if folio:
        linea_paciente += f"  ·  Folio: {folio}"
    pagina.texto(
        _PDF_MARGEN,
        _PDF_ALTO - 70,
        linea_paciente,
        "F1",
        9,
        _PDF_COLOR_TEXTO,
    )
    pagina.texto(
        _PDF_ANCHO - _PDF_MARGEN - 110,
        _PDF_ALTO - 38,
        f"Generado: {generado}",
        "F1",
        7.5,
        _PDF_COLOR_GRIS,
    )
    pagina.linea(
        _PDF_MARGEN,
        _PDF_ALTO - 79,
        _PDF_ANCHO - _PDF_MARGEN,
        _PDF_ALTO - 79,
        0.7,
        _PDF_COLOR_GRIS,
    )
    pagina.y = _PDF_ALTO - 92


def _dibujar_pie_expediente(pagina, numero, total):
    pagina.linea(
        _PDF_MARGEN,
        34,
        _PDF_ANCHO - _PDF_MARGEN,
        34,
        0.4,
        _PDF_COLOR_LINEA,
    )
    pagina.texto(
        _PDF_MARGEN,
        22,
        "Documento confidencial de uso clínico. La información contenida "
        "está protegida y solo debe ser consultada por personal autorizado.",
        "F1",
        6.5,
        _PDF_COLOR_GRIS,
    )
    pagina.texto(
        _PDF_ANCHO - _PDF_MARGEN - 66,
        22,
        f"Página {numero} de {total}",
        "F1",
        7,
        _PDF_COLOR_GRIS,
    )


class _DocumentoExpediente:
    """Flujo de páginas del expediente, con saltos automáticos."""

    def __init__(self, datos, generado):
        self.datos = datos
        self.generado = generado
        self.paginas = []
        self.pagina = None
        self._nueva_pagina()

    def _nueva_pagina(self):
        pagina = _PaginaPDF()
        _dibujar_cabecera_expediente(pagina, self.datos, self.generado)
        self.paginas.append(pagina)
        self.pagina = pagina

    def asegurar(self, alto):
        if self.pagina.y - alto < _PDF_MARGEN + 22:
            self._nueva_pagina()

    def texto(
        self,
        texto,
        x=_PDF_MARGEN,
        fuente="F1",
        tam=9,
        color=_PDF_COLOR_TEXTO,
        alto=None,
    ):
        alto = tam + 3 if alto is None else alto
        self.asegurar(alto)
        self.pagina.texto(x, self.pagina.y, texto, fuente, tam, color)
        self.pagina.y -= alto

    def seccion(self, titulo):
        self.asegurar(36)
        self.texto(titulo, fuente="F2", tam=10, alto=14)
        self.pagina.linea(
            _PDF_MARGEN,
            self.pagina.y,
            _PDF_ANCHO - _PDF_MARGEN,
            self.pagina.y,
            0.5,
            _PDF_COLOR_LINEA,
        )
        self.pagina.y -= 10


def _dibujar_datos_paciente(documento, datos):
    documento.seccion("Datos del Paciente")
    ancho_valor = _PDF_ANCHO - 2 * _PDF_MARGEN - 125
    for etiqueta, valor in _datos_paciente_ordenados(datos):
        lineas = _envolver_completo(valor, ancho_valor, 9, 0.55)
        documento.asegurar(13)
        documento.pagina.texto(
            _PDF_MARGEN,
            documento.pagina.y,
            f"{etiqueta}:",
            "F2",
            8.5,
            _PDF_COLOR_TEXTO,
        )
        for indice, linea in enumerate(lineas):
            documento.texto(
                linea,
                x=_PDF_MARGEN + 120,
                tam=9,
                alto=13 if indice == 0 else 12,
            )


def _dibujar_resumen(documento, registros):
    documento.seccion("Resumen de Atención")
    total = len(registros)
    documento.texto(
        f"Total de registros: {total}",
        tam=9,
        alto=13,
    )
    resumen = _resumen_por_estado(registros)
    if not resumen:
        documento.texto("Sin registros de atención.", tam=9, alto=13)
        return
    documento.texto("Desglose por estado:", fuente="F2", tam=9, alto=13)
    for etiqueta, cantidad in resumen.values():
        documento.texto(
            f"  - {etiqueta}: {cantidad}",
            tam=9,
            alto=12,
        )


def _dibujar_historial(documento, registros):
    documento.seccion(
        "Historial Cronológico de Consultas y Notas Clínicas"
    )
    if not registros:
        documento.texto(
            "Sin consultas ni notas clínicas registradas para este paciente.",
            tam=9,
            alto=13,
        )
        return

    ancho = _PDF_ANCHO - 2 * _PDF_MARGEN
    for indice, registro in enumerate(registros, start=1):
        documento.asegurar(60)
        fecha = _campo(
            registro, ("fecha_hora", "Fecha y hora", "fecha"), "Sin fecha"
        )
        especialista = _campo(
            registro,
            ("especialista", "Especialista", "profesional", "personal"),
            "Sin dato",
        )
        servicio = _campo(
            registro, ("servicio", "Servicio"), "Sin dato"
        )
        estado = _campo(registro, ("estado", "Estado"), "Sin estado")
        motivo = _campo(registro, ("motivo", "Motivo", "motivo_consulta"))
        diagnostico = _campo(
            registro, ("diagnostico", "Diagnóstico", "diagnóstico")
        )
        nota = _campo(
            registro,
            (
                "nota",
                "Nota",
                "nota_clinica",
                "contenido",
                "observacion",
                "observación",
                "descripcion",
                "descripción",
            ),
        )

        documento.texto(
            f"{indice}. {fecha}",
            fuente="F2",
            tam=9,
            alto=13,
        )
        documento.texto(
            f"Especialista: {especialista}",
            tam=8.5,
            alto=12,
        )
        documento.texto(
            f"Servicio: {servicio}    Estado: {estado}",
            tam=8.5,
            alto=12,
        )
        if motivo:
            documento.texto(f"Motivo: {motivo}", tam=8.5, alto=12)
        if diagnostico:
            documento.texto(f"Diagnóstico: {diagnostico}", tam=8.5, alto=12)

        if nota:
            documento.texto("Nota clínica:", fuente="F2", tam=8.5, alto=12)
            for linea in _envolver_completo(nota, ancho, 8.5, 0.6):
                documento.texto(linea, fuente="F3", tam=8.5, alto=11)

        documento.pagina.linea(
            _PDF_MARGEN,
            documento.pagina.y,
            _PDF_ANCHO - _PDF_MARGEN,
            documento.pagina.y,
            0.3,
            _PDF_COLOR_LINEA,
        )
        documento.pagina.y -= 9


def exportar_expediente_paciente_pdf(
    datos_paciente: dict,
    registros_historial: list[dict],
    ruta_destino: str,
) -> None:
    """Genera el expediente clínico individual de un paciente.

    ``datos_paciente`` es un diccionario con los datos generales y
    ``registros_historial`` una lista de diccionarios con las consultas y
    notas clínicas. El PDF usa el mismo motor PDF 1.4 del resto del
    sistema y nunca recorta las notas largas: las reparte en varias líneas
    y, si hace falta, en varias páginas.
    """

    destino = _preparar_destino(ruta_destino)
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    registros = list(registros_historial or [])
    documento = _DocumentoExpediente(datos_paciente or {}, generado)

    _dibujar_datos_paciente(documento, datos_paciente or {})
    _dibujar_resumen(documento, registros)
    _dibujar_historial(documento, registros)

    total = len(documento.paginas)
    for numero, pagina in enumerate(documento.paginas, start=1):
        _dibujar_pie_expediente(pagina, numero, total)

    destino.write_bytes(_construir_pdf([p.contenido() for p in documento.paginas]))


def exportar_pdf(titulo, subtitulo_filtros, encabezados, filas, ruta_destino):
    """Genera un PDF 1.4 válido, paginado y con fuentes estándar."""

    destino = _preparar_destino(ruta_destino)
    encabezados = [_texto(encabezado) for encabezado in encabezados]
    filas = _normalizar_filas(filas, len(encabezados))
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")

    disponible = _PDF_ANCHO - 2 * _PDF_MARGEN
    anchos = _calcular_anchos(encabezados, filas, disponible)

    paginas = []

    def nueva_pagina():
        pagina = _PaginaPDF()
        _dibujar_cabecera(pagina, titulo, subtitulo_filtros, generado)
        _dibujar_encabezado_tabla(pagina, encabezados, anchos)
        return pagina

    pagina = nueva_pagina()
    for indice, fila in enumerate(filas):
        envueltos = [
            _envolver(valor, ancho, 8.0, 0.6)
            for valor, ancho in zip(fila, anchos)
        ]
        lineas = max((len(celdas) for celdas in envueltos), default=1)
        alto = lineas * 10 + 4

        if pagina.y - alto < _PDF_MARGEN + 20:
            paginas.append(pagina)
            pagina = nueva_pagina()

        if indice % 2 == 1:
            pagina.rectangulo(
                _PDF_MARGEN,
                pagina.y - alto,
                sum(anchos),
                alto,
                _PDF_COLOR_FILA,
            )

        x = _PDF_MARGEN
        for celdas, ancho in zip(envueltos, anchos):
            for numero_linea, linea in enumerate(celdas):
                pagina.texto(
                    x + 3,
                    pagina.y - 11 - numero_linea * 10,
                    linea,
                    "F3",
                    8,
                    _PDF_COLOR_TEXTO,
                )
            x += ancho
        pagina.y -= alto

    paginas.append(pagina)
    total = len(paginas)
    for numero, pagina in enumerate(paginas, start=1):
        _dibujar_pie(pagina, numero, total)

    destino.write_bytes(_construir_pdf([p.contenido() for p in paginas]))
    return str(destino)
