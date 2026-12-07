"""Pruebas de la exportación CSV, TXT y PDF sin dependencias externas."""

import csv
from pathlib import Path
import re
import tempfile
import unittest

from src.utils.exportador import (
    exportar_csv,
    exportar_expediente_paciente_pdf,
    exportar_pdf,
    exportar_txt,
)


ENCABEZADOS = ("No.", "Paciente", "Motivo")
FILAS = (
    ("1", "María Núñez", "Revisión de señales y acentos"),
    ("2", "José Pérez", "Consulta de seguimiento"),
)

DATOS_EXPEDIENTE = {
    "Folio": "PAC-00001",
    "Nombre completo": "María José Núñez",
    "Sexo": "Femenino",
    "Fecha de nacimiento": "15/03/1990",
    "Edad": "36 años",
    "Teléfono": "5551234567",
    "Correo": "maria.nunez@example.com",
    "Estatus": "Activo",
}


def _registro_expediente(numero, nota):
    return {
        "fecha_hora": f"{numero:02d}/10/2026 09:30",
        "especialista": "Dra. Ana Lucía López",
        "servicio": "Psicología clínica",
        "motivo": "Seguimiento de ansiedad",
        "diagnostico": "Ansiedad leve en observación",
        "estado": "Completada" if numero % 2 else "Cancelada",
        "nota": nota,
    }


class ExportadorTests(unittest.TestCase):
    def setUp(self):
        self._temporal = tempfile.TemporaryDirectory()
        self.carpeta = Path(self._temporal.name)

    def tearDown(self):
        self._temporal.cleanup()

    def test_csv_usa_utf8_con_bom_y_conserva_acentos(self):
        destino = self.carpeta / "pacientes.csv"

        exportar_csv(
            "Pacientes",
            "Búsqueda: María",
            ENCABEZADOS,
            FILAS,
            destino,
        )

        contenido = destino.read_bytes()
        self.assertTrue(contenido.startswith(b"\xef\xbb\xbf"))

        with destino.open(encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.reader(archivo))

        self.assertEqual(filas[0], ["Pacientes"])
        self.assertEqual(filas[1], ["Búsqueda: María"])
        self.assertEqual(filas[3], list(ENCABEZADOS))
        self.assertEqual(filas[4], list(FILAS[0]))
        self.assertIn("María Núñez", destino.read_text(encoding="utf-8-sig"))

    def test_txt_incluye_encabezado_filtros_y_tabla_legible(self):
        destino = self.carpeta / "pacientes.txt"

        exportar_txt(
            "Pacientes",
            "Búsqueda: María",
            ENCABEZADOS,
            FILAS,
            destino,
        )

        contenido = destino.read_text(encoding="utf-8")
        lineas = contenido.splitlines()

        self.assertEqual(lineas[0], "CLÍNICA ALFA BALUARTE")
        self.assertIn("Pacientes", lineas)
        self.assertIn("Filtros: Búsqueda: María", lineas)
        self.assertTrue(any("Generado:" in linea for linea in lineas))
        self.assertIn("María Núñez", contenido)
        self.assertIn("José Pérez", contenido)
        self.assertIn("Total de registros: 2", contenido)

    def test_pdf_es_valido_pagina_y_conserva_acentos(self):
        destino = self.carpeta / "citas.pdf"
        filas = [
            (
                str(numero),
                "María Núñez",
                "Seguimiento con acentos: á é í ó ú ñ",
            )
            for numero in range(1, 251)
        ]

        exportar_pdf(
            "Citas",
            "Búsqueda: José",
            ENCABEZADOS,
            filas,
            destino,
        )

        contenido = destino.read_bytes()
        self.assertTrue(contenido.startswith(b"%PDF-1.4"))
        self.assertTrue(contenido.rstrip().endswith(b"%%EOF"))
        self.assertIn(b"/WinAnsiEncoding", contenido)
        self.assertIn(b"/Helvetica", contenido)
        self.assertIn(b"/Helvetica-Bold", contenido)
        self.assertIn(b"/Courier", contenido)

        texto = contenido.decode("latin-1")
        self.assertIn("Clínica Alfa Baluarte", texto)
        self.assertIn("José", texto)

        paginas = int(re.search(r"/Count (\d+)", texto).group(1))
        self.assertGreater(paginas, 1)
        self.assertIn("Página 1 de", texto)
        self.assertIn(f"Página {paginas} de {paginas}", texto)

    def test_expediente_pdf_incluye_datos_notas_largas_y_paginacion(self):
        destino = self.carpeta / "expediente.pdf"
        nota_larga = (
            "La paciente refiere ansiedad y dificultades para dormir. "
            "Se revisan técnicas de respiración y se ajusta el plan. "
        ) * 25 + "\n\nMARCADOR_FINAL_DE_NOTA_EXPEDIENTE"
        registros = [
            _registro_expediente(numero, nota_larga)
            for numero in range(1, 31)
        ]

        exportar_expediente_paciente_pdf(
            DATOS_EXPEDIENTE, registros, destino
        )

        contenido = destino.read_bytes()
        self.assertTrue(contenido.startswith(b"%PDF-1.4"))
        self.assertTrue(contenido.rstrip().endswith(b"%%EOF"))
        self.assertIn(b"/WinAnsiEncoding", contenido)
        self.assertIn(b"/Helvetica", contenido)
        self.assertIn(b"/Helvetica-Bold", contenido)
        self.assertIn(b"/Courier", contenido)

        texto = contenido.decode("latin-1")
        self.assertIn("CLÍNICA ALFA BALUARTE", texto)
        self.assertIn("Expediente Clínico Individual", texto)
        self.assertIn("Datos del Paciente", texto)
        self.assertIn("Resumen de Atención", texto)
        self.assertIn("Historial Cronológico de Consultas y Notas Clínicas", texto)
        self.assertIn("María José Núñez", texto)
        self.assertIn("Dra. Ana Lucía López", texto)
        self.assertIn("Total de registros: 30", texto)
        self.assertIn("Completada: 15", texto)
        self.assertIn("Cancelada: 15", texto)
        self.assertIn("MARCADOR_FINAL_DE_NOTA_EXPEDIENTE", texto)
        self.assertIn("Documento confidencial de uso clínico", texto)

        paginas = int(re.search(r"/Count (\d+)", texto).group(1))
        self.assertGreater(paginas, 1)
        self.assertIn("Página 1 de", texto)
        self.assertIn(f"Página {paginas} de {paginas}", texto)

    def test_expediente_pdf_sin_historial_y_con_datos_extra(self):
        destino = self.carpeta / "expediente_vacio.pdf"
        datos = dict(DATOS_EXPEDIENTE)
        datos["Alergias"] = "Penicilina"
        datos["Notas administrativas"] = "Paciente preferente"

        exportar_expediente_paciente_pdf(datos, [], destino)

        contenido = destino.read_bytes()
        self.assertTrue(contenido.startswith(b"%PDF-1.4"))
        self.assertTrue(contenido.rstrip().endswith(b"%%EOF"))

        texto = contenido.decode("latin-1")
        self.assertIn("Total de registros: 0", texto)
        self.assertIn(
            "Sin consultas ni notas clínicas registradas para este paciente.",
            texto,
        )
        self.assertIn("Alergias:", texto)
        self.assertIn("Penicilina", texto)
        self.assertIn("Página 1 de 1", texto)


if __name__ == "__main__":
    unittest.main()
