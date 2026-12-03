# Alfa baluarte
Grupo: 4B BIS
Proyecto Integrador I · Universidad Tecnológica de Durango

## Integrantes y roles
- Karol Emmanuel Guerrero Quintero: Product Owner
- Luis Alejandro Macías Salas: Scrum Master (Sprint 1)
- Miguel Isaí Escajeda Sariñana: Equipo de desarrollo
- Leonel Iván Sifuentes Zaragoza: Equipo de desarrollo
- Dylan Percy Rodríguez Sánchez: Equipo de desarrollo

## Tablero Kanban
- https://github.com/users/Zwain-UnU/projects/1/views/1

## Base de datos

El sistema usa PostgreSQL y el esquema `clinica`, definido en
[`sistema/database/01_ddl.sql`](sistema/database/01_ddl.sql). Ese script comienza
eliminando el esquema `clinica`; no lo ejecutes sobre una base existente. El
archivo [`sistema/database/alfabaluarte.sql`](sistema/database/alfabaluarte.sql)
es un script MySQL distinto y no es el esquema que consume la aplicación.

Para actualizar una base existente, [`sistema/database/05_migracion_indices_persistencia.sql`](sistema/database/05_migracion_indices_persistencia.sql)
alinea los índices de agenda y la unicidad de cédulas activas sin borrar filas.
Haz un respaldo y confirma la base seleccionada antes de ejecutarla; si detecta
conflictos de cédulas o citas, la transacción falla sin aplicar los cambios.

Al iniciar, la aplicación lee `sistema/connection.py`. Si el archivo no existe,
lo crea automáticamente a partir de `sistema/connection.example.py`. Edita
`connection.py` una sola vez con el usuario y la contraseña de tu PostgreSQL;
el host, puerto y base ya apuntan a `localhost:5432/alfabaluarte`. El archivo
local está excluido de Git para evitar subir credenciales. Después basta con
iniciar la aplicación:

```powershell
Set-Location "Nueva carpeta\alfabaluarte\sistema"
python main.py
```

Las variables de entorno `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` y
`PGPASSWORD`, cuando existan, tienen prioridad sobre `connection.py`.

### Usuario administrador de pruebas

Para crear el usuario local `admin` en `alfabaluarte_test`, ejecuta
`python crear_admin_prueba.py` desde `sistema/`. El script solo permite hosts
locales, no cambia una cuenta existente y pide la contraseña dos veces sin
mostrarla ni guardarla en archivos. En la aplicación, el rol aparece como
`administracion`. Esta cuenta no se crea al iniciar `main.py`.

### Pruebas de integración PostgreSQL

Las pruebas unitarias no requieren una base de datos. Para habilitar las pruebas
de integración, configura las variables `PG*` en la misma sesión de PowerShell
y verifica que `PGDATABASE` sea exactamente `alfabaluarte_test` y `PGHOST`
apunte a `localhost`. Las pruebas crean registros sintéticos, comprueban login,
CRUD, agenda, concurrencia y persistencia desde un proceso nuevo, y luego
limpian esos registros. La prueba de la migración provoca un conflicto dentro
de una transacción que revierte al terminar. No ejecutes estas pruebas sobre
otra base; los contadores de identidad pueden avanzar aunque las filas se
limpien.

```powershell
Set-Location "Nueva carpeta\alfabaluarte\sistema"
$env:ALFABALUARTE_RUN_POSTGRES_INTEGRATION = "1"
python -m unittest discover -s tests -p "test_postgres_integration.py" -v
Remove-Item Env:ALFABALUARTE_RUN_POSTGRES_INTEGRATION
```

No compartas ni guardes `PGPASSWORD` en el repositorio.

