# Diagramas UML — Alfa Baluarte

| Archivo | Qué es |
|---|---|
| `Diagrama_casos_de_uso_AlfaBaluarte.pdf` / `.png` | Diagrama de casos de uso de la versión implementada: actores (Recepción, Profesional de salud, Administración) y sus interacciones. |
| `Diagrama_de_clases_AlfaBaluarte.pdf` | Diagrama de clases completo (portada con notación + 9 diagramas). |
| `imagenes/*.png` | Cada diagrama de clases como imagen. |
| `*.mmd` | Fuente Mermaid de cada diagrama (GitHub los dibuja al abrirlos). |
| `casos_de_uso.dot` | Fuente Graphviz del diagrama de casos de uso. |
| `generar_diagrama_clases.py` | Genera los `.mmd` de clases leyendo el código de `src/` con `ast`. |

## Diagramas de clases

| # | Diagrama | Qué demuestra |
|---|---|---|
| 0 | [Vista general MVC](imagenes/0_vista_general_mvc.png) | Separación Vista → Controlador → Modelo. |
| 1 | [Paciente y Personal](imagenes/1_modelo_paciente_personal.png) | Encapsulamiento: atributos privados, getters y setters con validación. |
| 2 | [Cita, Usuario, Movimiento y excepciones](imagenes/2_modelo_cita_usuario_excepciones.png) | Herencia `ErrorDeAplicacion` → `CampoVacio`, `DatoInvalido`… |
| 3 | [Conexión a PostgreSQL](imagenes/3_modelo_conexion.png) | `FabricaConexiones` y `RepositoriosAplicacion` (capa Modelo). |
| 4 | [Repositorios de usuarios, pacientes y personal](imagenes/4_modelo_repositorios_personas.png) | Acceso a datos. |
| 5 | [Repositorios de citas, servicios e historial](imagenes/5_modelo_repositorios_agenda.png) | Acceso a datos. |
| 6 | [Controladores](imagenes/6_controladores.png) | Reglas de negocio entre la vista y el modelo. |
| 7 | [Pantallas](imagenes/7_vistas_pantallas.png) | Herencia y polimorfismo: `PaginaBase` y `construir()`. |
| 8 | [Componentes](imagenes/8_vistas_componentes.png) | Herencia de widgets: `EntradaRestringida` y `permite()`. |

## Notación

- `-` privado (`self.__nombre`), `#` protegido (`self._x`, `def _metodo`), `+` público.
- `«get»` getter (`@property`), `«set»` setter (`@nombre.setter`), `«create»` constructor.
- Método con `*` y en cursiva: abstracto.
- Triángulo hueco: herencia · rombo negro: composición · flecha punteada `crea`: dependencia.

## Cómo regenerarlos

Desde la carpeta `sistema/`:

```powershell
python docs/uml/generar_diagrama_clases.py
npx -p @mermaid-js/mermaid-cli mmdc -i docs/uml/6_controladores.mmd -o docs/uml/imagenes/6_controladores.png -c docs/uml/mermaid_config.json -s 1.5 -b white
```

El diagrama `0_vista_general_mvc.mmd` y el de casos de uso se mantienen a mano.
Para el de casos de uso se necesita Graphviz: `dot -Tpdf docs/uml/casos_de_uso.dot -o docs/uml/Diagrama_casos_de_uso_AlfaBaluarte.pdf`
(ejecutado dentro de `docs/uml/` para que encuentre `actor.png`).
