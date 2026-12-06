"""Pruebas del retoque visual: color principal, fila seleccionada y menú lateral."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from src.views.components.barra_lateral import BarraLateral
from src.views.theme import COLORES


def _luminancia(color_hex):
    r, g, b = (int(color_hex[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def canal(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def contraste(color_a, color_b):
    claro, oscuro = sorted((_luminancia(color_a), _luminancia(color_b)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


class ColoresDelTemaTests(unittest.TestCase):
    def test_colores_acordados_en_el_diseno(self):
        self.assertEqual(COLORES["turquesa"].upper(), "#0F766E")
        self.assertEqual(COLORES["turquesa_oscuro"].upper(), "#0D6468")
        self.assertEqual(COLORES["seleccion_fila"].upper(), "#DCEEEF")
        self.assertEqual(COLORES["acento_menu"].upper(), "#14B8A6")

    def test_texto_blanco_sobre_los_botones_cumple_wcag_aa(self):
        self.assertGreaterEqual(contraste("#FFFFFF", COLORES["turquesa"]), 4.5)
        self.assertGreaterEqual(contraste("#FFFFFF", COLORES["turquesa_oscuro"]), 4.5)

    def test_texto_oscuro_se_lee_sobre_la_fila_seleccionada(self):
        self.assertGreaterEqual(contraste(COLORES["texto"], COLORES["seleccion_fila"]), 4.5)


class BarraLateralTests(unittest.TestCase):
    def _barra_falsa(self):
        return SimpleNamespace(
            botones={"inicio": Mock(), "pacientes": Mock()},
            barras={"inicio": Mock(), "pacientes": Mock()},
            iconos={},
        )

    def test_solo_la_opcion_activa_muestra_la_barra(self):
        barra = self._barra_falsa()
        BarraLateral.marcar_activo(barra, "pacientes")
        barra.barras["pacientes"].configure.assert_called_once_with(bg=COLORES["acento_menu"])
        barra.barras["inicio"].configure.assert_called_once_with(bg=COLORES["navy"])

    def test_al_cambiar_de_opcion_la_barra_se_mueve(self):
        barra = self._barra_falsa()
        BarraLateral.marcar_activo(barra, "pacientes")
        BarraLateral.marcar_activo(barra, "inicio")
        self.assertEqual(barra.barras["pacientes"].configure.call_args.kwargs["bg"], COLORES["navy"])
        self.assertEqual(barra.barras["inicio"].configure.call_args.kwargs["bg"], COLORES["acento_menu"])


if __name__ == "__main__":
    unittest.main()