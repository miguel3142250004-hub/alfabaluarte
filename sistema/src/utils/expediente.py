"""Armado de los datos del expediente clínico individual.

La vista no inventa datos: toma al paciente del controlador/repositorio,
sus citas del repositorio de citas y los nombres de personal y servicios
de sus repositorios. Las notas clínicas viven en ``clinica.consultas`` y
``clinica.notas_clinicas``; como el proyecto todavía no tiene un
repositorio para ellas, aquí se hace una consulta de solo lectura con la
misma fábrica de conexiones que comparten los repositorios.

El resultado son dos estructuras simples que ``exportador.py`` convierte
en PDF sin depender de Tkinter ni de la base de datos:

- ``datos_paciente``: diccionario etiqueta -> valor.
- ``registros_historial``: lista de diccionarios con fecha/hora,
  especialista, servicio, motivo, diagnóstico, estado y nota completa.
"""

from __future__ import annotations

from datetime import date
import re
import unicodedata


ESTADOS_TEXTO = {
    "pendiente": "Pendiente",
    "confirmada": "Confirmada",
    "completada": "Completada",
    "cancelada": "Cancelada",
    "no_asistio": "No asistió",
    "reprogramada": "Reprogramada",
}

_CONSULTA_NOTAS = """
    SELECT co.id_cita, co.motivo_consulta, co.diagnostico,
           n.tipo, n.contenido, n.fecha_hora
      FROM clinica.consultas AS co
      JOIN clinica.citas AS c ON c.id_cita = co.id_cita
      LEFT JOIN clinica.notas_clinicas AS n
             ON n.id_consulta = co.id_consulta AND n.estatus
     WHERE c.id_paciente = %s
     ORDER BY c.fecha, c.hora_inicio, n.fecha_hora
"""


def _edad(fecha_nacimiento, hoy=None):
    if not isinstance(fecha_nacimiento, date):
        return ""
    hoy = hoy or date.today()
    edad = hoy.year - fecha_nacimiento.year
    if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
        edad -= 1
    return f"{edad} años"


def datos_paciente_para_pdf(paciente):
    """Datos generales que se muestran en el bloque del paciente."""

    return {
        "Folio": paciente.folio,
        "Nombre completo": paciente.nombre_completo,
        "Sexo": paciente.sexo_texto,
        "Fecha de nacimiento": paciente.fecha_nacimiento_texto,
        "Edad": _edad(paciente.fecha_nacimiento),
        "Teléfono": paciente.telefono or "Sin dato",
        "Correo": paciente.correo or "Sin dato",
        "Estatus": "Activo" if paciente.esta_activo else "Baja",
    }


def _mapas_nombres(repositorios):
    personal = {
        persona.id_personal: persona.nombre_completo
        for persona in repositorios.personal.listar(incluir_bajas=True)
    }
    servicios = {
        servicio.id_servicio: servicio.nombre
        for servicio in repositorios.servicios.listar()
    }
    return personal, servicios


def _notas_por_cita(repositorios, id_paciente):
    """Consulta de solo lectura de consultas y notas clínicas."""

    fabrica = getattr(repositorios.pacientes, "_fabrica_conexiones", None)
    if fabrica is None:  # pragma: no cover - respaldo para dobles de prueba
        from src.config.base_datos import FabricaConexiones

        fabrica = FabricaConexiones()

    with fabrica.conectar() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(_CONSULTA_NOTAS, (id_paciente,))
            filas = cursor.fetchall()

    resultado = {}
    for id_cita, motivo, diagnostico, tipo, contenido, fecha_hora in filas:
        entrada = resultado.setdefault(
            id_cita,
            {
                "motivo": motivo or "",
                "diagnostico": diagnostico or "",
                "notas": [],
            },
        )
        if contenido:
            entrada["notas"].append((tipo or "Nota", contenido, fecha_hora))
    return resultado


def _marca_nota(fecha_hora):
    if fecha_hora is None:
        return ""
    try:
        return fecha_hora.strftime("%d/%m/%Y %H:%M")
    except AttributeError:
        return str(fecha_hora)


def historial_paciente(repositorios, paciente):
    """Consultas del paciente, en orden cronológico, con sus notas."""

    citas = repositorios.citas.listar(id_paciente=paciente.id_paciente)
    personal, servicios = _mapas_nombres(repositorios)
    consultas = _notas_por_cita(repositorios, paciente.id_paciente)

    registros = []
    for cita in citas:
        consulta = consultas.get(cita.id_cita, {})
        notas = []
        for tipo, contenido, fecha_hora in consulta.get("notas", []):
            marca = _marca_nota(fecha_hora)
            encabezado = f"[{tipo}]"
            if marca:
                encabezado = f"[{tipo} · {marca}]"
            notas.append(f"{encabezado} {contenido.strip()}")

        motivo = consulta.get("motivo", "")
        if not motivo and cita.estado == "cancelada":
            motivo = cita.motivo_cancelacion or ""

        registros.append(
            {
                "fecha_hora": (
                    f"{cita.fecha_texto} "
                    f"{cita.hora_inicio.strftime('%H:%M')}"
                ),
                "especialista": personal.get(cita.id_personal, "Sin dato"),
                "servicio": servicios.get(cita.id_servicio, "Sin dato"),
                "motivo": motivo or "Sin dato",
                "diagnostico": consulta.get("diagnostico", ""),
                "estado": ESTADOS_TEXTO.get(
                    cita.estado,
                    cita.estado.replace("_", " ").capitalize(),
                ),
                "nota": "\n".join(notas),
            }
        )
    return registros


def construir_expediente(repositorios, paciente):
    """Devuelve ``(datos_paciente, registros_historial)`` listos para el PDF."""

    return (
        datos_paciente_para_pdf(paciente),
        historial_paciente(repositorios, paciente),
    )


def _limpiar_nombre_archivo(valor, maximo):
    texto = unicodedata.normalize("NFKD", str(valor or ""))
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^A-Za-z0-9_-]+", "_", texto).strip("_")
    return texto[:maximo].strip("_")


def nombre_archivo_expediente(paciente):
    """Nombre sugerido, sin acentos ni caracteres problemáticos."""

    folio = _limpiar_nombre_archivo(paciente.folio, 20) or "paciente"
    nombre = (
        _limpiar_nombre_archivo(paciente.nombre_completo, 48) or "paciente"
    )
    return f"expediente_{folio}_{nombre}.pdf"
