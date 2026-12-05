"""
Genera el diagrama de clases UML del sistema a partir del código fuente.

Lee cada archivo de `src/` con el módulo `ast` (sin ejecutarlo) y escribe
un archivo Mermaid (.mmd) por capa del MVC. Así el diagrama siempre
coincide con el código: si se agrega un atributo o un método, basta con
volver a correr este script.

Uso (desde la carpeta `sistema/`):

    python docs/uml/generar_diagrama_clases.py

Para convertir los .mmd en imagen se usa Mermaid CLI:

    npx @mermaid-js/mermaid-cli -i docs/uml/modelo.mmd -o docs/uml/modelo.png

Convenciones UML que se aplican:
    -  privado     (atributos con doble guion bajo: self.__nombre)
    #  protegido   (un guion bajo: self._ventana, def _cargar_tabla)
    +  público     (sin guion bajo)
    getters  -> métodos +nombre() tipo          (@property)
    setters  -> métodos +nombre(valor: tipo) void (@nombre.setter)
    <|--  herencia,  *--  composición,  -->  asociación / dependencia
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]  # carpeta sistema/
SRC = RAIZ / "src"
SALIDA = Path(__file__).resolve().parent

# Tipos de atributos/parámetros que no se pueden deducir del valor
# asignado; se deducen por el nombre (convención de nombres del proyecto).
TIPOS_POR_NOMBRE = {
    "fecha": "date", "fecha_nacimiento": "date", "hora_inicio": "time",
    "hora_fin": "time", "fecha_hora": "datetime", "fecha_inicio": "date",
    "fecha_fin": "date", "activo": "bool", "habilitado": "bool",
    "contrasena_hash": "str", "contrasena": "str", "usuario": "Usuario",
    "paciente": "Paciente", "cita": "Cita", "empleado": "Personal",
    "movimiento": "Movimiento", "repositorio": "Repositorio",
    "fabrica": "FabricaConexiones", "configuracion": "ConfiguracionBaseDatos",
    "padre": "tk.Widget", "app": "VentanaPrincipal", "evento": "tk.Event",
    "opciones": "list", "valores": "list", "comando": "Callable",
    "al_navegar": "Callable", "al_cerrar_sesion": "Callable",
    "al_elegir": "Callable", "al_iniciar_sesion": "Callable",
    "ancho": "int", "color": "str", "color_hover": "str", "texto": "str",
    "campo": "str", "motivo": "str", "accion": "str", "modulo": "str",
    "repositorios": "RepositoriosAplicacion", "conexion": "Connection",
    "sql": "str", "parametros": "tuple", "fila": "tuple", "marco": "tk.Frame",
    "habilitado_": "bool", "nuevo_estado": "str", "estado": "str",
    "modalidad": "str", "consultorio": "str", "sexo": "str",
    "controlador_acceso": "ControladorAcceso", "usuario_autenticado": "Usuario",
    "tarjetas": "list", "accesos": "list", "resumen": "ResumenInicio",
    "contenedor": "tk.Frame", "ventana": "tk.Toplevel", "acciones_en_una_fila": "bool",
    "movimientos": "RepositorioMovimientos", "repositorios_": "RepositoriosAplicacion",
    "fabrica_conexiones": "FabricaConexiones", "cerro_sesion": "bool",
    "ahora": "datetime", "dia": "date", "citas": "list", "citas_del_dia": "list",
    "antes": "dict", "variable": "tk.StringVar", "textvariable": "tk.StringVar",
    "cursor": "Cursor", "excluir_id": "int", "error": "Exception",
    "permitir_vacio": "bool", "incluir_bajas": "bool", "limite": "int",
}

# Entidad que maneja cada controlador/repositorio (para tipar retornos
# como obtener_paciente() -> Paciente y el atributo "repositorio").
ENTIDAD_DE_CLASE = {
    "Pacientes": ("Paciente", "RepositorioPacientes"),
    "Personal": ("Personal", "RepositorioPersonal"),
    "Citas": ("Cita", "RepositorioCitas"),
    "Movimientos": ("Movimiento", "RepositorioMovimientos"),
    "Usuarios": ("Usuario", "RepositorioUsuarios"),
    "Acceso": ("Usuario", "RepositorioUsuarios"),
    "Servicios": ("Servicio", "RepositorioServicios"),
}
CLASE_ACTUAL = {"nombre": ""}

# Retornos que no se pueden deducir leyendo el return (método -> tipo)
RETORNOS_CONOCIDOS = {
    "_foto": "dict", "_describir_cambios": "str", "_fecha_desde_texto": "date",
    "_hora_desde_texto": "time", "_consultorio_desde_texto": "str",
    "_validar_formulario": "date", "validar_actualizacion": "date",
    "opciones_modulo": "list", "opciones_accion": "list", "_filas": "list",
    "_horarios_libres": "int", "_consulta": "str",
    "desde_entorno": "ConfiguracionBaseDatos", "conectar": "Connection",
    "ControladorMovimientos.reactivar": "Paciente | Personal",
    "ControladorPersonal._validar_formulario": "void",
}
METODOS_QUE_REGRESAN_ENTIDAD = (
    "obtener", "actualizar", "dar_de_baja", "reactivar", "cambiar_estado",
    "agendar_cita", "editar_cita", "cancelar_cita", "marcar_estado",
    "agregar", "registrar_", "buscar_por_id", "buscar_por_nombre_usuario",
)


def entidad_de_clase():
    if not CLASE_ACTUAL["nombre"].startswith(("Controlador", "Repositorio")):
        return (None, None)
    for sufijo, datos in ENTIDAD_DE_CLASE.items():
        if CLASE_ACTUAL["nombre"].endswith(sufijo):
            return datos
    return (None, None)


RETORNO_POR_PREFIJO = (
    ("listar", "list"), ("buscar", "list"), ("filtrar", "list"),
    ("es_", "bool"), ("esta_", "bool"), ("se_puede", "bool"),
    ("puede", "bool"), ("existe", "bool"), ("_existe", "bool"),
    ("requiere", "bool"), ("ocupa", "bool"), ("contar", "int"),
    ("total", "int"),
)


# Las reglas de widgets (tabla -> Treeview, boton -> Button...) solo
# aplican a las vistas; en el modelo "tabla" es el nombre de una tabla SQL.
EN_VISTA = {"activo": False}


def tipo_por_nombre(nombre):
    nombre = nombre.lstrip("_")
    if nombre == "fila" and EN_VISTA["activo"]:
        return "int"  # en las vistas "fila" es el renglón del grid
    if nombre.startswith("repositorio_"):
        return "Repositorio" + nombre[len("repositorio_"):].title()
    if nombre == "repositorio" and entidad_de_clase()[1]:
        return entidad_de_clase()[1]
    if nombre in TIPOS_POR_NOMBRE:
        return TIPOS_POR_NOMBRE[nombre]
    if nombre.startswith(("id_", "num_")) and nombre != "num_empleado":
        return "int"
    if nombre.startswith(("es_", "esta_", "puede", "requiere", "ocupa")):
        return "bool"
    if not EN_VISTA["activo"] or nombre.endswith("_texto") or nombre.startswith("texto"):
        return "str"
    if nombre.startswith("repositorio"):
        return "Repositorio"
    if nombre.startswith(("tabla",)):
        return "ttk.Treeview"
    if nombre.startswith(("boton",)):
        return "tk.Button"
    if nombre.startswith(("entrada", "campo")):
        return "tk.Entry"
    if nombre.startswith(("combo", "filtro_")):
        return "ComboBuscable"
    if nombre.startswith(("etiqueta", "aviso", "titulo")):
        return "tk.Label"
    if nombre.startswith(("lista", "botones", "opciones", "iconos")):
        return "list"
    return "str"


def tipo_de_valor(valor, nombre):
    """Deduce el tipo a partir de lo que se asigna (self.x = <valor>)."""
    if isinstance(valor, ast.Constant):
        if valor.value is None:
            return tipo_por_nombre(nombre)
        return type(valor.value).__name__
    if isinstance(valor, (ast.List, ast.ListComp)):
        return "list"
    if isinstance(valor, (ast.Dict, ast.DictComp)):
        return "dict"
    if isinstance(valor, ast.Tuple):
        return "tuple"
    if isinstance(valor, ast.Name):
        return tipo_por_nombre(valor.id)
    if isinstance(valor, ast.Call):
        funcion = ast.unparse(valor.func)
        ultimo = funcion.split(".")[-1]
        if ultimo[:1].isupper():
            return funcion if funcion.startswith(("tk.", "ttk.")) else ultimo
        if ultimo in ("bool", "int", "str", "list", "dict", "set"):
            return ultimo
    return tipo_por_nombre(nombre)


def visibilidad(nombre):
    if nombre.startswith("__") and not nombre.endswith("__"):
        return "-"
    if nombre.startswith("_") and not nombre.startswith("__"):
        return "#"
    return "+"


def es_property(funcion):
    return any(ast.unparse(d) == "property" for d in funcion.decorator_list)


def es_setter(funcion):
    return any(ast.unparse(d).endswith(".setter") for d in funcion.decorator_list)


def es_abstracto(funcion):
    return any("abstractmethod" in ast.unparse(d) for d in funcion.decorator_list)


def tipo_retorno(funcion, tipos_atributos):
    if funcion.returns is not None:
        return ast.unparse(funcion.returns)
    if funcion.name == "__init__":
        return ""
    clave = f"{CLASE_ACTUAL['nombre']}.{funcion.name}"
    if clave in RETORNOS_CONOCIDOS:
        return RETORNOS_CONOCIDOS[clave]
    if funcion.name in RETORNOS_CONOCIDOS:
        return RETORNOS_CONOCIDOS[funcion.name]
    entidad = entidad_de_clase()[0]
    if entidad and funcion.name.startswith(METODOS_QUE_REGRESAN_ENTIDAD):
        return entidad
    for prefijo, tipo in RETORNO_POR_PREFIJO:
        if funcion.name.lstrip("_").startswith(prefijo.lstrip("_")):
            return tipo
    retornos = [n for n in ast.walk(funcion)
                if isinstance(n, ast.Return) and n.value is not None]
    if not retornos:
        return "void"
    valor = retornos[0].value
    if isinstance(valor, ast.Attribute) and isinstance(valor.value, ast.Name) \
            and valor.value.id == "self":
        privado = valor.attr
        if privado in tipos_atributos:
            return tipos_atributos[privado]
        return tipo_por_nombre(privado)
    if isinstance(valor, ast.Compare) or isinstance(valor, ast.BoolOp):
        return "bool"
    if isinstance(valor, ast.JoinedStr):
        return "str"
    if isinstance(valor, ast.Name):
        return tipo_por_nombre(valor.id)
    return tipo_de_valor(valor, funcion.name)


def parametros(funcion):
    argumentos = funcion.args.args[1:] if funcion.args.args and \
        funcion.args.args[0].arg in ("self", "cls") else funcion.args.args
    defaults = [None] * (len(argumentos) - len(funcion.args.defaults)) + \
        list(funcion.args.defaults)
    partes = []
    for argumento, default in zip(argumentos, defaults):
        if argumento.annotation is not None:
            tipo = ast.unparse(argumento.annotation)
        elif default is not None:
            tipo = tipo_de_valor(default, argumento.arg)
        else:
            tipo = tipo_por_nombre(argumento.arg)
        partes.append(f"{argumento.arg}: {tipo}")
    if funcion.args.vararg:
        partes.append(f"*{funcion.args.vararg.arg}")
    if funcion.args.kwarg:
        partes.append(f"**{funcion.args.kwarg.arg}")
    return ", ".join(partes)


class ClaseUML:
    def __init__(self, nodo, modulo):
        self.nombre = nodo.name
        self.modulo = modulo
        self.bases = [ast.unparse(b) for b in nodo.bases]
        self.es_dataclass = any("dataclass" in ast.unparse(d) for d in nodo.decorator_list)
        self.atributos = {}       # nombre -> tipo
        self.metodos = []         # líneas UML
        self.usa = set()          # nombres de clases que instancia
        EN_VISTA["activo"] = modulo.startswith("views")
        CLASE_ACTUAL["nombre"] = nodo.name
        self._leer(nodo)

    def _leer(self, nodo):
        # Atributos de dataclass (anotaciones en el cuerpo de la clase)
        for elemento in nodo.body:
            if isinstance(elemento, ast.AnnAssign) and isinstance(elemento.target, ast.Name):
                self.atributos[elemento.target.id] = ast.unparse(elemento.annotation)
        funciones = [f for f in nodo.body if isinstance(f, ast.FunctionDef)]
        propiedades = {f.name for f in funciones if es_property(f) or es_setter(f)}
        # Atributos de instancia: asignaciones self.x = ... en cualquier método
        for funcion in funciones:
            for sub in ast.walk(funcion):
                if isinstance(sub, ast.Assign):
                    for objetivo in sub.targets:
                        if isinstance(objetivo, ast.Attribute) and \
                                isinstance(objetivo.value, ast.Name) and \
                                objetivo.value.id == "self":
                            nombre = objetivo.attr
                            if nombre in propiedades:
                                continue  # es un setter, no un atributo nuevo
                            if nombre not in self.atributos:
                                self.atributos[nombre] = tipo_de_valor(sub.value, nombre)
                if isinstance(sub, ast.Call):
                    llamada = ast.unparse(sub.func).split(".")[-1]
                    if llamada[:1].isupper():
                        self.usa.add(llamada)
        tipos_privados = {f"_{self.nombre}{k}" if k.startswith("__") else k: v
                          for k, v in self.atributos.items()}
        tipos_privados.update(self.atributos)
        for funcion in funciones:
            if funcion.name.startswith("__") and funcion.name.endswith("__") \
                    and funcion.name != "__init__":
                continue
            vis = visibilidad(funcion.name)
            if es_setter(funcion):
                self.metodos.append(f"{vis}{funcion.name}({parametros(funcion)}) void «set»")
                continue
            retorno = tipo_retorno(funcion, tipos_privados)
            sufijo = " «get»" if es_property(funcion) else ""
            if funcion.name == "__init__":
                # Constructor en notación UML: +NombreClase(parámetros)
                self.metodos.insert(0, f"+{self.nombre}({parametros(funcion)}) «create»")
                continue
            linea = f"{vis}{funcion.name}({parametros(funcion)}) {retorno}{sufijo}".rstrip()
            if es_abstracto(funcion):
                linea += "*"
            self.metodos.append(linea)

    def a_mermaid(self):
        lineas = [f"  class {self.nombre} {{"]
        if "ABC" in self.bases:
            lineas.append("    <<abstract>>")
        if self.es_dataclass:
            lineas.append("    <<dataclass>>")
        for nombre, tipo in self.atributos.items():
            lineas.append(f"    {visibilidad(nombre)}{nombre.lstrip('_')} : {tipo}")
        for metodo in self.metodos:
            lineas.append(f"    {limpiar(metodo)}")
        lineas.append("  }")
        return "\n".join(lineas)


def limpiar(texto):
    # Mermaid no acepta ciertos caracteres dentro de la definición
    return texto.replace("{", "(").replace("}", ")").replace("~", "-")


def leer_clases(carpetas):
    clases = []
    for carpeta in carpetas:
        for archivo in sorted((SRC / carpeta).rglob("*.py")):
            arbol = ast.parse(archivo.read_text(encoding="utf-8"))
            for nodo in arbol.body:
                if isinstance(nodo, ast.ClassDef):
                    clases.append(ClaseUML(nodo, archivo.relative_to(SRC).as_posix()))
    return clases


def relaciones(clases, conocidas):
    lineas = []
    nombres = {c.nombre for c in clases} | set(conocidas)
    for clase in clases:
        for base in clase.bases:
            base_corta = base.split(".")[-1]
            if base_corta in nombres or base_corta in conocidas:
                lineas.append(f"  {base_corta} <|-- {clase.nombre}")
            elif base.startswith(("tk.", "ttk.")) or base in ("Exception", "RuntimeError"):
                lineas.append(f"  {base_corta} <|-- {clase.nombre}")
        for usada in sorted(clase.usa):
            if usada in nombres and usada != clase.nombre and \
                    usada not in [b.split('.')[-1] for b in clase.bases]:
                lineas.append(f"  {clase.nombre} ..> {usada} : crea")
    return lineas


def escribir(nombre_archivo, titulo, clases, extra=(), externas=()):
    cuerpo = ["---", f"title: \"{titulo}\"", "---", "classDiagram", "  direction TB"]
    for externa in externas:
        cuerpo.append(f"  class {externa}")
    for clase in clases:
        cuerpo.append(clase.a_mermaid())
    cuerpo.extend(relaciones(clases, externas))
    cuerpo.extend(extra)
    (SALIDA / nombre_archivo).write_text("\n".join(cuerpo) + "\n", encoding="utf-8")
    print(f"{nombre_archivo}: {len(clases)} clases")


def main():
    for viejo in SALIDA.glob("[1-9]_*.mmd"):
        viejo.unlink()  # se regeneran todos (el 0 es manual)
    modelo = leer_clases(["models", "exceptions"])
    conexion = leer_clases(["config"])
    repositorios = leer_clases(["repositories"])
    controladores = leer_clases(["controllers"])
    componentes = leer_clases(["views/components"])
    pantallas = [c for c in leer_clases(["views"]) if c.modulo.count("/") == 1]

    def de_modulos(clases, *nombres):
        return [c for c in clases if any(n in c.modulo for n in nombres)]

    escribir("1_modelo_paciente_personal.mmd", "Modelo: Paciente y Personal",
             de_modulos(modelo, "paciente", "personal"),
             externas=("CampoVacio", "DatoInvalido"))
    escribir("2_modelo_cita_usuario_excepciones.mmd",
             "Modelo: Cita, Usuario, Movimiento y excepciones",
             de_modulos(modelo, "cita", "usuario", "movimiento", "errores"),
             externas=("Exception",))
    escribir("3_modelo_conexion.mmd", "Modelo: conexión a PostgreSQL", conexion,
             extra=[
                 "  RepositoriosAplicacion *-- RepositorioUsuarios",
                 "  RepositoriosAplicacion *-- RepositorioPacientes",
                 "  RepositoriosAplicacion *-- RepositorioPersonal",
                 "  RepositoriosAplicacion *-- RepositorioServicios",
                 "  RepositoriosAplicacion *-- RepositorioCitas",
                 "  RepositoriosAplicacion *-- RepositorioMovimientos",
                 "  FabricaConexiones --> ConfiguracionBaseDatos",
             ],
             externas=("RuntimeError", "RepositorioUsuarios", "RepositorioPacientes",
                       "RepositorioPersonal", "RepositorioServicios", "RepositorioCitas",
                       "RepositorioMovimientos"))
    escribir("4_modelo_repositorios_personas.mmd",
             "Modelo: repositorios de usuarios, pacientes y personal",
             de_modulos(repositorios, "usuarios", "pacientes", "personal"),
             externas=("Exception",))
    escribir("5_modelo_repositorios_agenda.mmd",
             "Modelo: repositorios de citas, servicios e historial",
             de_modulos(repositorios, "citas", "servicios", "movimientos"),
             externas=("Exception",))
    escribir("6_controladores.mmd", "Controladores", controladores, extra=[
        "  ControladorInicio ..> ResumenInicio : regresa",
        "  ResumenInicio *-- Tarjeta",
        "  ResumenInicio *-- FilaCita",
        "  ResumenInicio *-- Acceso",
    ])
    escribir("7_vistas_pantallas.mmd", "Vistas: pantallas (herencia de PaginaBase)",
             pantallas, externas=("Tk", "Frame", "ABC"))
    escribir("8_vistas_componentes.mmd", "Vistas: componentes reutilizables",
             componentes, externas=("Frame", "Button", "Entry", "Combobox"))


if __name__ == "__main__":
    main()
