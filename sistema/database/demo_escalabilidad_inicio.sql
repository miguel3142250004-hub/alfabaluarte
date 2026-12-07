-- =====================================================================
-- Alfa Baluarte · Demo de escalabilidad para la pantalla "Inicio"
-- =====================================================================
-- Archivo INDEPENDIENTE. No modifica alfabaluarte_completo.sql ni la
-- estructura de la base. Se puede ejecutar varias veces: usa folios y
-- nombres de usuario fijos con ON CONFLICT / NOT EXISTS para no duplicar.
--
-- Qué hace:
--   1. Asegura el personal y los usuarios activos "mibarra" (administración)
--      y "avilla" (profesional), sin cambiar contraseñas ya existentes.
--   2. Inserta ~250 pacientes de prueba (folios PAC-D00001 ... PAC-D00250).
--   3. Inserta ~350 citas de demostración (folios CIT-D00101 ... CIT-D00450):
--      pasadas completadas/canceladas/no asistió y futuras pendientes/confirmadas.
--   4. Inserta 10 citas activas para HOY y los próximos 3 días (folios
--      CIT-A00501 ... CIT-A00510), repartidas entre "avilla" y el personal
--      activo, para que "Inicio" muestre datos tanto con el usuario
--      administrador como con el profesional.
--
-- Uso (PowerShell, con psql en el PATH o ruta completa):
--   $env:PGPASSWORD = "su_contraseña"
--   psql -U postgres -d clinica_alfabaluarte -f database/demo_escalabilidad_inicio.sql
--
-- Nota: la pantalla "Inicio" lista únicamente las citas de CURRENT_DATE;
-- las citas de los próximos 3 días quedan disponibles para la Agenda.
-- =====================================================================

SET client_encoding = 'UTF8';
SET search_path TO clinica, public;

BEGIN;

-- ---------------------------------------------------------------------
-- 0. Verificar que exista el esquema esperado
-- ---------------------------------------------------------------------
DO $verificacion$
BEGIN
    IF to_regclass('clinica.personal') IS NULL
       OR to_regclass('clinica.usuarios') IS NULL
       OR to_regclass('clinica.pacientes') IS NULL
       OR to_regclass('clinica.citas') IS NULL
       OR to_regclass('clinica.servicios') IS NULL THEN
        RAISE EXCEPTION
            'Falta el esquema clinica o alguna de sus tablas. Ejecute primero alfabaluarte_completo.sql.';
    END IF;
END
$verificacion$;

-- ---------------------------------------------------------------------
-- 1. Personal y usuarios de demostración (mibarra y avilla)
-- ---------------------------------------------------------------------
DO $usuarios$
DECLARE
    v_id_personal_mibarra INT;
    v_id_personal_avilla  INT;
    -- Hash bcrypt de la contraseña de demostración Clinica2026.
    -- Solo se usa al CREAR el usuario; nunca se actualiza uno existente.
    v_hash_demo CONSTANT TEXT :=
        '$2b$10$T828Gu5OGM8B28vrqdkLFucFPk7a9V1avCZCh9N7JBQ5f1n3hdkaG';
