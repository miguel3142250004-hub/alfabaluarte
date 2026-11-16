from src.views.pagina_base import PaginaBase
from src.views.components.encabezado_pagina import EncabezadoPagina

class PaginaPersonal(PaginaBase):
    def construir(self):
        EncabezadoPagina(
            self,
            "Personal",
            "Registra al personal de la clinica y administra sus accesos al sitema.",

        ).grid(row=0, column=0, sticky="ew", pady=(0, 22))

        