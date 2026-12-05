# Alfa Baluarte — Sistema de gestión clínica

Aplicación de escritorio para la Clínica de Psicología y Nutrición Alfa
Baluarte (Durango): registro de pacientes, agenda de citas con validación
de horarios, administración de personal e historial de movimientos.

Grupo 4B BIS · Proyecto Integrador · Universidad Tecnológica de Durango ·
Sept–Dic 2026

## Integrantes y roles

- Karol Emmanuel Guerrero Quintero: Product Owner
- Luis Alejandro Macías Salas: Scrum Master
- Miguel Isaí Escajeda Sariñana: Equipo de desarrollo
- Leonel Iván Sifuentes Zaragoza: Equipo de desarrollo
- Dylan Percy Rodríguez Sánchez: Equipo de desarrollo

Tablero Kanban: https://github.com/users/Zwain-UnU/projects/1/views/1

---

## Guía de instalación

### 1. Requisitos previos

| Programa | Versión | Notas |
|---|---|---|
| Windows | 10 u 11 | También funciona en Linux con Tkinter instalado. |
| Python | 3.10 o superior | Probado con 3.12 y 3.15. En el instalador de Windows marca **"Add python.exe to PATH"** y deja activada la opción **"tcl/tk and IDLE"** (Tkinter). |
| PostgreSQL | 14 o superior | Probado con 16 y 18. Durante la instalación anota la contraseña del usuario `postgres`. pgAdmin viene incluido. |
| Git | cualquiera | Solo para descargar el repositorio. |

Bibliotecas de Python (archivo `sistema/requirements.txt`):

| Biblioteca | Para qué |
|---|---|
| `psycopg[binary]` 3.2 – 3.x | Conector de PostgreSQL (la versión *binary* ya trae `libpq`, no hay que instalar nada más). |
| `bcrypt` 4 – 5 | Verificar las contraseñas guardadas como hash. |

Tkinter viene con Python; no se instala con pip.

Para comprobar las versiones:

```powershell
python --version
psql --version
python -c "import tkinter; print('Tkinter', tkinter.TkVersion)"
```

### 2. Descargar el proyecto

```powershell
git clone https://github.com/miguel3142250004-hub/alfabaluarte.git
cd alfabaluarte\sistema
```

Todos los comandos siguientes se ejecutan **dentro de la carpeta `sistema`**.

### 3. Instalar las bibliotecas

```powershell
python -m pip install -r requirements.txt
```

(Opcional) Si prefieres un entorno virtual, antes de instalar:
`python -m venv .venv` y luego `.venv\Scripts\Activate.ps1`.

### 4. Crear la base de datos

El script `database/alfabaluarte_completo.sql` crea el esquema `clinica`,
todas las tablas, índices y datos de ejemplo.

**Con la terminal** (si `psql` está en el PATH):

```powershell
createdb -U postgres alfabaluarte
psql -U postgres -d alfabaluarte -f database/alfabaluarte_completo.sql
```

**Con pgAdmin:** clic derecho en *Databases* → *Create* → *Database…* →
nombre `alfabaluarte` → *Save*. Luego clic derecho en la base nueva →
*Query Tool* → abrir `database/alfabaluarte_completo.sql` → *Execute* (F5).

> El script empieza borrando el esquema `clinica` si existe. Úsalo solo en
> una base nueva. Para actualizar una base que ya tiene datos, ejecuta en
> orden `05_migracion_indices_persistencia.sql` y `06_ajustes_clinica.sql`.

### 5. Configurar la conexión

La primera vez que se abre, la aplicación crea `sistema/connection.py` a
partir de `connection.example.py`. También puedes copiarlo tú:

```powershell
Copy-Item connection.example.py connection.py
```

Edita `connection.py` y escribe la contraseña de tu usuario de PostgreSQL:

```python
PGHOST = "localhost"
PGPORT = "5432"
PGDATABASE = "alfabaluarte"
PGUSER = "postgres"
PGPASSWORD = "la-contraseña-de-tu-postgres"
```

`connection.py` está en `.gitignore`: **nunca lo subas a GitHub**. Si
existen las variables de entorno `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`
o `PGPASSWORD`, tienen prioridad sobre el archivo.

### 6. Ejecutar

```powershell
python main.py
```

Usuarios de demostración (contraseña de todos: `Clinica2026`):

| Usuario | Rol | Qué puede hacer |
|---|---|---|
| `mibarra` | Administración | Todo, incluido Personal e Historial. |
| `lquintero` | Recepción | Inicio, Pacientes y Agenda de citas. |
| `avilla`, `sbarraza`, `dcuevas`, `pherrera` | Profesional de salud | Inicio (sus citas del día), Pacientes y Agenda. |