BEGIN
    -- Marcela Ibarra Soto · Administración
    SELECT id_personal
      INTO v_id_personal_mibarra
      FROM clinica.personal
     WHERE lower(btrim(nombre)) = 'marcela'
       AND lower(btrim(primer_apellido)) = 'ibarra'
     ORDER BY id_personal
     LIMIT 1;

    IF v_id_personal_mibarra IS NULL THEN
        INSERT INTO clinica.personal
            (nombre, primer_apellido, segundo_apellido, puesto,
             tipo_vinculacion, cedula_profesional, especialidad, estatus)
        VALUES
            ('Marcela', 'Ibarra', 'Soto', 'Administración',
             'Empleado', NULL, NULL, TRUE)
        RETURNING id_personal INTO v_id_personal_mibarra;
    ELSE
        UPDATE clinica.personal
           SET estatus = TRUE
         WHERE id_personal = v_id_personal_mibarra;
    END IF;

    -- Andrés Villa Ruiz · Psicoterapeuta
    SELECT id_personal
      INTO v_id_personal_avilla
      FROM clinica.personal
     WHERE lower(btrim(nombre)) = 'andrés'
       AND lower(btrim(primer_apellido)) = 'villa'
     ORDER BY id_personal
     LIMIT 1;

    IF v_id_personal_avilla IS NULL THEN
        INSERT INTO clinica.personal
            (nombre, primer_apellido, segundo_apellido, puesto,
             tipo_vinculacion, cedula_profesional, especialidad, estatus)
        VALUES
            ('Andrés', 'Villa', 'Ruiz', 'Psicoterapeuta',
             'Empleado', 'CED-DEMO-AV', 'Psicología clínica', TRUE)
        RETURNING id_personal INTO v_id_personal_avilla;
    ELSE
        UPDATE clinica.personal
           SET estatus = TRUE
         WHERE id_personal = v_id_personal_avilla;
    END IF;

    -- Usuario mibarra: si ya existe, se conserva su contraseña actual.
    IF EXISTS (SELECT 1 FROM clinica.usuarios
                WHERE lower(nombre_usuario) = 'mibarra') THEN
        UPDATE clinica.usuarios
           SET id_personal = v_id_personal_mibarra,
               rol = 'administracion',
               estatus = TRUE
         WHERE lower(nombre_usuario) = 'mibarra';
    ELSE
        INSERT INTO clinica.usuarios
            (id_personal, rol, nombre_usuario, contrasena_hash, estatus)
        VALUES
            (v_id_personal_mibarra, 'administracion', 'mibarra',
             v_hash_demo, TRUE);
    END IF;

    -- Usuario avilla: si ya existe, se conserva su contraseña actual.
    IF EXISTS (SELECT 1 FROM clinica.usuarios
                WHERE lower(nombre_usuario) = 'avilla') THEN
        UPDATE clinica.usuarios
           SET id_personal = v_id_personal_avilla,
               rol = 'profesional',
               estatus = TRUE
         WHERE lower(nombre_usuario) = 'avilla';
    ELSE
        INSERT INTO clinica.usuarios
            (id_personal, rol, nombre_usuario, contrasena_hash, estatus)
        VALUES
            (v_id_personal_avilla, 'profesional', 'avilla',
             v_hash_demo, TRUE);
    END IF;

    RAISE NOTICE 'Usuarios asegurados: mibarra (personal %) y avilla (personal %).',
        v_id_personal_mibarra, v_id_personal_avilla;
END
$usuarios$;

-- ---------------------------------------------------------------------
-- 2. ~250 pacientes de prueba
--    Folios fijos PAC-D00001 ... PAC-D00250 para que el script sea
--    idempotente. La fecha de nacimiento cambia en cada fila, de modo
--    que la identidad (nombre + apellidos + fecha) nunca se repite.
-- ---------------------------------------------------------------------
DO $pacientes$
DECLARE
    v_nombres CONSTANT TEXT[] := ARRAY[
        'Adrián', 'Beatriz', 'Cecilia', 'Daniel', 'Estefanía',
        'Felipe', 'Gloria', 'Héctor', 'Irene', 'Joaquín',
        'Karla', 'Luis', 'Mónica', 'Nicolás', 'Olga',
        'Pedro', 'Quintín', 'Rosa', 'Sergio', 'Teresa',
        'Ulises', 'Verónica', 'Walter', 'Ximena', 'Yolanda'
    ];
    v_apellidos CONSTANT TEXT[] := ARRAY[
        'Acosta', 'Bermúdez', 'Cordero', 'Domínguez', 'Escobar',
        'Fuentes', 'Galván', 'Herrera', 'Ibarra', 'Juárez'
    ];
    v_segundos CONSTANT TEXT[] := ARRAY[
        'Aguilar', 'Bautista', 'Cervantes', 'Duarte', 'Espinoza',
        'Flores', 'Guzmán', 'Hernández', 'Islas', 'Jiménez'
    ];
    v_total_nombres CONSTANT INT := 25;
