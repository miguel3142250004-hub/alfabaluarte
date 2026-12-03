BEGIN;

DO $migration$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM clinica.personal
        WHERE estatus
          AND cedula_profesional IS NOT NULL
          AND btrim(cedula_profesional) <> ''
        GROUP BY lower(btrim(cedula_profesional))
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Migración cancelada: hay cédulas repetidas entre empleados activos.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM clinica.citas
        WHERE estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada')
        GROUP BY id_personal, fecha, hora_inicio
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Migración cancelada: hay citas activas duplicadas para un profesional.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM clinica.citas
        WHERE estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada')
        GROUP BY id_paciente, fecha, hora_inicio
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Migración cancelada: hay citas activas duplicadas para un paciente.';
    END IF;
END
$migration$;

ALTER TABLE clinica.personal
    DROP CONSTRAINT IF EXISTS personal_cedula_profesional_key;
DROP INDEX IF EXISTS clinica.ux_personal_cedula_activa;
CREATE UNIQUE INDEX ux_personal_cedula_activa
    ON clinica.personal (lower(btrim(cedula_profesional)))
    WHERE estatus
      AND cedula_profesional IS NOT NULL
      AND btrim(cedula_profesional) <> '';

DROP INDEX IF EXISTS clinica.ux_citas_personal;
CREATE UNIQUE INDEX ux_citas_personal
    ON clinica.citas (id_personal, fecha, hora_inicio)
    WHERE estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada');

DROP INDEX IF EXISTS clinica.ux_citas_paciente;
CREATE UNIQUE INDEX ux_citas_paciente
    ON clinica.citas (id_paciente, fecha, hora_inicio)
    WHERE estado IN ('pendiente', 'confirmada', 'completada', 'reprogramada');

COMMIT;