Cambien estas contraseñas antes de usar el sistema con datos reales.

### Problemas comunes

| Mensaje | Solución |
|---|---|
| `ModuleNotFoundError: No module named 'psycopg'` | Falta el paso 3: `python -m pip install -r requirements.txt`. |
| *No fue posible conectar con la base PostgreSQL configurada* | Revisa que el servicio de PostgreSQL esté encendido y que `PGPASSWORD` y `PGDATABASE` en `connection.py` sean correctos. |
| *La base configurada no contiene todas las tablas requeridas* | Falta el paso 4, o el script se ejecutó en otra base distinta a la de `PGDATABASE`. |
| `can't open file 'main.py'` | Estás en la carpeta equivocada: entra a `alfabaluarte\sistema`. |

---

## Arquitectura (MVC)

```
sistema/
├── main.py                 Punto de entrada: conecta a la BD y abre el login
├── connection.example.py   Plantilla de conexión (connection.py no se sube)
├── requirements.txt
├── database/               Scripts SQL de PostgreSQL
├── docs/uml/               Diagramas de casos de uso y de clases
├── tests/                  Pruebas automáticas (unittest)
└── src/
    ├── models/             MODELO: entidades (Paciente, Personal, Cita, Usuario, Movimiento)
    ├── repositories/       MODELO: acceso a datos, consultas SQL a PostgreSQL
    ├── config/             MODELO: conexión a PostgreSQL (FabricaConexiones)
    ├── exceptions/         Excepciones propias (ErrorDeAplicacion y sus hijas)
    ├── controllers/        CONTROLADOR: reglas de negocio y validaciones
    ├── views/              VISTA: pantallas y componentes de Tkinter
    └── utils/              Utilidades (hash de contraseñas, normalizar texto)
```

- **Modelo** = `models/` + `repositories/` + `config/`. La conexión a la
  base de datos vive solo aquí; ninguna vista importa `psycopg`.
- **Vista** = `views/`. Solo construye la interfaz y llama al controlador.
- **Controlador** = `controllers/`. Recibe los datos de la vista, valida y
  llama a los repositorios.

Programación orientada a objetos en el código:

| Concepto | Dónde |
|---|---|
| Encapsulamiento | `models/`: atributos privados (`self.__nombre`), getters con `@property` y setters con validación (`@nombre.setter`). |
| Herencia y polimorfismo | `views/pagina_base.py` (cada pantalla sobrescribe `construir()`), `exceptions/errores.py` (cada error arma su mensaje), `views/components/entrada_restringida.py` (cada campo sobrescribe `permite()`). Están marcados con comentarios `HERENCIA` / `POLIMORFISMO`. |
| Manejo de errores | `try/except` en todas las acciones de las vistas; mensajes en pantalla o ventanas emergentes. |

Diagramas: [`sistema/docs/uml`](sistema/docs/uml/README.md) (casos de uso
y diagrama de clases en PDF e imágenes).

### Sobre "eliminar" registros

Pacientes y personal no se borran físicamente: se dan de **baja lógica**
(con motivo) y se pueden reactivar desde Historial. Es intencional: el
expediente de un paciente debe conservarse y el historial de citas no puede
quedar con referencias rotas.

---

## Pruebas

```powershell
python -m unittest discover -s tests
```

Las pruebas unitarias no necesitan base de datos. `test_crear_admin_prueba`
depende del script `crear_admin_prueba.py`, que aún no está en el
repositorio.

Pruebas de integración contra PostgreSQL (usar **solo** una base de
pruebas llamada `alfabaluarte_test` en `localhost`; crean y limpian
registros sintéticos):

```powershell
$env:PGDATABASE = "alfabaluarte_test"
$env:ALFABALUARTE_RUN_POSTGRES_INTEGRATION = "1"
python -m unittest discover -s tests -p "test_postgres_integration.py" -v
Remove-Item Env:ALFABALUARTE_RUN_POSTGRES_INTEGRATION
```

## Scripts SQL

| Archivo | Uso |
|---|---|
| `alfabaluarte_completo.sql` | **Instalación nueva**: estructura + datos de ejemplo + usuarios de demostración. |
| `01_ddl.sql` | Solo estructura (borra y crea el esquema `clinica`). |
| `02_dml.sql` | Solo datos de ejemplo. |
| `03_consultas.sql` | Consultas de ejemplo (reportes). |
| `04_seguridad.sql` | Ejemplo de usuario de solo aplicación con permisos limitados (ajustar el nombre de la base antes de usarlo). |
| `05_migracion_indices_persistencia.sql`, `06_ajustes_clinica.sql` | Migraciones para bases que ya tienen datos. |
| `alfabaluarte.sql` | Script MySQL del primer diseño. **No lo usa la aplicación.** |