BEGIN
    FOR i IN 1..250 LOOP
        INSERT INTO clinica.pacientes
            (folio, nombre, primer_apellido, segundo_apellido,
             fecha_nacimiento, sexo, estatus)
        VALUES (
            'PAC-D' || lpad(i::TEXT, 5, '0'),
            v_nombres[1 + ((i - 1) % v_total_nombres)],
            v_apellidos[1 + (((i - 1) / v_total_nombres) % array_length(v_apellidos, 1))],
            v_segundos[1 + ((i - 1) % array_length(v_segundos, 1))],
            DATE '1950-01-01' + ((i * 97) % 25000),
            CASE WHEN i % 2 = 0 THEN 'M' ELSE 'F' END,
            TRUE
        )
        ON CONFLICT DO NOTHING;
    END LOOP;
END
$pacientes$;

-- ---------------------------------------------------------------------
-- 2b. Normalizar folios de citas demo
--     Las citas CIT-D usan el rango 101..450 y las CIT-A el rango
--     501..510. Primero se renombran a un prefijo temporal para evitar
--     colisiones con el UNIQUE de folio y luego se asignan los folios
--     definitivos. El proceso es idempotente: si ya están normalizados,
--     el orden por número produce exactamente los mismos folios.
-- ---------------------------------------------------------------------
CREATE TEMP TABLE tmp_folios_d ON COMMIT DROP AS
SELECT id_cita,
       'CIT-D' || lpad(
           (
               100 + row_number() OVER (
                   ORDER BY NULLIF(
                       regexp_replace(folio, '[^0-9]', '', 'g'), ''
                   )::INT,
                   id_cita
               )
           )::TEXT,
           5, '0'
       ) AS folio_nuevo
  FROM clinica.citas
 WHERE folio LIKE 'CIT-D%';

UPDATE clinica.citas c
   SET folio = 'T' || lpad(c.id_cita::TEXT, 11, '0')
 WHERE c.id_cita IN (SELECT id_cita FROM tmp_folios_d);

UPDATE clinica.citas c
   SET folio = t.folio_nuevo
  FROM tmp_folios_d t
 WHERE c.id_cita = t.id_cita;

DROP TABLE tmp_folios_d;

CREATE TEMP TABLE tmp_folios_a ON COMMIT DROP AS
SELECT id_cita,
       'CIT-A' || lpad(
           (
               500 + row_number() OVER (
                   ORDER BY NULLIF(
                       regexp_replace(folio, '[^0-9]', '', 'g'), ''
                   )::INT,
                   id_cita
               )
           )::TEXT,
           5, '0'
       ) AS folio_nuevo
  FROM clinica.citas
 WHERE folio LIKE 'CIT-A%';

UPDATE clinica.citas c
   SET folio = 'T' || lpad(c.id_cita::TEXT, 11, '0')
 WHERE c.id_cita IN (SELECT id_cita FROM tmp_folios_a);

UPDATE clinica.citas c
   SET folio = t.folio_nuevo
  FROM tmp_folios_a t
 WHERE c.id_cita = t.id_cita;

DROP TABLE tmp_folios_a;

-- ---------------------------------------------------------------------
-- 3. ~350 citas de demostración
--    - i = 1..300   -> fechas pasadas, una por día.
--    - i = 301..350 -> próximas fechas, una por día.
--    Se usan estados y consultorios variados. El folio fijo evita
--    duplicados al volver a ejecutar el script.
-- ---------------------------------------------------------------------
DO $citas_historicas$
DECLARE
    v_personas     INT[];
    v_servicios    INT[];
    v_consultorios CONSTANT TEXT[] := ARRAY[
        'Consultorio 1', 'Consultorio 2', 'Consultorio 3',
        'Consultorio 4', 'Sala de terapia'
    ];
    v_id_paciente  INT;
    v_id_personal  INT;
    v_id_servicio  INT;
    v_fecha        DATE;
    v_hora_inicio  TIME;
    v_hora_fin     TIME;
    v_estado       TEXT;
    v_motivo       TEXT;
    v_consultorio  TEXT;
    v_modalidad    TEXT;
    v_total        INT;
BEGIN
    SELECT array_agg(id_personal ORDER BY id_personal)
      INTO v_personas
      FROM clinica.personal
     WHERE estatus
       AND puesto IN ('Psicoterapeuta', 'Médico', 'Nutriólogo', 'Fisioterapeuta');

    SELECT array_agg(id_servicio ORDER BY id_servicio)
      INTO v_servicios
      FROM clinica.servicios
     WHERE estatus;

    IF v_personas IS NULL OR array_length(v_personas, 1) = 0 THEN
        RAISE EXCEPTION 'No hay personal clínico activo para asignar las citas demo.';
    END IF;
    IF v_servicios IS NULL OR array_length(v_servicios, 1) = 0 THEN
        RAISE EXCEPTION 'No hay servicios activos para asignar las citas demo.';
    END IF;

    FOR i IN 1..350 LOOP
        -- Paciente demo: rota entre los 250 pacientes insertados.
        SELECT id_paciente
          INTO v_id_paciente
          FROM clinica.pacientes
         WHERE folio = 'PAC-D' || lpad((((i - 1) % 250) + 1)::TEXT, 5, '0');

        v_id_personal := v_personas[1 + ((i - 1) % array_length(v_personas, 1))];
        v_id_servicio := v_servicios[1 + ((i - 1) % array_length(v_servicios, 1))];
        v_consultorio := v_consultorios[1 + ((i - 1) % array_length(v_consultorios, 1))];
        v_hora_inicio := (TIME '09:00'
                          + (((i - 1) % 8) * INTERVAL '1 hour'))::TIME;
        v_hora_fin := (v_hora_inicio + INTERVAL '1 hour')::TIME;
        v_modalidad := CASE WHEN i % 5 = 0 THEN 'En línea' ELSE 'Presencial' END;

        IF i <= 300 THEN
            v_fecha := CURRENT_DATE - i;

            IF i % 7 = 0 THEN
                v_estado := 'cancelada';
                v_motivo := 'Cancelada por el paciente (demo)';
            ELSIF i % 5 = 0 THEN
                v_estado := 'no_asistio';
                v_motivo := NULL;
            ELSE
                v_estado := 'completada';
                v_motivo := NULL;
            END IF;
        ELSE
            v_fecha := CURRENT_DATE + (i - 300);

            IF i % 3 = 0 THEN
                v_estado := 'confirmada';
            ELSE
                v_estado := 'pendiente';
            END IF;
            v_motivo := NULL;
        END IF;

        INSERT INTO clinica.citas
            (folio, id_paciente, id_personal, id_servicio, consultorio,
             modalidad, fecha, hora_inicio, hora_fin, estado,
             motivo_cancelacion)
        VALUES
            ('CIT-D' || lpad((i + 100)::TEXT, 5, '0'), v_id_paciente,
             v_id_personal, v_id_servicio, v_consultorio, v_modalidad,
             v_fecha, v_hora_inicio, v_hora_fin, v_estado, v_motivo)
        ON CONFLICT DO NOTHING;
    END LOOP;

    SELECT count(*) INTO v_total
      FROM clinica.citas
     WHERE folio LIKE 'CIT-D%';

    RAISE NOTICE 'Citas demo históricas/futuras presentes: %.', v_total;
END
$citas_historicas$;

-- ---------------------------------------------------------------------
-- 4. 10 citas activas para HOY y los próximos 3 días
--    - 5 asignadas a avilla.
--    - 5 asignadas a otros integrantes del personal activo.
--    Si el horario deseado ya está ocupado, se recorre cada 30 minutos
--    hasta encontrar un hueco (sin tocar citas existentes).
-- ---------------------------------------------------------------------
DO $citas_activas$
DECLARE
    v_avilla_id  INT;
    v_otros      INT[];
    v_servicios  INT[];
    v_consultorios CONSTANT TEXT[] := ARRAY[
        'Consultorio 1', 'Consultorio 2', 'Consultorio 3',
        'Consultorio 4', 'Sala de terapia'
    ];
    v_id_paciente INT;
    v_id_personal INT;
    v_id_servicio INT;
    v_fecha       DATE;
    v_hora_inicio TIME;
    v_hora_fin    TIME;
    v_consultorio TEXT;
    v_total       INT;
    v_fila        RECORD;
BEGIN
    SELECT u.id_personal
      INTO v_avilla_id
      FROM clinica.usuarios u
     WHERE lower(u.nombre_usuario) = 'avilla';

    IF v_avilla_id IS NULL THEN
        RAISE EXCEPTION 'No se pudo obtener el id_personal de avilla.';
    END IF;

    SELECT array_agg(id_personal ORDER BY id_personal)
      INTO v_otros
      FROM clinica.personal
     WHERE estatus
       AND id_personal <> v_avilla_id
       AND puesto IN ('Psicoterapeuta', 'Médico', 'Nutriólogo', 'Fisioterapeuta');

    IF v_otros IS NULL OR array_length(v_otros, 1) = 0 THEN
        v_otros := ARRAY[v_avilla_id];
    END IF;

    SELECT array_agg(id_servicio ORDER BY id_servicio)
      INTO v_servicios
      FROM clinica.servicios
     WHERE estatus;

    IF v_servicios IS NULL OR array_length(v_servicios, 1) = 0 THEN
        RAISE EXCEPTION 'No hay servicios activos para las citas de Inicio.';
    END IF;

    FOR v_fila IN
        SELECT *
          FROM (VALUES
              (1, 0, TIME '09:00', TIME '10:00', TRUE,  'pendiente'),
              (2, 0, TIME '11:00', TIME '12:00', TRUE,  'confirmada'),
              (3, 1, TIME '10:00', TIME '11:00', TRUE,  'pendiente'),
              (4, 2, TIME '12:00', TIME '13:00', TRUE,  'confirmada'),
              (5, 3, TIME '09:30', TIME '10:30', TRUE,  'pendiente'),
              (6, 0, TIME '10:00', TIME '11:00', FALSE, 'confirmada'),
              (7, 0, TIME '16:00', TIME '17:00', FALSE, 'pendiente'),
              (8, 1, TIME '11:00', TIME '12:00', FALSE, 'confirmada'),
              (9, 2, TIME '09:00', TIME '10:00', FALSE, 'pendiente'),
              (10, 3, TIME '15:00', TIME '16:00', FALSE, 'confirmada')
          ) AS t(n, dia, hora_inicio, hora_fin, es_avilla, estado)
    LOOP
        SELECT id_paciente
          INTO v_id_paciente
          FROM clinica.pacientes
         WHERE folio = 'PAC-D' || lpad(v_fila.n::TEXT, 5, '0');

        IF v_id_paciente IS NULL THEN
            SELECT id_paciente
              INTO v_id_paciente
              FROM clinica.pacientes
             ORDER BY id_paciente
             LIMIT 1;
        END IF;

        IF v_fila.es_avilla THEN
            v_id_personal := v_avilla_id;
        ELSE
            v_id_personal := v_otros[1 + ((v_fila.n - 1) % array_length(v_otros, 1))];
        END IF;

        v_id_servicio := v_servicios[1 + ((v_fila.n - 1) % array_length(v_servicios, 1))];
        v_consultorio := v_consultorios[1 + ((v_fila.n - 1) % array_length(v_consultorios, 1))];
        v_fecha := CURRENT_DATE + v_fila.dia;
        v_hora_inicio := v_fila.hora_inicio;
        v_hora_fin := v_fila.hora_fin;

        -- Buscar un hueco si el horario ya está ocupado por otra cita.
        WHILE EXISTS (
            SELECT 1
              FROM clinica.citas c
             WHERE c.id_personal = v_id_personal
               AND c.fecha = v_fecha
               AND c.estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada')
               AND c.hora_inicio < v_hora_fin
               AND c.hora_fin > v_hora_inicio
        ) LOOP
            v_hora_inicio := (v_hora_inicio + INTERVAL '30 minutes')::TIME;
            v_hora_fin := (v_hora_fin + INTERVAL '30 minutes')::TIME;
            EXIT WHEN v_hora_inicio >= TIME '20:00';
        END LOOP;

        INSERT INTO clinica.citas
            (folio, id_paciente, id_personal, id_servicio, consultorio,
             modalidad, fecha, hora_inicio, hora_fin, estado,
             motivo_cancelacion)
        VALUES
            ('CIT-A' || lpad((v_fila.n + 500)::TEXT, 5, '0'),
             v_id_paciente, v_id_personal, v_id_servicio, v_consultorio,
             'Presencial', v_fecha, v_hora_inicio, v_hora_fin,
             v_fila.estado, NULL)
        ON CONFLICT DO NOTHING;
    END LOOP;

    SELECT count(*) INTO v_total
      FROM clinica.citas
     WHERE folio LIKE 'CIT-A%';

    RAISE NOTICE 'Citas activas de Inicio presentes: %.', v_total;
END
$citas_activas$;

-- ---------------------------------------------------------------------
-- 5. Comprobación final: usuarios activos y vinculados
-- ---------------------------------------------------------------------
DO $comprobacion$
DECLARE
    v_mibarra_ok BOOLEAN;
    v_avilla_ok  BOOLEAN;
BEGIN
    SELECT EXISTS (
        SELECT 1
          FROM clinica.usuarios u
          JOIN clinica.personal p ON p.id_personal = u.id_personal
         WHERE lower(u.nombre_usuario) = 'mibarra'
           AND u.rol = 'administracion'
           AND u.estatus
           AND p.estatus
    ) INTO v_mibarra_ok;

    SELECT EXISTS (
        SELECT 1
          FROM clinica.usuarios u
          JOIN clinica.personal p ON p.id_personal = u.id_personal
         WHERE lower(u.nombre_usuario) = 'avilla'
           AND u.rol = 'profesional'
           AND u.estatus
           AND p.estatus
    ) INTO v_avilla_ok;

    IF NOT v_mibarra_ok OR NOT v_avilla_ok THEN
        RAISE EXCEPTION
            'Los usuarios demo no quedaron activos y vinculados correctamente.';
    END IF;
END
$comprobacion$;

-- Resumen visible al ejecutar el script.
SELECT 'Pacientes demo' AS indicador,
       count(*) AS total
  FROM clinica.pacientes
 WHERE folio LIKE 'PAC-D%'
UNION ALL
SELECT 'Citas demo (CIT-D)',
       count(*)
  FROM clinica.citas
 WHERE folio LIKE 'CIT-D%'
UNION ALL
SELECT 'Citas activas Inicio (CIT-A)',
       count(*)
  FROM clinica.citas
 WHERE folio LIKE 'CIT-A%'
UNION ALL
SELECT 'Citas de HOY',
       count(*)
  FROM clinica.citas
 WHERE fecha = CURRENT_DATE
UNION ALL
SELECT 'Citas de HOY para avilla',
       count(*)
  FROM clinica.citas c
  JOIN clinica.usuarios u ON u.id_personal = c.id_personal
 WHERE lower(u.nombre_usuario) = 'avilla'
   AND c.fecha = CURRENT_DATE
   AND c.estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada');

COMMIT;
